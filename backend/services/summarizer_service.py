import os
import logging
import google.generativeai as genai
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

class SummarizerService:
    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key and api_key != "MY_GEMINI_API_KEY":
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-flash-latest')
            self.active = True            
            logger.info("Gemini Summarizer initialized successfully.")
        else:
            self.active = False
            logger.warning("GEMINI_API_KEY not set. Using basic fallback summarizer.")

    async def generate_soap_note(self, transcripts: List[Dict[str, Any]], current_vitals: Optional[Dict[str, str]] = None, allergies: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Generate a professional SOAP note from a raw transcript.
        """
        if not transcripts:
            return {
                "subjective": "No data.", "objective": "No data.", 
                "assessment": "No data.", "plan": "No data.",
                "reconciled_vitals": current_vitals or {}
            }

        # Format transcript for the prompt
        formatted_transcript = ""
        for t in transcripts:
            formatted_transcript += f"{t['speaker']}: {t['text']}\n"

        if not self.active:
            return self._basic_fallback(transcripts, current_vitals)

        vitals_text = str(current_vitals) if current_vitals else "None provided"
        allergies_text = ", ".join(allergies) if allergies else "None provided"

        prompt = f"""
        You are a medical AI system that converts full doctor-patient conversation transcripts into structured SOAP notes.

        IMPORTANT:
        Speaker diarization is NOT reliable. Therefore, DO NOT depend on speaker labels. You must infer roles (doctor vs patient) from context.

        INPUT TRANSCRIPT:
        {formatted_transcript}
        
        PRE-RECORDED VITALS: {vitals_text}
        KNOWN ALLERGIES: {allergies_text}

        CORE INSTRUCTIONS:

        1. CONTEXT UNDERSTANDING (CRITICAL)
        * Analyze the full transcript
        * Infer who is the patient and who is the doctor based on sentence meaning
        * Example:
          * "I have fever" → Patient
          * "Take this medicine" → Doctor
        * Ignore greetings and filler phrases

        2. INFORMATION EXTRACTION & VITALS RECONCILIATION
        * Extract Symptoms, Diagnoses, Treatments.
        * COMPARE the PRE-RECORDED VITALS with any vitals spoken in the transcript.
        * If the doctor mentions NEW vitals (e.g. "temperature is 102"), OVERRIDE the pre-recorded vital.
        * Reconcile these into a final set of vitals.

        3. SOAP GENERATION RULES
        SUBJECTIVE:
        * Include ONLY patient-reported symptoms and history
        * Do NOT include doctor questions or greetings
        OBJECTIVE:
        * Include ONLY measurable/observed data
        * Embed the final reconciled vitals naturally into the text (e.g., "Vitals: BP 120/80, Temp 102 F").
        * Note any confirmed allergies.
        ASSESSMENT:
        * Generate a medically reasonable probable diagnosis based on symptoms
        * Keep it simple and safe (e.g., "Likely viral fever")
        PLAN:
        * Include ONLY relevant and safe treatment suggestions
        * Use general treatments (e.g., paracetamol, hydration, rest)
        * Include follow-up advice if appropriate

        4. SAFETY RULES (MANDATORY)
        * NEVER generate unrelated or strong prescription drugs
        * NEVER hallucinate serious diagnoses without evidence
        * If uncertain, write: "Further evaluation required"
        * If allergies are present, avoid suggesting conflicting medications

        5. OUTPUT FORMAT (STRICT)
        Return ONLY a valid JSON object. Do not include any plain text outside the JSON.
        
        Example Output Format:
        {{
          "subjective": "Patient reports...",
          "objective": "Vitals: Temp 102 F. Allergies: None.",
          "assessment": "Likely viral fever",
          "plan": "Paracetamol prescribed. Hydration advised.",
          "reconciled_vitals": {{
            "bp": "120/80",
            "pulse": "88",
            "temp": "102",
            "spo2": "98"
          }}
        }}

        6. STYLE GUIDELINES
        * No dialogue
        * No raw transcript copying
        * Professional clinical tone
        * Concise and clear
        * Each section must be logically correct
        """

        try:
            response = self.model.generate_content(prompt)
            # Simple cleanup to find JSON if the model added markdown blocks
            text = response.text
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0]
            elif "```" in text:
                text = text.split("```")[1].split("```")[0]
            
            import json
            return json.loads(text)
        except Exception as e:
            logger.error(f"Gemini generation error: {e}")
            return self._basic_fallback(transcripts)

    def _basic_fallback(self, transcripts: List[Dict[str, Any]]) -> Dict[str, Any]:
        patient_text = " ".join([t["text"] for t in transcripts if t["speaker"] == "Patient"])
        doctor_text = " ".join([t["text"] for t in transcripts if t["speaker"] == "Doctor"])
        return {
            "subjective": patient_text[:500] + "..." if len(patient_text) > 500 else patient_text,
            "objective": doctor_text[:500] + "..." if len(doctor_text) > 500 else doctor_text,
            "assessment": "Pending professional review.",
            "plan": "Follow instructions provided during consultation."
        }

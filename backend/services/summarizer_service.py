import os
import logging
from openai import AsyncOpenAI
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

class SummarizerService:
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if api_key and api_key != "your_openai_api_key_here":
            self.client = AsyncOpenAI(api_key=api_key)
            self.active = True            
            logger.info("OpenAI Summarizer initialized successfully.")
        else:
            self.active = False
            logger.warning("OPENAI_API_KEY not set. Using basic fallback summarizer.")

    async def generate_soap_note(self, transcripts: List[Dict[str, Any]], current_vitals: Optional[Dict[str, str]] = None, allergies: Optional[List[str]] = None, current_demographics: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        """
        Generate a professional SOAP note from a raw transcript.
        """
        if not transcripts:
            return {
                "subjective": "No data.", "objective": "No data.", 
                "assessment": "No data.", "plan": "No data.",
                "reconciled_vitals": current_vitals or {},
                "reconciled_demographics": current_demographics or {}
            }

        # Format transcript for the prompt
        formatted_transcript = ""
        for t in transcripts:
            formatted_transcript += f"{t['speaker']}: {t['text']}\n"

        if not self.active:
            return self._basic_fallback(transcripts, current_vitals)

        vitals_text = str(current_vitals) if current_vitals else "None provided"
        allergies_text = ", ".join(allergies) if allergies else "None provided"
        demographics_text = str(current_demographics) if current_demographics else "None provided"

        prompt = f"""
        You are a medical AI system that converts full doctor-patient conversation transcripts into structured SOAP notes.

        IMPORTANT:
        Speaker diarization is NOT reliable. Therefore, DO NOT depend on speaker labels. You must infer roles (doctor vs patient) from context.

        INPUT TRANSCRIPT:
        {formatted_transcript}
        
        PRE-RECORDED VITALS: {vitals_text}
        PRE-RECORDED DEMOGRAPHICS: {demographics_text}
        KNOWN ALLERGIES: {allergies_text}

        CORE INSTRUCTIONS:

        1. CONTEXT UNDERSTANDING (CRITICAL)
        * Analyze the full transcript
        * Infer who is the patient and who is the doctor based on sentence meaning
        * Example:
          * "I have fever" → Patient
          * "Take this medicine" → Doctor
        * Ignore greetings and filler phrases

        2. INFORMATION EXTRACTION & RECONCILIATION
        * Extract Symptoms, Diagnoses, Treatments.
        * COMPARE the PRE-RECORDED VITALS with any vitals spoken in the transcript.
        * If the doctor mentions NEW vitals (e.g. "temperature is 102"), OVERRIDE the pre-recorded vital.
        * COMPARE the PRE-RECORDED DEMOGRAPHICS (age, name, sex) with spoken details.
        * If the patient or doctor mentions a different age, name, or sex, OVERRIDE the pre-recorded demographics.
        * Reconcile these into a final set of vitals and demographics. If a detail is not mentioned in the transcript, YOU MUST KEEP the PRE-RECORDED value. DO NOT return empty strings or omitted fields unless the pre-recorded value was also empty.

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
          "objective": "Vitals: Temp 102 F. Allergies: None. Patient is a 45yo Male.",
          "assessment": "Likely viral fever",
          "plan": "Paracetamol prescribed. Hydration advised.",
          "reconciled_vitals": {{
            "bp": "120/80",
            "pulse": "88",
            "temp": "102",
            "spo2": "98"
          }},
          "reconciled_demographics": {{
            "name": "John Doe",
            "age": "45",
            "sex": "M"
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
            response = await self.client.chat.completions.create(
                model="gpt-4o",
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": "You are a medical AI system that converts doctor-patient conversation transcripts into structured SOAP notes. You must return valid JSON."},
                    {"role": "user", "content": prompt}
                ]
            )
            text = response.choices[0].message.content
            import json
            return json.loads(text)
        except Exception as e:
            logger.error(f"OpenAI generation error: {e}")
            return self._basic_fallback(transcripts)

    async def correct_roles_with_llm(self, buffer: List[Dict[str, Any]], conversation_history: str = "") -> Dict[str, Any]:
        """
        Correct roles using Gemini and return corrected transcript and SOAP.
        """
        if not self.active or not buffer:
            return {}

        formatted_buffer = ""
        for t in buffer:
            formatted_buffer += f"{t['speaker']}: {t['text']}\n"

        prompt = f"""
        You are a clinical AI assistant specializing in Indian doctor-patient consultations.
        Conversations are in Hinglish (Hindi + English mixed). Speaker labels assigned by the
        automatic system may be WRONG. Your primary job is to correct them.

        ===== ROLE IDENTIFICATION RULES =====

        DOCTOR typically:
        - Asks questions: "Kab se hai?", "Kya takleef hai?", "Koi allergy hai?", "Since when?", "How long?"
        - Gives instructions: "Yeh tablet lo", "Take this medicine", "Twice daily", "After food"
        - Mentions tests/reports: "Blood test karwa lo", "X-ray lena", "Report laana"
        - Does examination: "Deep breath lo", "Haath utha", "Open your mouth"
        - Mentions clinical findings: "BP check kiya", "Pulse normal hai", "Temperature hai"

        PATIENT typically:
        - Describes complaints: "Mujhe bukhaar hai", "Dard ho raha hai", "Chakkar aa raha hai"
        - Gives history: "Kal se hai", "Teen din se", "Raat ko zyada hota hai"
        - Addresses doctor: "Doctor sahab", "Doctor ji", "Sir"
        - Gives short answers: "Haan", "Nahi", "Thoda", "Ji haan", "Theek hai"
        - Says first person symptoms: "I have", "I feel", "It hurts", "Mujhe lagta hai"

        IMPORTANT:
        - A doctor CAN ask multiple questions in a row — do NOT alternate just for balance
        - A patient CAN give multiple answer lines in a row
        - Greetings ("Namaste", "Please come in", "Please sit") are usually DOCTOR
        - "What is your name?" is always DOCTOR
        - "My name is..." is always PATIENT

        ===== PREVIOUS CONVERSATION CONTEXT =====
        {conversation_history}

        ===== LINES TO CORRECT =====
        {formatted_buffer}

        ===== TASK =====
        1. Re-assign each line to "Doctor" or "Patient" based on the rules above
        2. Preserve the original text exactly — do NOT rephrase or translate
        3. Generate a comprehensive, cumulative SOAP note considering the ENTIRE 'Previous Conversation Context' AND the new 'Lines to Correct'.
        4. Extract patient demographics and vitals if mentioned (leave empty string if not mentioned)

        Return ONLY valid JSON in this exact format:
        {{
          "corrected_transcript": [
            {{"role": "Doctor", "text": "..."}},
            {{"role": "Patient", "text": "..."}}
          ],
          "soap": {{
            "subjective": "...",
            "objective": "...",
            "assessment": "...",
            "plan": "..."
          }},
          "reconciled_demographics": {{
            "name": "",
            "age": "",
            "sex": ""
          }},
          "reconciled_vitals": {{
            "bp": "",
            "pulse": "",
            "temp": "",
            "spo2": ""
          }}
        }}
        """

        try:
            response = await self.client.chat.completions.create(
                model="gpt-4o",
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": "You are a medical conversation analyzer. You must return valid JSON."},
                    {"role": "user", "content": prompt}
                ]
            )
            text = response.choices[0].message.content
            import json
            return json.loads(text)
        except Exception as e:
            logger.error(f"OpenAI role correction error: {e}")
            return {}

    def _basic_fallback(self, transcripts: List[Dict[str, Any]]) -> Dict[str, Any]:
        patient_text = " ".join([t["text"] for t in transcripts if t["speaker"] == "Patient"])
        doctor_text = " ".join([t["text"] for t in transcripts if t["speaker"] == "Doctor"])
        return {
            "subjective": patient_text[:500] + "..." if len(patient_text) > 500 else patient_text,
            "objective": doctor_text[:500] + "..." if len(doctor_text) > 500 else doctor_text,
            "assessment": "Pending professional review.",
            "plan": "Follow instructions provided during consultation."
        }

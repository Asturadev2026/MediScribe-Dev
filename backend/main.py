import asyncio
import json
import logging
import traceback
import time
import uuid

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from kafka import KafkaProducer
import torch
import numpy as np

from services.vad_service import VADService
from services.asr_service import ASRService
from services.diarization_service import DiarizationService
from services.ner_service import NERService
from services.medicine_db_service import MedicineDBService
from services.rag_service import RAGService
from services.role_classifier import RoleClassifier
from services.summarizer_service import SummarizerService

# 1. Setup Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 2. FastAPI Init
from fastapi.middleware.cors import CORSMiddleware
app = FastAPI(title="Mediscribe Streaming Backend")

# Add CORS so React frontend on port 5173 can talk to FastAPI on port 8000
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 3. Initialize Heavy Services once at startup
logger.info("Initializing ML Models (This may take a minute...)")
vad_service = VADService()
asr_service = ASRService()
diarization_service = DiarizationService()
ner_service = NERService()
medicine_db_service = MedicineDBService()
rag_service = RAGService(medicine_db_service)
role_classifier = RoleClassifier(medicine_db_service=medicine_db_service)
summarizer_service = SummarizerService()
logger.info("All ML Models Initialized Successfully")

# 4. Kafka Init (Optional for local testing)
try:
    producer = KafkaProducer( 
        bootstrap_servers=['localhost:9092'],
        value_serializer=lambda v: json.dumps(v).encode('utf-8')
    )
    TRANSCRIPT_TOPIC = "hospital-transcripts"
    logger.info("Kafka Producer Initialized")
except Exception as e:
    logger.warning(f"Kafka not available, running in WebSocket-only mode. Error: {e}")
    producer = None

# In-memory store for active consultations
sessions = {}

class AudioProcessor:
    def __init__(self, consultation_id: str, language: str = "hi"):
        self.consultation_id = consultation_id
        self.language = language
        self.buffer = np.array([], dtype=np.float32)
        self.speech_buffer = []
        self.in_speech = False
        self.MIN_SPEECH_CHUNKS = 10  # ~0.32 seconds (was 20)
        self.semaphore = asyncio.Semaphore(2)
        self.is_active = True
        self.current_segment_id = None
        self.next_transcribe_chunk = 15 # Transcribe every ~0.48s (was 30)
        self.is_transcribing = False
        self.transcript_buffer = []

        if consultation_id not in sessions:
            sessions[consultation_id] = {
                "transcripts": [],
                "suggestions": {
                    "diagnoses": [],
                    "plan": []
                },
                # Persist vitals/demographics discovered during LLM correction
                # so the final note generation always has them available
                "reconciled_vitals": {},
                "reconciled_demographics": {}
            }

    async def process_chunk(self, chunk: bytes, websocket: WebSocket):
        try:
            audio_int16 = np.frombuffer(
                chunk,
                dtype=np.int16
            )

            if len(audio_int16) == 0:
                return

            audio_float32 = (
                audio_int16.astype(np.float32) / 32768.0
            )

            self.buffer = np.concatenate(
                (self.buffer, audio_float32)
            )

            while len(self.buffer) >= 512:
                frame = self.buffer[:512]
                self.buffer = self.buffer[512:]

                audio_tensor = torch.from_numpy(frame)
                vad_result = vad_service.process(audio_tensor)

                if vad_result:
                    if "start" in vad_result:
                        self.in_speech = True
                        self.speech_buffer = []
                        self.current_segment_id = str(uuid.uuid4())
                        self.next_transcribe_chunk = 15
                        logger.info("Speech started")

                    elif "end" in vad_result:
                        self.in_speech = False
                        logger.info("Speech ended")

                        if len(self.speech_buffer) >= self.MIN_SPEECH_CHUNKS:
                            speech_data = np.concatenate(
                                self.speech_buffer
                            )

                            if np.max(np.abs(speech_data)) > 0.005:
                                asyncio.create_task(
                                    self.run_pipeline(
                                        speech_data,
                                        websocket,
                                        is_final=True,
                                        segment_id=self.current_segment_id
                                    )
                                )

                        self.speech_buffer = []

                if self.in_speech:
                    self.speech_buffer.append(frame)

                    # Send a partial update every 15 chunks (~0.48s) to get subtitle-like typing
                    if len(self.speech_buffer) >= self.next_transcribe_chunk:
                        self.next_transcribe_chunk += 15
                        speech_data = np.concatenate(self.speech_buffer)
                        
                        if np.max(np.abs(speech_data)) > 0.005:
                            asyncio.create_task(
                                self.run_pipeline(
                                    speech_data,
                                    websocket,
                                    is_final=False,
                                    segment_id=self.current_segment_id
                                )
                            )

                    # Force split if speech segment is too long (e.g., ~4 seconds)
                    # 4s / 0.032s per chunk = ~125 chunks. We'll split at 120 chunks.
                    # Force split if speech segment is too long
                    # 80 chunks is ~2.5 seconds
                    if len(self.speech_buffer) >= 80:
                        speech_data = np.concatenate(self.speech_buffer)
                        if np.max(np.abs(speech_data)) > 0.005:
                            asyncio.create_task(
                                self.run_pipeline(
                                    speech_data,
                                    websocket,
                                    is_final=True,
                                    segment_id=self.current_segment_id
                                )
                            )
                        # Reset for next continuous segment without breaking speech state
                        self.speech_buffer = []
                        self.current_segment_id = str(uuid.uuid4())
                        self.next_transcribe_chunk = 15

        except Exception as e:
            logger.error(f"Chunk processing error: {e}")

    async def run_pipeline(self, speech_data, websocket, is_final=True, segment_id=None):
        if not is_final and self.is_transcribing:
            return
            
        self.is_transcribing = True
        try:
            async with self.semaphore:
                if not self.is_active:
                    return

                loop = asyncio.get_event_loop()

                # STEP 1: ASR
                text = await loop.run_in_executor(
                    None,
                    lambda: asr_service.transcribe(speech_data, self, language=self.language)
                )

                if not text or len(text.strip()) < 2:
                    return

                # STEP 2: Voice-based Diarization — run in executor (CPU-heavy, blocks event loop)
                voice_speaker, voice_score = await loop.run_in_executor(
                    None,
                    lambda: diarization_service.identify_speaker(speech_data, text)
                )

                # STEP 3: NLP Role Classification (fast, stays sync)
                role_result = role_classifier.classify_role(text)

                role_speaker = role_result["role"]
                role_confidence = role_result["confidence"]

                # STEP 4: Final Speaker Decision (Weighted Multi-Modal logic)
                # Strong NLP indicator wins outright (e.g. medicine mentioned)
                if role_confidence >= 0.85:
                    final_speaker = role_speaker
                else:
                    # Probabilistic Fusion
                    doctor_score = 0.0
                    patient_score = 0.0

                    if role_speaker == "Doctor": doctor_score += role_confidence * 0.6
                    else: patient_score += role_confidence * 0.6

                    if voice_speaker == "Doctor": doctor_score += voice_score * 0.4
                    else: patient_score += voice_score * 0.4

                    final_speaker = "Doctor" if doctor_score >= patient_score else "Patient"

                # STEP 5: NER — run in executor (regex/spacy can be slow)
                entities, normalized_text = await loop.run_in_executor(
                    None,
                    lambda: (
                        ner_service.extract_entities(text),
                        ner_service.normalize_text(text, ner_service.extract_entities(text))
                    )
                )

                timestamp = int(time.time())

                final_transcript = {
                    "id": segment_id or str(uuid.uuid4()),
                    "speaker": final_speaker,
                    "text": normalized_text,
                    "entities": entities,
                    "timestamp": timestamp,
                    "confidence": role_confidence,
                    "needs_llm": role_result.get("needs_llm", False)
                }

                if is_final:
                    # STEP 6: Save transcript
                    sessions[self.consultation_id][
                        "transcripts"
                    ].append(final_transcript)

                    self.transcript_buffer.append(final_transcript)

                    logger.info(
                        f"{final_speaker} ({role_confidence}) : {normalized_text}"
                    )

                    # STEP 7: Kafka Event
                    if producer:
                        producer.send(
                            TRANSCRIPT_TOPIC,
                            {
                                "consultation_id": self.consultation_id,
                                **final_transcript
                            }
                        )

                    # STEP 8: AI Suggestions
                    suggestions = rag_service.get_suggestions(
                        entities
                    )

                    if suggestions["diagnoses"]:
                        # Maintain unique diagnoses in session
                        existing_diagnoses = sessions[self.consultation_id]["suggestions"]["diagnoses"]
                        existing_ids = {d["id"] for d in existing_diagnoses}
                        
                        for d in suggestions["diagnoses"]:
                            if d["id"] not in existing_ids:
                                existing_diagnoses.append(d)
                                existing_ids.add(d["id"])

                        # Maintain unique plan items in session
                        existing_plan = sessions[self.consultation_id]["suggestions"]["plan"]
                        existing_plan_names = {p["name"].lower() for p in existing_plan}
                        
                        for p in suggestions["plan"]:
                            if p["name"].lower() not in existing_plan_names:
                                existing_plan.append(p)
                                existing_plan_names.add(p["name"].lower())

                        try:
                            await websocket.send_json({
                                "type": "ai_suggestions",
                                "id": self.consultation_id,
                                "diagnoses": suggestions["diagnoses"], # Send latest best matches
                                "plan": suggestions["plan"]            # Send latest best plan
                            })
                        except RuntimeError:
                            pass

                # STEP 9: Live Real-Time Transcript
                try:
                    await websocket.send_json({
                        "type": "transcript",
                        "id": final_transcript["id"],
                        "is_final": is_final,
                        **final_transcript
                    })
                except RuntimeError:
                    pass

                # STEP 10: LLM Correction Trigger
                # Fire sooner: 5 transcripts OR 2 low-confidence lines
                if is_final:
                    low_conf_count = sum(1 for t in self.transcript_buffer if t.get("needs_llm"))

                    if len(self.transcript_buffer) >= 5 or low_conf_count >= 2:
                        logger.info("Triggering LLM role correction and SOAP generation...")
                        # Send ALL confirmed lines as conversation history so the SOAP note considers everything
                        history = sessions[self.consultation_id]["transcripts"][:-len(self.transcript_buffer)]
                        history_text = "\n".join(
                            [f"{t['speaker']}: {t['text']}" for t in history]
                        ) if history else ""

                        correction_result = await summarizer_service.correct_roles_with_llm(
                            self.transcript_buffer, history_text
                        )

                        if "corrected_transcript" in correction_result:
                            logger.info("LLM correction received — applying to session.")

                            # Persist reconciled vitals/demographics so final SOAP note can use them
                            rv = correction_result.get("reconciled_vitals", {})
                            rd = correction_result.get("reconciled_demographics", {})
                            if rv:
                                # Merge: only overwrite non-empty fields
                                stored_vitals = sessions[self.consultation_id]["reconciled_vitals"]
                                for k, v in rv.items():
                                    if v and str(v).strip():
                                        stored_vitals[k] = v
                            if rd:
                                stored_demo = sessions[self.consultation_id]["reconciled_demographics"]
                                for k, v in rd.items():
                                    if v and str(v).strip():
                                        stored_demo[k] = v

                            # --- Robust matching: use longest common substring ---
                            session_window = sessions[self.consultation_id]["transcripts"][-len(self.transcript_buffer):]

                            for corrected_t in correction_result["corrected_transcript"]:
                                corrected_text = corrected_t.get("text", "").strip().lower()
                                corrected_role = corrected_t.get("role", "")
                                if not corrected_text or not corrected_role:
                                    continue

                                best_match = None
                                best_overlap = 0

                                for session_t in session_window:
                                    session_text = session_t["text"].strip().lower()
                                    # Score: how many words overlap
                                    corrected_words = set(corrected_text.split())
                                    session_words = set(session_text.split())
                                    overlap = len(corrected_words & session_words)

                                    # Also accept if one is a substring of the other
                                    is_substr = (session_text in corrected_text
                                                 or corrected_text in session_text)

                                    if is_substr or overlap > best_overlap:
                                        best_overlap = overlap
                                        best_match = session_t

                                if best_match and (best_overlap >= 2 or
                                                   best_match["text"].strip().lower() in corrected_text or
                                                   corrected_text in best_match["text"].strip().lower()):
                                    old_role = best_match["speaker"]
                                    best_match["speaker"] = corrected_role
                                    if old_role != corrected_role:
                                        logger.info(
                                            f"[LLM FIX] '{best_match['text'][:40]}' "
                                            f"{old_role} → {corrected_role}"
                                        )

                            try:
                                await websocket.send_json({
                                    "type": "transcript_correction",
                                    "corrections": correction_result["corrected_transcript"],
                                    "soap": correction_result.get("soap", {}),
                                    "reconciled_demographics": correction_result.get("reconciled_demographics"),
                                    "reconciled_vitals": correction_result.get("reconciled_vitals")
                                })
                            except RuntimeError:
                                pass

                        self.transcript_buffer = []

        except Exception:
            logger.error(
                f"Pipeline error:\n{traceback.format_exc()}"
            )

            try:
                await websocket.send_json({
                    "type": "error",
                    "message": "Processing failed"
                })
            except:
                pass
        finally:
            self.is_transcribing = False


@app.websocket(
    "/v1/consultations/{consultation_id}/audio"
)
async def websocket_endpoint(
    websocket: WebSocket,
    consultation_id: str,
    language: str = "hi"
):
    await websocket.accept()

    processor = AudioProcessor(
        consultation_id,
        language=language
    )

    try:
        while True:
            data = await websocket.receive_bytes()
            
            # Check if this is a JSON control message instead of raw audio
            if data.startswith(b'{'):
                try:
                    import json
                    msg = json.loads(data)
                    if msg.get("type") == "flush":
                        # Flush the final buffer to catch the last words before closing
                        if len(processor.speech_buffer) > 0:
                            speech_data = np.concatenate(processor.speech_buffer)
                            if np.max(np.abs(speech_data)) > 0.005:
                                await processor.run_pipeline(
                                    speech_data,
                                    websocket,
                                    is_final=True,
                                    segment_id=processor.current_segment_id
                                )
                        continue
                except:
                    pass
            
            await processor.process_chunk(
                data,
                websocket
            )

    except WebSocketDisconnect:
        logger.info(
            f"Disconnected: {consultation_id}"
        )

        processor.is_active = False
        vad_service.reset()

    except Exception as e:
        logger.error(f"WebSocket Error: {e}")

from pydantic import BaseModel
from typing import Dict, Optional, List

class NoteGenerationRequest(BaseModel):
    current_vitals: Optional[Dict[str, str]] = None
    allergies: Optional[List[str]] = None
    current_demographics: Optional[Dict[str, str]] = None

@app.post("/v1/consultations/{consultation_id}/note")
async def generate_consultation_note(consultation_id: str, request: NoteGenerationRequest):
    # This generates the final SOAP note draft using Gemini
    if consultation_id not in sessions:
        return {
            "subjective": "No speech data captured.",
            "objective": "No objective data captured.",
            "assessment": "Pending.",
            "plan": "Pending.",
            "reconciled_vitals": request.current_vitals or {},
            "reconciled_demographics": request.current_demographics or {}
        }
        
    session = sessions[consultation_id]
    transcripts = session.get("transcripts", [])
    
    # Merge frontend request data with whatever we discovered mid-consultation
    session_vitals = session.get("reconciled_vitals", {})
    merged_vitals = {**(request.current_vitals or {}), **session_vitals}
    
    session_demo = session.get("reconciled_demographics", {})
    merged_demographics = {**(request.current_demographics or {}), **session_demo}
    
    # Use Gemini to generate a professional SOAP note
    soap_note = await summarizer_service.generate_soap_note(
        transcripts=transcripts, 
        current_vitals=merged_vitals,
        allergies=request.allergies,
        current_demographics=merged_demographics
    )
    return soap_note





if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000
    )

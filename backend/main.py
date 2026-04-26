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
from services.rag_service import RAGService
from services.role_classifier import RoleClassifier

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
rag_service = RAGService()
role_classifier = RoleClassifier()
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
    def __init__(self, consultation_id: str):
        self.consultation_id = consultation_id
        self.buffer = np.array([], dtype=np.float32)
        self.speech_buffer = []
        self.in_speech = False
        self.MIN_SPEECH_CHUNKS = 15  # ~0.48 seconds
        self.semaphore = asyncio.Semaphore(2)
        self.is_active = True
        self.current_segment_id = None
        self.next_transcribe_chunk = 15
        self.is_transcribing = False

        if consultation_id not in sessions:
            sessions[consultation_id] = {
                "transcripts": [],
                "suggestions": {
                    "diagnoses": [],
                    "plan": []
                }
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

                    # Force split if speech segment is too long (e.g., ~10 seconds)
                    # 10s / 0.032s per chunk = ~312 chunks. We'll split at 300 chunks.
                    if len(self.speech_buffer) >= 300:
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
                    asr_service.transcribe,
                    speech_data,
                    self
                )

                if not text or len(text.strip()) < 2:
                    return

                # STEP 2: Voice-based Diarization
                voice_speaker, voice_score = diarization_service.identify_speaker(
                    speech_data,
                    text
                )

                # STEP 3: NLP Role Classification
                role_result = role_classifier.classify_role(text)

                role_speaker = role_result["role"]
                role_confidence = role_result["confidence"]

                # STEP 4: Final Speaker Decision (Weighted Multi-Modal logic)
                # Strong NLP indicator wins
                if role_confidence >= 0.70:
                    final_speaker = role_speaker
                # Strong Acoustic indicator wins if NLP is weak
                elif voice_score >= 0.80:
                    final_speaker = voice_speaker
                # Fallback to a combination
                else:
                    if "?" in text and role_confidence > 0.35:
                        final_speaker = "Doctor"
                    elif role_confidence > voice_score:
                        final_speaker = role_speaker
                    else:
                        final_speaker = voice_speaker

                # STEP 5: NER
                entities = ner_service.extract_entities(text)

                normalized_text = ner_service.normalize_text(
                    text,
                    entities
                )

                timestamp = int(time.time())

                final_transcript = {
                    "speaker": final_speaker,
                    "text": normalized_text,
                    "entities": entities,
                    "timestamp": timestamp,
                    "confidence": role_confidence
                }

                if is_final:
                    # STEP 6: Save transcript
                    sessions[self.consultation_id][
                        "transcripts"
                    ].append(final_transcript)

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
                        sessions[self.consultation_id][
                            "suggestions"
                        ]["diagnoses"].extend(
                            suggestions["diagnoses"]
                        )

                        sessions[self.consultation_id][
                            "suggestions"
                        ]["plan"].extend(
                            suggestions["plan"]
                        )

                        try:
                            await websocket.send_json({
                                "type": "ai_suggestions",
                                "id": self.consultation_id,
                                **suggestions
                            })
                        except RuntimeError:
                            pass

                # STEP 9: Live Real-Time Transcript
                try:
                    await websocket.send_json({
                        "type": "transcript",
                        "id": segment_id,
                        "is_final": is_final,
                        **final_transcript
                    })
                except RuntimeError:
                    pass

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
    consultation_id: str
):
    await websocket.accept()

    processor = AudioProcessor(
        consultation_id
    )

    try:
        while True:
            data = await websocket.receive_bytes()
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

@app.get("/v1/consultations/{consultation_id}/note")
async def get_consultation_note(consultation_id: str):
    # This generates the final SOAP note draft based on the session's accumulated transcripts
    if consultation_id not in sessions:
        return {
            "subjective": "No speech data captured.",
            "objective": "No objective data captured.",
            "assessment": "Pending.",
            "plan": "Pending."
        }
        
    session = sessions[consultation_id]
    transcripts = session.get("transcripts", [])
    suggestions = session.get("suggestions", {})
    
    patient_text = " ".join([t["text"] for t in transcripts if t["speaker"] == "Patient"])
    doctor_text = " ".join([t["text"] for t in transcripts if t["speaker"] == "Doctor"])
    
    subjective = patient_text if patient_text else "Patient presents for consultation."
    objective = doctor_text if doctor_text else "Vitals reviewed. General examination pending."
    
    diagnoses = suggestions.get("diagnoses", [])
    assessment = ", ".join([d["label"] for d in diagnoses]) if diagnoses else "Diagnosis pending evaluation."
    
    plan_items = suggestions.get("plan", [])
    plan = ", ".join([f"{p['name']} ({p.get('dosage', p.get('priority', ''))})" for p in plan_items]) if plan_items else "Follow up as instructed."
    
    return {
        "subjective": subjective,
        "objective": objective,
        "assessment": assessment,
        "plan": plan
    }

# ==========================================
# MONOLITH CONFIGURATION (SERVE REACT FRONTEND)
# ==========================================
import os
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

dist_dir = os.path.join(os.path.dirname(__file__), "..", "dist")

if os.path.isdir(dist_dir):
    # Serve static assets (JS, CSS, Images)
    assets_dir = os.path.join(dist_dir, "assets")
    if os.path.isdir(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")
        
    # Catch-all route to serve index.html for React Router
    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        path = os.path.join(dist_dir, full_path)
        if os.path.isfile(path):
            return FileResponse(path)
        return FileResponse(os.path.join(dist_dir, "index.html"))



if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000
    )

import logging
import os
import numpy as np
import torch
import torchaudio.transforms as T
from pyannote.audio import Model, Inference
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

class DiarizationService:
    def __init__(self):
        """
        Pyannote-powered diarization service
        
        Uses state-of-the-art neural embeddings (ECAPA-TDNN) for robust 
        speaker differentiation.
        """

        self.speaker_profiles = {}
        self.last_speaker = None
        self.role_locked = False
        self.lock_confidence = 0.85
        self.max_speakers = 2
        self.alpha = 0.2  # Reduced to make profiles more stable over time
        self.consecutive_switches = 0
        self.SWITCH_CONFIRMATION_THRESHOLD = 2 # Need 2 consecutive detections to switch speaker

        # 1. Load Pyannote Embedding Model
        try:
            hf_token = os.getenv("HF_TOKEN")
            if not hf_token:
                logger.warning("HF_TOKEN not found in environment. Diarization will fallback to MFCCs.")
                self.model = None
                self.inference = None
            else:
                logger.info("Initializing Pyannote Embedding Model...")
                # We use the embedding model directly for speaker verification logic
                self.model = Model.from_pretrained(
                    "pyannote/embedding", 
                    token=hf_token
                )
                self.inference = Inference(self.model, window="whole")
                logger.info("Pyannote Embedding Model initialized successfully.")
        except Exception as e:
            logger.error(f"Failed to load Pyannote model: {e}")
            self.model = None
            self.inference = None

        # Fallback MFCC transform if neural model fails
        self.mfcc_transform = T.MFCC(
            sample_rate=16000,
            n_mfcc=13,
            melkwargs={'n_fft': 400, 'hop_length': 160, 'n_mels': 23, 'center': False}
        )

        self.DOCTOR_PHRASES = [
            "how are you", "prescribe", "take this", "what's the problem", 
            "medicine", "tablet", "report", "test", "symptoms", 
            "kya takleef", "kya hua", "dawa", "kab se", "bataiye"
        ]

        self.PATIENT_PHRASES = [
            "doctor sahab", "namaste", "mujhe", "mera", "dard", "bukhaar",
            "fever", "pain", "it hurts", "kal se", "pet dard", "sar dard"
        ]

        self.SHORT_PATIENT_RESPONSES = [
            "haan", "yes", "nahi", "no", "thoda", "little", "theek hai"
        ]

    def _extract_embedding(self, audio_data):
        """
        Extract robust speaker features. 
        Uses Pyannote Neural Embeddings if available, else fallbacks to MFCCs.
        """
        try:
            # Normalize audio volume
            if np.max(np.abs(audio_data)) > 0:
                audio_data = audio_data / np.max(np.abs(audio_data))
            
            # 1. Try Pyannote Neural Embedding
            if self.inference:
                # Convert to torch tensor with shape (1, num_samples)
                waveform = torch.from_numpy(audio_data).float().unsqueeze(0)
                
                # Pyannote expects a dict with 'waveform' and 'sample_rate'
                audio_input = {"waveform": waveform, "sample_rate": 16000}
                
                # Extract embedding (512-dimensional for pyannote/embedding)
                embedding = self.inference(audio_input)
                
                # Normalize (unit vector) for cosine similarity
                if np.linalg.norm(embedding) > 0:
                    embedding = embedding / np.linalg.norm(embedding)
                
                return embedding

            # 2. Fallback to MFCC
            waveform = torch.from_numpy(audio_data).float().unsqueeze(0)
            mfcc = self.mfcc_transform(waveform)
            embedding = torch.mean(mfcc, dim=2).squeeze().numpy()
            
            if np.std(embedding) > 0:
                embedding = (embedding - np.mean(embedding)) / np.std(embedding)
            
            return embedding

        except Exception as e:
            logger.error(f"Embedding extraction error: {e}")
            return np.zeros(512) if self.inference else np.zeros(13)

    def _cosine_similarity(self, a, b):
        denom = (np.linalg.norm(a) * np.linalg.norm(b)) + 1e-8
        return np.dot(a, b) / denom

    def _semantic_role_detection(self, text):
        text = text.lower()
        if any(p in text for p in self.DOCTOR_PHRASES): return "Doctor"
        if any(p in text for p in self.PATIENT_PHRASES): return "Patient"
        return None

    def _conversation_flow_logic(self, text):
        text = text.lower()
        if self.last_speaker == "Doctor" and (any(x in text for x in self.SHORT_PATIENT_RESPONSES) or len(text.split()) <= 4):
            return "Patient"
        return None

    def identify_speaker(self, audio_data, text=""):
        try:
            if len(audio_data) == 0:
                return self.last_speaker or "Doctor", 0.0

            semantic_role = self._semantic_role_detection(text)
            if not semantic_role:
                semantic_role = self._conversation_flow_logic(text)

            current_embedding = self._extract_embedding(audio_data)

            if not self.speaker_profiles:
                assigned = semantic_role or "Doctor"
                self.speaker_profiles[assigned] = current_embedding
                self.last_speaker = assigned
                return assigned, 0.0

            # --- Match with Existing Profiles ---
            best_match = None
            best_score = -1
            
            for name, profile in self.speaker_profiles.items():
                # Cosine similarity
                score = np.dot(current_embedding, profile) / (
                    np.linalg.norm(current_embedding) * np.linalg.norm(profile)
                )
                if score > best_score:
                    best_score = score
                    best_match = name

            # Neural threshold is more sensitive (0.45 instead of 0.75)
            # MFCC threshold stays around 0.82
            MATCH_THRESHOLD = 0.45 if self.inference else 0.82

            # Semantic Integration: If role classifier is confident, and neural score is low, trust semantic.
            if semantic_role and best_score < 0.65:
                # If the role classifier is sure, we use that to set/reset the speaker
                detected_speaker = semantic_role
            elif best_score > MATCH_THRESHOLD:
                detected_speaker = best_match
                # Update profile with moving average, but lock if we are highly confident to prevent drift
                if best_score < 0.92:
                    self.speaker_profiles[detected_speaker] = (
                        (1 - self.alpha) * self.speaker_profiles[detected_speaker] + 
                        self.alpha * current_embedding
                    )
            elif len(self.speaker_profiles) < self.max_speakers:
                detected_speaker = semantic_role or ("Patient" if "Doctor" in self.speaker_profiles else "Doctor")
                self.speaker_profiles[detected_speaker] = current_embedding
            else:
                # Pick the one that is NOT the other one
                detected_speaker = semantic_role or ("Patient" if self.last_speaker == "Doctor" else "Doctor")

            # --- Switch Confirmation Logic ---
            if detected_speaker != self.last_speaker:
                self.consecutive_switches += 1
                if self.consecutive_switches < self.SWITCH_CONFIRMATION_THRESHOLD:
                    # Not enough evidence to switch yet, stick with last speaker
                    speaker = self.last_speaker
                else:
                    # Switch confirmed
                    speaker = detected_speaker
                    self.consecutive_switches = 0
            else:
                self.consecutive_switches = 0
                speaker = detected_speaker

            if semantic_role == speaker:
                self.role_locked = True

            self.last_speaker = speaker
            logger.info(f"Speaker: {speaker} | similarity={best_score:.3f} | method={'Neural' if self.inference else 'MFCC'}")
            return speaker, best_score

        except Exception as e:
            logger.error(f"Diarization error: {str(e)}")
            return self.last_speaker or "Doctor", 0.0
import logging
import numpy as np
import torch
import torchaudio.transforms as T

logger = logging.getLogger(__name__)


class DiarizationService:
    def __init__(self):
        """
        Production-grade diarization service

        Optimized for:
        - doctor-patient hospital conversations
        - stable real-time speaker labeling
        - reduced speaker switching
        - confidence-based role locking
        """

        self.speaker_profiles = {}
        self.last_speaker = None
        self.role_locked = False
        self.lock_confidence = 0.85
        self.max_speakers = 2
        self.alpha = 0.3  # Moving average smoothing factor

        # MFCC Transform for speaker characteristics
        self.mfcc_transform = T.MFCC(
            sample_rate=16000,
            n_mfcc=13,
            melkwargs={
                'n_fft': 400,
                'hop_length': 160,
                'n_mels': 23,
                'center': False
            }
        )

        self.DOCTOR_PHRASES = [
            "how are you", "prescribe", "take this",
            "what's the problem", "how long",
            "kya takleef", "kya hua", "dawa",
            "kab se", "bataiye", "jaanch",
            "medicine", "tablet", "report",
            "test", "symptoms", "take this medicine",
            "twice daily", "problem kya hai"
        ]

        self.PATIENT_PHRASES = [
            "doctor sahab", "namaste", "mujhe",
            "mera", "dard", "bukhaar",
            "haan", "nahi", "takleef",
            "pet dard", "sar dard",
            "fever", "pain", "it hurts",
            "doctor mujhe", "sir mujhe",
            "since yesterday", "kal se"
        ]

        self.SHORT_PATIENT_RESPONSES = [
            "haan", "yes", "nahi", "no",
            "thoda", "little", "theek hai",
            "kal se", "2 din", "3 din"
        ]

    def _normalize_audio(self, audio_data):
        if np.max(np.abs(audio_data)) > 0:
            audio_data = audio_data / np.max(np.abs(audio_data))
        return audio_data

    def _extract_embedding(self, audio_data):
        """
        Extract robust speaker features using MFCCs
        """
        try:
            # Normalize audio volume first
            audio_data = self._normalize_audio(audio_data)
            
            # Convert to torch tensor
            waveform = torch.from_numpy(audio_data).float()
            if waveform.dim() == 1:
                waveform = waveform.unsqueeze(0)

            # Extract MFCCs
            mfcc = self.mfcc_transform(waveform)
            
            # Mean of MFCCs across time
            embedding = torch.mean(mfcc, dim=2).squeeze().numpy()
            
            # Standardize the embedding (zero mean, unit variance)
            # This is CRITICAL to prevent cosine similarity from clustering around 0.99
            if np.std(embedding) > 0:
                embedding = (embedding - np.mean(embedding)) / np.std(embedding)
            
            return embedding

        except Exception as e:
            logger.error(f"Embedding extraction error: {e}")
            return np.zeros(13)

    def _cosine_similarity(self, a, b):
        denom = (
            np.linalg.norm(a) *
            np.linalg.norm(b)
        ) + 1e-8

        return np.dot(a, b) / denom

    def _semantic_role_detection(self, text):
        text = text.lower()

        if any(p in text for p in self.DOCTOR_PHRASES):
            return "Doctor"

        if any(p in text for p in self.PATIENT_PHRASES):
            return "Patient"

        return None

    def _conversation_flow_logic(self, text):
        text = text.lower()

        if (
            self.last_speaker == "Doctor"
            and any(x in text for x in self.SHORT_PATIENT_RESPONSES)
        ):
            return "Patient"

        if (
            self.last_speaker == "Doctor"
            and len(text.split()) <= 4
        ):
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

            best_match = None
            best_score = -1

            for role, profile in self.speaker_profiles.items():
                score = self._cosine_similarity(
                    current_embedding,
                    profile
                )

                if score > best_score:
                    best_score = score
                    best_match = role

            MATCH_THRESHOLD = 0.82

            if best_score > MATCH_THRESHOLD:
                speaker = best_match
                
                # Update speaker profile (Moving Average)
                self.speaker_profiles[speaker] = (
                    (1 - self.alpha) * self.speaker_profiles[speaker] + 
                    self.alpha * current_embedding
                )

                if semantic_role and semantic_role != speaker:
                    if not self.role_locked:
                        speaker = semantic_role

            elif len(self.speaker_profiles) < self.max_speakers:
                speaker = semantic_role or (
                    "Patient"
                    if "Doctor" in self.speaker_profiles
                    else "Doctor"
                )

                self.speaker_profiles[speaker] = current_embedding

            else:
                # Add turn-taking bias: if similarity is low, prefer the OTHER speaker
                speaker = semantic_role or (
                    "Patient" if self.last_speaker == "Doctor" else "Doctor"
                )

            if semantic_role == speaker:
                self.role_locked = True

            self.last_speaker = speaker

            logger.info(
                f"Speaker: {speaker} | similarity={best_score:.3f}"
            )

            return speaker, best_score

        except Exception as e:
            logger.error(
                f"Diarization error: {str(e)}"
            )
            return self.last_speaker or "Doctor", 0.0
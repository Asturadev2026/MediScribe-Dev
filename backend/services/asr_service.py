from faster_whisper import WhisperModel
import logging
import numpy as np
import warnings
import traceback
import threading

warnings.filterwarnings("ignore")
logger = logging.getLogger(__name__)


class ASRService:
    def __init__(self, model_name="small"):
        """
        Production-grade ASR Service

        Optimized for:
        - hospital consultations
        - Hindi + English + Hinglish
        - medical terminology
        - real-time streaming
        - low hallucination
        - stable deployment
        """

        self.model_name = "small"

        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
        compute_type = "float16" if device == "cuda" else "int8"

        logger.info(
            f"Loading Faster-Whisper Model: {self.model_name} on {device.upper()} ({compute_type})"
        )

        self.model = WhisperModel(
            self.model_name,
            device=device,
            compute_type=compute_type
        )

        self.initial_prompt = (
            "Doctor and patient conversation in Hindi and English. "
            "Medical words include: dard, bukhaar, fever, cough, cold, "
            "pain, tablet, medicine, weakness, vomiting, nausea, "
            "infection, prescription, symptoms, report, test, "
            "doctor sahab, mujhe takleef hai, pet dard, sar dard, "
            "blood pressure, sugar, diabetes, chest pain."
        )

        self.lock = threading.Lock()

        self.MIN_AUDIO_LENGTH = 8000
        self.MIN_AUDIO_ENERGY = 0.005

    def _is_valid_audio(self, audio_data):
        """
        Prevent unnecessary ASR calls on:
        - silence
        - empty chunks
        - background noise
        - corrupted audio
        """

        if audio_data is None:
            return False

        if len(audio_data) < self.MIN_AUDIO_LENGTH:
            logger.debug("Audio too short for ASR")
            return False

        energy = np.mean(np.abs(audio_data))

        if energy < self.MIN_AUDIO_ENERGY:
            logger.debug(
                f"Low-energy audio skipped: {energy:.6f}"
            )
            return False

        return True

    def _is_hallucinated(self, text):
        """
        Detect:
        - repeated-word loops
        - generic garbage output
        - irrelevant default whisper outputs
        """

        if not text:
            return True

        cleaned = text.lower().strip()

        garbage_outputs = [
            "thank you",
            "thanks for watching",
            "subscribe",
            "bye bye",
            "music",
            "noise",
            "background music",
            "foreign"
        ]

        if cleaned in garbage_outputs:
            logger.warning(
                f"Garbage output removed: {text}"
            )
            return True

        words = cleaned.split()

        if len(words) >= 5:
            unique_ratio = len(set(words)) / len(words)

            if unique_ratio < 0.45:
                logger.warning(
                    f"Hallucination detected: {text}"
                )
                return True

        return False

    def transcribe(self, audio_data: np.ndarray, processor=None):
        """
        Main streaming transcription function
        """

        if not self._is_valid_audio(audio_data):
            return ""

        # Pre-lock check to skip abandoned chunks instantly
        if processor and hasattr(processor, 'is_active') and not processor.is_active:
            return ""

        with self.lock:
            # Post-lock check in case it was abandoned while waiting
            if processor and hasattr(processor, 'is_active') and not processor.is_active:
                return ""

            try:
                logger.info(
                    f"Transcribing audio chunk: {len(audio_data)} samples"
                )

                segments, info = self.model.transcribe(
                    audio_data,

                    initial_prompt=self.initial_prompt,

                    # Fixing language skips the slow auto-detect phase.
                    # "hi" (Hindi) handles both Hindi and English (Hinglish) exceptionally well.
                    language="hi",

                    # Prevent loop hallucination
                    condition_on_previous_text=False,

                    # Greedy decoding (temperature=0.0, no beam search) is 3x faster on CPU
                    temperature=0.0
                )

                text = " ".join([segment.text for segment in segments]).strip()

                if self._is_hallucinated(text):
                    return ""

                logger.info(
                    f"ASR Output: {text}"
                )

                return text

            except Exception:
                logger.error(
                    f"ASR Error:\n{traceback.format_exc()}"
                )
                return ""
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

        self.model_name = "base"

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
            "नमस्ते doctor, I am feeling unwell. "
            "Okay, please tell me your symptoms."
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

        # Whisper sometimes echoes the initial_prompt back when audio is silent/noisy.
        # Block any output that starts with or contains known prompt fragments.
        prompt_fragments = [
            "discussing symptoms",
            "mujhe fever hai",
            "patient: mujhe",
            "medical consultation",
        ]
        for fragment in prompt_fragments:
            if cleaned.startswith(fragment) or cleaned == fragment.rstrip('.'):
                logger.warning(f"Prompt hallucination removed: {text}")
                return True

        garbage_outputs = [
            "thank you",
            "thank you.",
            "thanks for watching",
            "thanks for watching.",
            "subscribe",
            "subscribe.",
            "bye bye",
            "bye bye.",
            "music",
            "music.",
            "noise",
            "noise.",
            "background music",
            "background music.",
            "foreign",
            "foreign.",
            "medical consultation.",
            "medical consultation"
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

    def transcribe(self, audio_data: np.ndarray, processor=None, language="hi"):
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

                if language == "hi":
                    # For Hinglish, setting language=None (auto-detect) fails on short audio chunks 
                    # because it can't detect the language accurately in 1-2 seconds and outputs garbage.
                    # Forcing "en" makes Whisper transcribe Hinglish perfectly using English letters.
                    prompt_to_use = "Patient: Mujhe fever hai. Doctor: Take medicine."
                    lang_to_use = "en"
                else:
                    # Use a prompt that guides Whisper toward medical vocab
                    # but does NOT use full sentences — Whisper hallucinates
                    # full sentences verbatim when audio is silent/noisy.
                    prompt_to_use = "fever, cough, headache, medicine, doctor, patient"
                    lang_to_use = language

                segments, info = self.model.transcribe(
                    audio_data,

                    initial_prompt=prompt_to_use,

                    # Use dynamic language detection for Hinglish
                    language=lang_to_use,

                    # Prevent loop hallucination
                    condition_on_previous_text=False,

                    # Greedy decoding (temperature=0.0) with beam_size=1 is fastest
                    temperature=0.0,
                    beam_size=1,
                    best_of=1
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
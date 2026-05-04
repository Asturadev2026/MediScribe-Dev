import torch
import numpy as np
import logging

logger = logging.getLogger(__name__)


class VADService:
    def __init__(self):
        """
        Production-grade Voice Activity Detection Service

        Optimized for:
        - hospital conversations
        - low-latency streaming
        - doctor-patient dialogue
        - Hindi + English consultations
        - noisy environments
        """

        logger.info("Loading Silero VAD model...")

        self.model, utils = torch.hub.load(
            repo_or_dir="snakers4/silero-vad",
            model="silero_vad",
            force_reload=False,
            trust_repo=True
        )

        (
            self.get_speech_timestamps,
            _,
            _,
            self.VADIterator,
            _
        ) = utils

        # Tuned for "Dangerously Real-Time" performance
        self.THRESHOLD = 0.45
        self.MIN_AUDIO_ENERGY = 0.003
        self.MIN_CHUNK_SIZE = 256

        self.iterator = self.VADIterator(
            self.model,
            threshold=self.THRESHOLD,
            min_silence_duration_ms=20
        )

        logger.info(
            f"VAD initialized | threshold={self.THRESHOLD}"
        )

    def _is_valid_audio(self, audio_tensor: torch.Tensor):
        """
        Prevent unnecessary VAD calls on:
        - silence
        - empty chunks
        - microphone glitches
        - background low-noise
        """

        if audio_tensor is None:
            return False

        if len(audio_tensor) < self.MIN_CHUNK_SIZE:
            return False

        audio_np = audio_tensor.cpu().numpy()

        if len(audio_np) == 0:
            return False

        energy = np.mean(np.abs(audio_np))

        if energy < self.MIN_AUDIO_ENERGY:
            return False

        return True

    def process(self, audio_tensor: torch.Tensor):
        """
        Streaming speech detection

        Returns:
        {
            "start": ...
        }

        or

        {
            "end": ...
        }

        or None
        """

        try:
            if not self._is_valid_audio(audio_tensor):
                return None

            result = self.iterator(
                audio_tensor,
                return_seconds=True
            )

            if result:
                logger.debug(f"VAD event: {result}")

            return result

        except Exception as e:
            logger.error(f"VAD processing error: {str(e)}")
            return None

    def reset(self):
        """
        Reset VAD session safely
        Must be called:
        - after websocket disconnect
        - after consultation ends
        - before new session starts
        """

        try:
            self.iterator = self.VADIterator(
                self.model,
                threshold=self.THRESHOLD
            )

            logger.info("VAD state reset successfully")

        except Exception as e:
            logger.error(f"VAD reset error: {str(e)}")
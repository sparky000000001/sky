import asyncio
import io
import os
import tempfile
import wave
from typing import Optional, Callable, Dict, List, AsyncIterator, Union
from dataclasses import dataclass, field
from enum import Enum
from loguru import logger


class STTBackend(str, Enum):
    WHISPER_LOCAL = "whisper_local"
    WHISPER_API = "whisper_api"
    AZURE = "azure"


@dataclass
class STTConfig:
    backend: STTBackend = STTBackend.WHISPER_LOCAL
    model_size: str = "base"
    language: str = "zh"
    sample_rate: int = 16000
    device: str = "cpu"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    azure_key: str = ""
    azure_region: str = "eastasia"
    energy_threshold: int = 300
    pause_threshold: float = 1.5
    phrase_threshold: float = 0.3
    non_speaking_duration: float = 0.5


class STTService:
    def __init__(self, config: Optional[Dict] = None):
        cfg = config or {}
        stt_cfg = cfg.get("stt", {})

        self.config = STTConfig(
            backend=STTBackend(stt_cfg.get("backend", "whisper_local")),
            model_size=stt_cfg.get("model_size", "base"),
            language=stt_cfg.get("language", "zh"),
            sample_rate=stt_cfg.get("sample_rate", 16000),
            device=stt_cfg.get("device", "cpu"),
            openai_api_key=stt_cfg.get("openai_api_key", ""),
            openai_base_url=stt_cfg.get("openai_base_url", "https://api.openai.com/v1"),
            azure_key=stt_cfg.get("azure_key", ""),
            azure_region=stt_cfg.get("azure_region", "eastasia"),
            energy_threshold=stt_cfg.get("energy_threshold", 300),
            pause_threshold=stt_cfg.get("pause_threshold", 1.5),
            phrase_threshold=stt_cfg.get("phrase_threshold", 0.3),
            non_speaking_duration=stt_cfg.get("non_speaking_duration", 0.5),
        )

        self._local_model = None
        self._recognizer = None
        self._microphone = None
        self._is_listening = False
        self._on_partial: Optional[Callable[[str], None]] = None

        if self.config.backend == STTBackend.WHISPER_LOCAL:
            self._init_local_model()

        logger.info(f"STT Service initialized with backend: {self.config.backend}")

    def _init_local_model(self):
        try:
            import whisper
            logger.info(f"Loading Whisper model: {self.config.model_size}")
            self._local_model = whisper.load_model(
                self.config.model_size,
                device=self.config.device,
            )
            logger.info("Whisper model loaded successfully")
        except ImportError:
            logger.warning("openai-whisper not installed. Install with: pip install openai-whisper")
        except Exception as e:
            logger.error(f"Failed to load Whisper model: {e}")

    def _init_speech_recognition(self):
        try:
            import speech_recognition as sr
            self._recognizer = sr.Recognizer()
            self._recognizer.energy_threshold = self.config.energy_threshold
            self._recognizer.pause_threshold = self.config.pause_threshold
            self._recognizer.phrase_threshold = self.config.phrase_threshold
            self._recognizer.non_speaking_duration = self.config.non_speaking_duration
            self._microphone = sr.Microphone(sample_rate=self.config.sample_rate)

            with self._microphone as source:
                self._recognizer.adjust_for_ambient_noise(source, duration=1)
                logger.info(
                    f"Microphone calibrated, energy threshold: "
                    f"{self._recognizer.energy_threshold}"
                )
        except ImportError:
            logger.warning(
                "SpeechRecognition not installed. "
                "Install with: pip install SpeechRecognition pyaudio"
            )
        except Exception as e:
            logger.error(f"Failed to init speech recognition: {e}")

    def on_partial_result(self, callback: Callable[[str], None]):
        self._on_partial = callback

    async def transcribe_file(self, audio_path: str) -> str:
        if not os.path.exists(audio_path):
            logger.error(f"Audio file not found: {audio_path}")
            return ""

        if self.config.backend == STTBackend.WHISPER_LOCAL:
            return await self._transcribe_whisper_local(audio_path)
        elif self.config.backend == STTBackend.WHISPER_API:
            return await self._transcribe_whisper_api(audio_path)
        elif self.config.backend == STTBackend.AZURE:
            return await self._transcribe_azure(audio_path)
        else:
            logger.warning(f"Unknown STT backend: {self.config.backend}")
            return ""

    async def transcribe_bytes(self, audio_bytes: bytes, format: str = "wav") -> str:
        with tempfile.NamedTemporaryFile(suffix=f".{format}", delete=False) as f:
            f.write(audio_bytes)
            temp_path = f.name

        try:
            return await self.transcribe_file(temp_path)
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    async def transcribe_microphone(self, timeout: Optional[float] = None) -> str:
        if not self._recognizer:
            self._init_speech_recognition()

        if not self._recognizer or not self._microphone:
            logger.error("Speech recognition not available")
            return ""

        try:
            import speech_recognition as sr

            with self._microphone as source:
                logger.info("Listening...")
                audio = self._recognizer.listen(
                    source,
                    timeout=timeout,
                    phrase_time_limit=timeout,
                )

            wav_data = audio.get_wav_data()
            return await self.transcribe_bytes(wav_data, "wav")
        except sr.WaitTimeoutError:
            logger.debug("Listening timeout")
            return ""
        except Exception as e:
            logger.error(f"Microphone transcription error: {e}")
            return ""

    async def listen_continuous(
        self,
        callback: Callable[[str], None],
        stop_event: Optional[asyncio.Event] = None,
    ):
        if not self._recognizer:
            self._init_speech_recognition()

        if not self._recognizer or not self._microphone:
            logger.error("Speech recognition not available")
            return

        try:
            import speech_recognition as sr

            self._is_listening = True
            logger.info("Continuous listening started")

            with self._microphone as source:
                self._recognizer.adjust_for_ambient_noise(source, duration=1)

                while self._is_listening:
                    if stop_event and stop_event.is_set():
                        break

                    try:
                        audio = self._recognizer.listen(source, timeout=1, phrase_time_limit=10)
                        text = await self.transcribe_bytes(audio.get_wav_data(), "wav")
                        if text.strip():
                            callback(text)
                    except sr.WaitTimeoutError:
                        continue
                    except Exception as e:
                        logger.error(f"Listen error: {e}")
                        continue

        except Exception as e:
            logger.error(f"Continuous listening error: {e}")
        finally:
            self._is_listening = False
            logger.info("Continuous listening stopped")

    def stop_listening(self):
        self._is_listening = False

    async def _transcribe_whisper_local(self, audio_path: str) -> str:
        if not self._local_model:
            logger.warning("Whisper model not loaded, falling back to API")
            return await self._transcribe_whisper_api(audio_path)

        try:
            result = self._local_model.transcribe(
                audio_path,
                language=self.config.language,
                fp16=(self.config.device == "cuda"),
            )
            text = result.get("text", "").strip()
            logger.debug(f"Whisper local result: {text[:100]}")
            return text
        except Exception as e:
            logger.error(f"Whisper local error: {e}")
            return ""

    async def _transcribe_whisper_api(self, audio_path: str) -> str:
        try:
            import httpx

            url = f"{self.config.openai_base_url}/audio/transcriptions"

            async with httpx.AsyncClient(timeout=60.0) as client:
                with open(audio_path, "rb") as f:
                    response = await client.post(
                        url,
                        files={"file": ("audio.wav", f, "audio/wav")},
                        data={
                            "model": "whisper-1",
                            "language": self.config.language,
                        },
                        headers={
                            "Authorization": f"Bearer {self.config.openai_api_key}",
                        },
                    )
                response.raise_for_status()
                result = response.json()
                return result.get("text", "").strip()
        except ImportError:
            logger.error("httpx not installed")
            return ""
        except Exception as e:
            logger.error(f"Whisper API error: {e}")
            return ""

    async def _transcribe_azure(self, audio_path: str) -> str:
        try:
            import httpx

            url = (
                f"https://{self.config.azure_region}.stt.speech.microsoft.com/"
                f"speech/recognition/conversation/cognitiveservices/v1"
                f"?language={self.config.language}&format=detailed"
            )

            async with httpx.AsyncClient(timeout=30.0) as client:
                with open(audio_path, "rb") as f:
                    response = await client.post(
                        url,
                        content=f.read(),
                        headers={
                            "Ocp-Apim-Subscription-Key": self.config.azure_key,
                            "Content-Type": "audio/wav",
                        },
                    )
                response.raise_for_status()
                result = response.json()
                return result.get("DisplayText", "").strip()
        except ImportError:
            logger.error("httpx not installed")
            return ""
        except Exception as e:
            logger.error(f"Azure STT error: {e}")
            return ""

    @staticmethod
    def save_audio_to_wav(audio_bytes: bytes, filepath: str, sample_rate: int = 16000):
        try:
            with wave.open(filepath, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sample_rate)
                wf.writeframes(audio_bytes)
            logger.debug(f"Audio saved to {filepath}")
        except Exception as e:
            logger.error(f"Failed to save wav: {e}")
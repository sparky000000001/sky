import asyncio
import io
import os
import tempfile
from typing import Optional, Callable, Dict, List, AsyncIterator
from dataclasses import dataclass, field
from enum import Enum
from loguru import logger


class TTSBackend(str, Enum):
    EDGE = "edge"
    AZURE = "azure"
    OPENAI = "openai"


@dataclass
class TTSConfig:
    backend: TTSBackend = TTSBackend.EDGE
    voice: str = "zh-CN-XiaoxiaoNeural"
    speed: float = 1.0
    pitch: str = "+0Hz"
    volume: str = "+0%"
    azure_key: str = ""
    azure_region: str = "eastasia"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "tts-1"
    openai_voice: str = "alloy"


VOICE_PRESETS: Dict[str, Dict[str, str]] = {
    "female": {
        "gentle": "zh-CN-XiaoxiaoNeural",
        "cheerful": "zh-CN-XiaoyiNeural",
        "mature": "zh-CN-YunxiNeural",
        "lively": "zh-CN-XiaochenNeural",
    },
    "male": {
        "gentle": "zh-CN-YunyangNeural",
        "cheerful": "zh-CN-YunyeNeural",
        "mature": "zh-CN-YunjianNeural",
        "lively": "zh-CN-YunfengNeural",
    },
    "other": {
        "default": "zh-CN-XiaoxiaoNeural",
    },
}

EMOTION_SPEED_MAP: Dict[str, float] = {
    "joy": 1.1,
    "excitement": 1.2,
    "surprise": 1.15,
    "anger": 1.1,
    "fear": 1.05,
    "sadness": 0.85,
    "disgust": 0.95,
    "trust": 0.95,
    "anticipation": 1.05,
    "love": 0.9,
    "gratitude": 0.95,
    "admiration": 1.0,
    "guilt": 0.8,
    "shame": 0.75,
    "pride": 1.0,
    "relief": 0.9,
    "hope": 1.0,
    "nostalgia": 0.85,
    "confusion": 0.95,
    "boredom": 0.8,
    "interest": 1.0,
    "serenity": 0.85,
    "anxiety": 1.1,
    "frustration": 1.05,
    "disappointment": 0.85,
    "jealousy": 1.0,
    "compassion": 0.9,
    "awe": 0.9,
    "amusement": 1.1,
    "contentment": 0.9,
}

EMOTION_PITCH_MAP: Dict[str, str] = {
    "joy": "+10Hz",
    "excitement": "+15Hz",
    "surprise": "+12Hz",
    "anger": "+5Hz",
    "fear": "+15Hz",
    "sadness": "-10Hz",
    "disgust": "-5Hz",
    "trust": "+0Hz",
    "anticipation": "+5Hz",
    "love": "-5Hz",
    "gratitude": "+0Hz",
    "admiration": "+5Hz",
    "guilt": "-12Hz",
    "shame": "-15Hz",
    "pride": "+8Hz",
    "relief": "-5Hz",
    "hope": "+5Hz",
    "nostalgia": "-5Hz",
    "confusion": "+3Hz",
    "boredom": "-8Hz",
    "interest": "+3Hz",
    "serenity": "-5Hz",
    "anxiety": "+12Hz",
    "frustration": "+8Hz",
    "disappointment": "-8Hz",
    "jealousy": "+5Hz",
    "compassion": "-3Hz",
    "awe": "-3Hz",
    "amusement": "+8Hz",
    "contentment": "-3Hz",
}


@dataclass
class SubtitleLine:
    text: str
    start_time: float = 0.0
    end_time: float = 0.0
    speaker: str = ""
    emotion: str = ""


class SubtitleManager:
    def __init__(self):
        self.enabled: bool = False
        self.lines: List[SubtitleLine] = []
        self._on_subtitle: Optional[Callable[[SubtitleLine], None]] = None

    def toggle(self) -> bool:
        self.enabled = not self.enabled
        return self.enabled

    def set_enabled(self, enabled: bool):
        self.enabled = enabled

    def add_line(self, line: SubtitleLine):
        self.lines.append(line)
        if self.enabled and self._on_subtitle:
            self._on_subtitle(line)

    def on_subtitle(self, callback: Callable[[SubtitleLine], None]):
        self._on_subtitle = callback

    def get_recent(self, count: int = 10) -> List[SubtitleLine]:
        return self.lines[-count:]

    def clear(self):
        self.lines.clear()


class TTSService:
    def __init__(self, config: Optional[Dict] = None):
        cfg = config or {}
        tts_cfg = cfg.get("tts", {})

        self.config = TTSConfig(
            backend=TTSBackend(tts_cfg.get("backend", "edge")),
            voice=tts_cfg.get("voice", "zh-CN-XiaoxiaoNeural"),
            speed=tts_cfg.get("speed", 1.0),
            pitch=tts_cfg.get("pitch", "+0Hz"),
            volume=tts_cfg.get("volume", "+0%"),
            azure_key=tts_cfg.get("azure_key", ""),
            azure_region=tts_cfg.get("azure_region", "eastasia"),
            openai_api_key=tts_cfg.get("openai_api_key", ""),
            openai_base_url=tts_cfg.get("openai_base_url", "https://api.openai.com/v1"),
            openai_model=tts_cfg.get("openai_model", "tts-1"),
            openai_voice=tts_cfg.get("openai_voice", "alloy"),
        )

        self.subtitle = SubtitleManager()
        self._output_dir = cfg.get("tts_output_dir", "data/tts_cache")
        os.makedirs(self._output_dir, exist_ok=True)
        self._audio_callback: Optional[Callable[[bytes], None]] = None

        logger.info(f"TTS Service initialized with backend: {self.config.backend}")

    def set_character_voice(
        self,
        gender: str = "",
        timbre: str = "",
        speed: str = "",
    ):
        gender_key = "other"
        if "男" in gender:
            gender_key = "male"
        elif "女" in gender:
            gender_key = "female"

        timbre_key = "default"
        timbre_lower = timbre.lower()
        for t in ["gentle", "cheerful", "mature", "lively"]:
            if t in timbre_lower:
                timbre_key = t
                break
        if "温柔" in timbre:
            timbre_key = "gentle"
        elif "活泼" in timbre or "开朗" in timbre:
            timbre_key = "cheerful"
        elif "成熟" in timbre or "稳重" in timbre:
            timbre_key = "mature"
        elif "明亮" in timbre or "清脆" in timbre:
            timbre_key = "lively"

        voice = VOICE_PRESETS.get(gender_key, {}).get(
            timbre_key, "zh-CN-XiaoxiaoNeural"
        )
        self.config.voice = voice

        if "快" in speed:
            self.config.speed = 1.2
        elif "慢" in speed:
            self.config.speed = 0.85

        logger.info(f"Character voice set: {voice} (gender={gender_key}, timbre={timbre_key})")

    def set_emotion_modulation(self, emotion: str):
        speed = EMOTION_SPEED_MAP.get(emotion, 1.0)
        pitch = EMOTION_PITCH_MAP.get(emotion, "+0Hz")
        self.config.speed = speed
        self.config.pitch = pitch

    def on_audio(self, callback: Callable[[bytes], None]):
        self._audio_callback = callback

    async def speak(
        self,
        text: str,
        emotion: str = "",
        speaker_name: str = "companion",
    ) -> Optional[bytes]:
        if not text.strip():
            return None

        original_speed = self.config.speed
        original_pitch = self.config.pitch

        if emotion:
            self.set_emotion_modulation(emotion)

        try:
            if self.config.backend == TTSBackend.EDGE:
                audio_data = await self._speak_edge(text)
            elif self.config.backend == TTSBackend.AZURE:
                audio_data = await self._speak_azure(text)
            elif self.config.backend == TTSBackend.OPENAI:
                audio_data = await self._speak_openai(text)
            else:
                logger.warning(f"Unknown TTS backend: {self.config.backend}")
                audio_data = None

            if audio_data and self._audio_callback:
                self._audio_callback(audio_data)

            if self.subtitle.enabled:
                self.subtitle.add_line(SubtitleLine(
                    text=text,
                    speaker=speaker_name,
                    emotion=emotion,
                ))

            return audio_data
        finally:
            self.config.speed = original_speed
            self.config.pitch = original_pitch

    async def _speak_edge(self, text: str) -> Optional[bytes]:
        try:
            import edge_tts

            communicate = edge_tts.Communicate(
                text=text,
                voice=self.config.voice,
                rate=f"{int((self.config.speed - 1.0) * 100):+d}%",
                pitch=self.config.pitch,
                volume=self.config.volume,
            )

            audio_chunks = []
            subtitle_times = []

            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_chunks.append(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    subtitle_times.append({
                        "text": chunk.get("text", ""),
                        "offset": chunk.get("offset", 0),
                        "duration": chunk.get("duration", 0),
                    })

            if not audio_chunks:
                logger.warning("No audio data from edge-tts")
                return None

            audio_bytes = b"".join(audio_chunks)

            if subtitle_times and self.subtitle.enabled:
                total_offset = subtitle_times[0]["offset"] / 1e7
                words_text = "".join(s["text"] for s in subtitle_times)
                duration = sum(s["duration"] for s in subtitle_times) / 1e7
                if self.subtitle.lines:
                    last = self.subtitle.lines[-1]
                    last.start_time = total_offset
                    last.end_time = total_offset + duration

            return audio_bytes
        except ImportError:
            logger.error("edge-tts not installed. Run: pip install edge-tts")
            return None
        except Exception as e:
            logger.error(f"Edge TTS error: {e}")
            return None

    async def _speak_azure(self, text: str) -> Optional[bytes]:
        try:
            import httpx

            ssml = f"""<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="zh-CN">
    <voice name="{self.config.voice}">
        <prosody rate="{self.config.speed}" pitch="{self.config.pitch}" volume="{self.config.volume}">
            {text}
        </prosody>
    </voice>
</speak>"""

            url = f"https://{self.config.azure_region}.tts.speech.microsoft.com/cognitiveservices/v1"

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    url,
                    content=ssml.encode("utf-8"),
                    headers={
                        "Ocp-Apim-Subscription-Key": self.config.azure_key,
                        "Content-Type": "application/ssml+xml",
                        "X-Microsoft-OutputFormat": "audio-16khz-128kbitrate-mono-mp3",
                    },
                )
                response.raise_for_status()
                return response.content
        except ImportError:
            logger.error("httpx not installed")
            return None
        except Exception as e:
            logger.error(f"Azure TTS error: {e}")
            return None

    async def _speak_openai(self, text: str) -> Optional[bytes]:
        try:
            import httpx

            url = f"{self.config.openai_base_url}/audio/speech"

            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    url,
                    json={
                        "model": self.config.openai_model,
                        "input": text,
                        "voice": self.config.openai_voice,
                        "speed": self.config.speed,
                    },
                    headers={
                        "Authorization": f"Bearer {self.config.openai_api_key}",
                        "Content-Type": "application/json",
                    },
                )
                response.raise_for_status()
                return response.content
        except ImportError:
            logger.error("httpx not installed")
            return None
        except Exception as e:
            logger.error(f"OpenAI TTS error: {e}")
            return None

    async def speak_stream(
        self,
        text: str,
        emotion: str = "",
        speaker_name: str = "companion",
    ) -> AsyncIterator[bytes]:
        audio = await self.speak(text, emotion, speaker_name)
        if audio:
            yield audio

    def save_to_file(self, audio_data: bytes, filename: str = "") -> str:
        if not filename:
            import hashlib
            hash_suffix = hashlib.md5(audio_data).hexdigest()[:12]
            filename = f"tts_{hash_suffix}.mp3"
        filepath = os.path.join(self._output_dir, filename)
        with open(filepath, "wb") as f:
            f.write(audio_data)
        return filepath

    async def get_available_voices(self) -> List[Dict]:
        try:
            import edge_tts
            voices = await edge_tts.list_voices()
            zh_voices = []
            for v in voices:
                if v["Locale"].startswith("zh-"):
                    zh_voices.append({
                        "name": v["ShortName"],
                        "locale": v["Locale"],
                        "gender": v["Gender"],
                        "friendly_name": v.get("FriendlyName", v["ShortName"]),
                    })
            return zh_voices
        except Exception as e:
            logger.error(f"Failed to list voices: {e}")
            return []
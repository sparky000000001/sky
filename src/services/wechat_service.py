import asyncio
import threading
import queue
import time
from typing import Optional, Callable, Dict, List, Any, Union
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
from loguru import logger


class WeChatBackend(str, Enum):
    WECHATY = "wechaty"
    CALLBACK = "callback"


class MessageType(str, Enum):
    TEXT = "text"
    VOICE = "voice"
    IMAGE = "image"
    VIDEO = "video"


@dataclass
class WeChatMessage:
    msg_id: str = ""
    msg_type: MessageType = MessageType.TEXT
    content: str = ""
    sender_id: str = ""
    sender_name: str = ""
    sender_remark: str = ""
    room_id: str = ""
    room_name: str = ""
    is_group: bool = False
    is_mentioned: bool = False
    voice_data: Optional[bytes] = None
    voice_format: str = ""
    raw_data: Dict = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class WeChatConfig:
    backend: WeChatBackend = WeChatBackend.WECHATY
    wechaty_token: str = ""
    wechaty_endpoint: str = ""
    puppet: str = "wechaty-puppet-wechat"
    auto_reply: bool = True
    reply_to_self: bool = False
    allowed_users: List[str] = field(default_factory=list)
    allowed_groups: List[str] = field(default_factory=list)
    blocked_users: List[str] = field(default_factory=list)
    max_reply_length: int = 500
    image_recognition: bool = False
    voice_to_text: bool = False
    text_to_voice: bool = False
    reply_delay: float = 0.0


class WeChatService:
    def __init__(self, config: Optional[Dict] = None):
        cfg = config or {}
        wx_cfg = cfg.get("wechat", {})

        self.config = WeChatConfig(
            backend=WeChatBackend(wx_cfg.get("backend", "wechaty")),
            wechaty_token=wx_cfg.get("wechaty_token", ""),
            wechaty_endpoint=wx_cfg.get("wechaty_endpoint", ""),
            puppet=wx_cfg.get("puppet", "wechaty-puppet-wechat"),
            auto_reply=wx_cfg.get("auto_reply", True),
            reply_to_self=wx_cfg.get("reply_to_self", False),
            allowed_users=wx_cfg.get("allowed_users", []),
            allowed_groups=wx_cfg.get("allowed_groups", []),
            blocked_users=wx_cfg.get("blocked_users", []),
            max_reply_length=wx_cfg.get("max_reply_length", 500),
            image_recognition=wx_cfg.get("image_recognition", False),
            voice_to_text=wx_cfg.get("voice_to_text", False),
            text_to_voice=wx_cfg.get("text_to_voice", False),
            reply_delay=wx_cfg.get("reply_delay", 0.0),
        )

        self._is_running = False
        self._bot = None
        self._companion = None
        self._tts_service = None
        self._stt_service = None

        self._message_queue: queue.Queue = queue.Queue()
        self._reply_queue: queue.Queue = queue.Queue()
        self._process_thread: Optional[threading.Thread] = None

        self._on_message: Optional[Callable[[WeChatMessage], Optional[str]]] = None
        self._message_handlers: Dict[str, List[Callable]] = {
            "text": [],
            "voice": [],
            "image": [],
            "video": [],
            "all": [],
        }

        self._pending_replies: Dict[str, asyncio.Task] = {}

        self.message_history: List[Dict] = []
        self.max_history = 1000

        logger.info(f"WeChat Service initialized with backend: {self.config.backend}")

    def attach_companion(self, companion):
        self._companion = companion

    def attach_tts(self, tts_service):
        self._tts_service = tts_service

    def attach_stt(self, stt_service):
        self._stt_service = stt_service

    def set_reply_handler(self, handler: Callable[[WeChatMessage], Optional[str]]):
        self._on_message = handler

    def add_message_handler(
        self,
        handler: Callable[[WeChatMessage], None],
        msg_type: str = "all",
    ):
        if msg_type in self._message_handlers:
            self._message_handlers[msg_type].append(handler)

    def _should_reply(self, msg: WeChatMessage) -> bool:
        if not self.config.auto_reply:
            return False

        if not self.config.reply_to_self and msg.sender_id == "self":
            return False

        if self.config.blocked_users:
            if msg.sender_id in self.config.blocked_users:
                return False

        if self.config.allowed_users:
            if msg.sender_id not in self.config.allowed_users:
                return False

        if msg.is_group and self.config.allowed_groups:
            if msg.room_id not in self.config.allowed_groups:
                return False

        if msg.is_group and not msg.is_mentioned:
            return False

        return True

    async def process_message(self, msg: WeChatMessage) -> Optional[str]:
        for handler in self._message_handlers.get("all", []):
            try:
                handler(msg)
            except Exception as e:
                logger.error(f"Handler error: {e}")

        type_handlers = self._message_handlers.get(msg.msg_type.value, [])
        for handler in type_handlers:
            try:
                handler(msg)
            except Exception as e:
                logger.error(f"Handler error: {e}")

        if not self._should_reply(msg):
            return None

        if self._on_message:
            try:
                return self._on_message(msg)
            except Exception as e:
                logger.error(f"Reply handler error: {e}")
                return None

        if self._companion:
            return await self._process_with_companion(msg)

        return None

    async def _process_with_companion(self, msg: WeChatMessage) -> Optional[str]:
        prefix = ""
        if msg.sender_name:
            prefix = f"{msg.sender_name}说："

        text_content = msg.content

        if msg.msg_type == MessageType.VOICE and self._stt_service:
            if msg.voice_data:
                text_content = await self._stt_service.transcribe_bytes(
                    msg.voice_data, msg.voice_format or "wav"
                )
            elif self.config.voice_to_text:
                logger.warning("Voice data not available for transcription")

        if not text_content.strip():
            return None

        full_input = prefix + text_content if prefix else text_content

        try:
            if hasattr(self._companion, "chat_async"):
                response = await self._companion.chat_async(full_input)
            else:
                response = self._companion.chat(full_input)

            if response and len(response) > self.config.max_reply_length:
                response = response[:self.config.max_reply_length] + "..."

            return response
        except Exception as e:
            logger.error(f"Companion chat error: {e}")
            return None

    async def send_text(self, content: str, to_user_id: str = "") -> bool:
        if self._bot and hasattr(self._bot, "say"):
            try:
                await self._bot.say(content, to_user_id)
                return True
            except Exception as e:
                logger.error(f"Send text error: {e}")
                return False
        return False

    async def send_voice(
        self, content: str, to_user_id: str = "", emotion: str = ""
    ) -> bool:
        if not self._tts_service:
            logger.warning("TTS service not attached, sending as text")
            return await self.send_text(content, to_user_id)

        audio_data = await self._tts_service.speak(content, emotion=emotion)
        if not audio_data:
            return await self.send_text(content, to_user_id)

        filepath = self._tts_service.save_to_file(audio_data)

        if self._bot and hasattr(self._bot, "say"):
            try:
                await self._bot.say_file(filepath, to_user_id)
                return True
            except Exception as e:
                logger.error(f"Send voice error: {e}")
                return await self.send_text(content, to_user_id)
        return False

    async def start_wechaty(self):
        try:
            from wechaty import Wechaty, Contact, Message, Room

            options = {}
            if self.config.wechaty_token:
                options["token"] = self.config.wechaty_token
            if self.config.wechaty_endpoint:
                options["endpoint"] = self.config.wechaty_endpoint
            if self.config.puppet:
                options["puppet"] = self.config.puppet

            bot = Wechaty(options=options) if options else Wechaty()

            service = self

            async def on_message(msg: Message):
                if msg.self():
                    return

                talker = msg.talker()
                room = msg.room()

                wx_msg = WeChatMessage(
                    msg_id=msg.message_id,
                    msg_type=MessageType.TEXT,
                    content=msg.text(),
                    sender_id=talker.contact_id if talker else "",
                    sender_name=talker.name if talker else "",
                    is_group=room is not None,
                    is_mentioned=await msg.mention_self() if room else False,
                    room_id=room.room_id if room else "",
                )

                try:
                    await service.process_message(wx_msg)
                except Exception as e:
                    logger.error(f"Message processing error: {e}")

            bot.on("message", on_message)

            async def on_login(contact: Contact):
                logger.info(f"WeChat logged in as: {contact.name}")

            bot.on("login", on_login)

            self._bot = bot
            self._is_running = True
            logger.info("Starting Wechaty bot...")
            await bot.start()

        except ImportError:
            logger.error(
                "wechaty not installed. "
                "Install with: pip install wechaty"
            )
        except Exception as e:
            logger.error(f"Wechaty start error: {e}")

    async def stop_wechaty(self):
        self._is_running = False
        if self._bot:
            try:
                await self._bot.stop()
                logger.info("Wechaty bot stopped")
            except Exception as e:
                logger.error(f"Wechaty stop error: {e}")

    def start_callback_mode(
        self,
        send_func: Callable[[str, str], bool],
    ):
        self._send_callback = send_func
        self._is_running = True
        logger.info("WeChat callback mode started")

    def receive_callback_message(self, msg: WeChatMessage):
        self._message_queue.put(msg)

    def start_processing_loop(self):
        def _loop():
            while self._is_running:
                try:
                    msg = self._message_queue.get(timeout=1.0)
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    response = loop.run_until_complete(self.process_message(msg))
                    if response:
                        self._reply_queue.put({
                            "response": response,
                            "to_user": msg.sender_id,
                            "original_msg": msg,
                        })
                    loop.close()
                except queue.Empty:
                    continue
                except Exception as e:
                    logger.error(f"Processing loop error: {e}")

        self._process_thread = threading.Thread(target=_loop, daemon=True)
        self._process_thread.start()
        logger.info("Message processing loop started")

    def get_pending_replies(self) -> List[Dict]:
        replies = []
        while not self._reply_queue.empty():
            try:
                replies.append(self._reply_queue.get_nowait())
            except queue.Empty:
                break
        return replies

    def stop(self):
        self._is_running = False
        if self._process_thread:
            self._process_thread.join(timeout=5)

    def get_status(self) -> Dict:
        return {
            "is_running": self._is_running,
            "backend": self.config.backend,
            "auto_reply": self.config.auto_reply,
            "message_queue_size": self._message_queue.qsize(),
            "reply_queue_size": self._reply_queue.qsize(),
            "history_count": len(self.message_history),
            "allowed_users": self.config.allowed_users,
            "allowed_groups": self.config.allowed_groups,
            "features": {
                "voice_to_text": self.config.voice_to_text,
                "text_to_voice": self.config.text_to_voice,
                "image_recognition": self.config.image_recognition,
            },
        }
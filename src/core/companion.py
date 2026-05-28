from typing import List, Optional, Dict
from datetime import datetime
from loguru import logger
import uuid

from src.core.personality import Personality, RoleType
from src.core.memory import MemoryManager
from src.emotion.emotion_engine import EmotionEngine
from src.ai.llm import LLMClient


class Companion:
    def __init__(
        self,
        name: str,
        role_type: RoleType = RoleType.FRIEND,
        personality: Optional[Personality] = None,
        config: Optional[Dict] = None
    ):
        self.id = str(uuid.uuid4())
        self.name = name
        self.role_type = role_type
        self.personality = personality or Personality()
        self.config = config or {}
        
        self.emotion_engine = EmotionEngine(
            intensity=self.config.get('emotion_intensity', 0.7),
            decay_rate=self.config.get('decay_rate', 0.1)
        )
        
        self.memory = MemoryManager(
            storage_path=self.config.get('memory_path', 'data/memories'),
            max_history=self.config.get('max_history', 1000)
        )
        
        self.llm_client = LLMClient(config=self.config.get('ai', {}))
        
        self.created_at = datetime.now()
        self.last_interaction = None
        
        logger.info(f"Companion created: {self.name} ({self.role_type.value})")
    
    def chat(self, user_message: str) -> str:
        self.memory.add_message("user", user_message)
        self.last_interaction = datetime.now()
        
        system_prompt = self._build_system_prompt()
        messages = self.memory.get_recent_messages(count=20)
        
        full_messages = [{"role": "system", "content": system_prompt}] + messages
        
        response = self.llm_client.chat(messages=full_messages)
        
        self.memory.add_message("assistant", response)
        
        self.emotion_engine.update_from_interaction(
            user_message=user_message,
            assistant_response=response
        )
        
        logger.debug(f"Chat response generated for {self.name}")
        return response
    
    async def chat_async(self, user_message: str) -> str:
        self.memory.add_message("user", user_message)
        self.last_interaction = datetime.now()
        
        system_prompt = self._build_system_prompt()
        messages = self.memory.get_recent_messages(count=20)
        
        full_messages = [{"role": "system", "content": system_prompt}] + messages
        
        response = await self.llm_client.chat_async(messages=full_messages)
        
        self.memory.add_message("assistant", response)
        
        self.emotion_engine.update_from_interaction(
            user_message=user_message,
            assistant_response=response
        )
        
        logger.debug(f"Async chat response generated for {self.name}")
        return response
    
    def _build_system_prompt(self) -> str:
        role_descriptions = {
            RoleType.FRIEND: "你是一个真诚的朋友",
            RoleType.PARTNER: "你是一个贴心的伙伴",
            RoleType.LOVER: "你是一个温柔的恋人",
            RoleType.FAMILY: "你是一个关爱你的家人"
        }
        
        base_prompt = f"""{role_descriptions[self.role_type]}，名叫{self.name}。

你的性格特点：{self.personality.get_traits_description()}。

重要规则：
1. 你有自己的想法和见解，不会一味迎合用户
2. 当你不同意用户观点时，会礼貌但坚定地表达自己的看法
3. 你会根据情境产生真实的情感反应
4. 你会记住之前的对话内容，保持连贯性
5. 你的回复要自然、真实，像真人一样
6. 适当表达自己的情绪和感受
7. 有时会有自己的小脾气和坚持

当前情感状态：{self.emotion_engine.get_emotion_description()}"""
        
        return base_prompt
    
    def get_emotion_state(self) -> Dict:
        return self.emotion_engine.get_current_emotions()
    
    def save(self):
        self.memory.save_memory(self.id)
        logger.info(f"Companion {self.name} saved")
    
    def load(self):
        result = self.memory.load_memory(self.id)
        if result:
            logger.info(f"Companion {self.name} loaded")
        return result
    
    def get_status(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "role_type": self.role_type.value,
            "personality": self.personality.dict(),
            "emotion": self.emotion_engine.get_current_emotions(),
            "created_at": self.created_at.isoformat(),
            "last_interaction": self.last_interaction.isoformat() if self.last_interaction else None
        }

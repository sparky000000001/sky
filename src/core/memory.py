from typing import List, Dict, Optional
from datetime import datetime
import json
import os
from loguru import logger


class Message:
    def __init__(self, role: str, content: str, timestamp: Optional[datetime] = None):
        self.role = role
        self.content = content
        self.timestamp = timestamp or datetime.now()
    
    def to_dict(self) -> dict:
        return {
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp.isoformat()
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Message':
        return cls(
            role=data["role"],
            content=data["content"],
            timestamp=datetime.fromisoformat(data["timestamp"])
        )


class MemoryManager:
    def __init__(self, storage_path: str = "data/memories", max_history: int = 1000):
        self.storage_path = storage_path
        self.max_history = max_history
        self.short_term_memory: List[Message] = []
        self.long_term_memory: Dict[str, any] = {}
        
        os.makedirs(storage_path, exist_ok=True)
    
    def add_message(self, role: str, content: str):
        message = Message(role=role, content=content)
        self.short_term_memory.append(message)
        
        if len(self.short_term_memory) > self.max_history:
            self.short_term_memory = self.short_term_memory[-self.max_history:]
        
        logger.debug(f"Added message to memory: {role}")
    
    def get_recent_messages(self, count: int = 10) -> List[Dict]:
        messages = self.short_term_memory[-count:]
        return [msg.to_dict() for msg in messages]
    
    def get_all_messages(self) -> List[Dict]:
        return [msg.to_dict() for msg in self.short_term_memory]
    
    def save_memory(self, companion_id: str):
        filepath = os.path.join(self.storage_path, f"{companion_id}_memory.json")
        data = {
            "short_term": [msg.to_dict() for msg in self.short_term_memory],
            "long_term": self.long_term_memory,
            "saved_at": datetime.now().isoformat()
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Memory saved for {companion_id}")
    
    def load_memory(self, companion_id: str) -> bool:
        filepath = os.path.join(self.storage_path, f"{companion_id}_memory.json")
        
        if not os.path.exists(filepath):
            return False
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self.short_term_memory = [
            Message.from_dict(msg) for msg in data.get("short_term", [])
        ]
        self.long_term_memory = data.get("long_term", {})
        
        logger.info(f"Memory loaded for {companion_id}")
        return True
    
    def add_long_term_memory(self, key: str, value: any):
        self.long_term_memory[key] = value
    
    def get_long_term_memory(self, key: Optional[str] = None) -> any:
        if key:
            return self.long_term_memory.get(key)
        return self.long_term_memory
    
    def clear_memory(self):
        self.short_term_memory.clear()
        self.long_term_memory.clear()
        logger.info("Memory cleared")

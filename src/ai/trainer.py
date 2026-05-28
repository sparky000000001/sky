from typing import List, Dict, Optional
import json
import os
from loguru import logger
from datetime import datetime


class RoleTrainer:
    def __init__(self, companion):
        self.companion = companion
        self.training_data: List[Dict] = []
        self.training_history: List[Dict] = []
    
    def add_training_data(self, user_input: str, expected_response: str, context: Optional[Dict] = None):
        self.training_data.append({
            "user_input": user_input,
            "expected_response": expected_response,
            "context": context or {},
            "timestamp": datetime.now().isoformat()
        })
        logger.debug(f"Training data added: {len(self.training_data)} total")
    
    def train_from_conversations(self, filepath: str):
        if not os.path.exists(filepath):
            logger.error(f"Training data file not found: {filepath}")
            return
        
        with open(filepath, 'r', encoding='utf-8') as f:
            conversations = json.load(f)
        
        for conv in conversations:
            if 'user' in conv and 'assistant' in conv:
                self.add_training_data(
                    user_input=conv['user'],
                    expected_response=conv['assistant'],
                    context=conv.get('context', {})
                )
        
        logger.info(f"Loaded {len(self.training_data)} training samples from {filepath}")
    
    def train_from_memories(self):
        messages = self.companion.memory.get_all_messages()
        
        for i in range(0, len(messages) - 1, 2):
            if messages[i]['role'] == 'user' and messages[i+1]['role'] == 'assistant':
                self.add_training_data(
                    user_input=messages[i]['content'],
                    expected_response=messages[i+1]['content']
                )
        
        logger.info(f"Extracted {len(self.training_data)} training samples from memories")
    
    def save_training_data(self, filepath: str):
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.training_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Training data saved to {filepath}")
    
    def load_training_data(self, filepath: str):
        if not os.path.exists(filepath):
            logger.error(f"Training data file not found: {filepath}")
            return False
        
        with open(filepath, 'r', encoding='utf-8') as f:
            self.training_data = json.load(f)
        
        logger.info(f"Loaded {len(self.training_data)} training samples")
        return True
    
    def get_training_stats(self) -> Dict:
        return {
            "total_samples": len(self.training_data),
            "training_history": self.training_history,
            "last_training": self.training_history[-1]['timestamp'] if self.training_history else None
        }
    
    def export_model(self, filepath: str):
        model_data = {
            "companion_name": self.companion.name,
            "role_type": self.companion.role_type.value,
            "personality": self.companion.personality.dict(),
            "training_data": self.training_data,
            "training_history": self.training_history,
            "exported_at": datetime.now().isoformat()
        }
        
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(model_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Model exported to {filepath}")
    
    def import_model(self, filepath: str):
        if not os.path.exists(filepath):
            logger.error(f"Model file not found: {filepath}")
            return False
        
        with open(filepath, 'r', encoding='utf-8') as f:
            model_data = json.load(f)
        
        self.training_data = model_data.get('training_data', [])
        self.training_history = model_data.get('training_history', [])
        
        logger.info(f"Model imported from {filepath}")
        return True

from typing import Dict, Optional
from pydantic import BaseModel
import yaml
import os
from loguru import logger


class AppConfig(BaseModel):
    name: str = "Virtual Companion"
    version: str = "0.1.0"
    debug: bool = False


class Config:
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = config_path
        self.data: Dict = {}
        self.load()
    
    def load(self):
        if not os.path.exists(self.config_path):
            logger.warning(f"Config file not found: {self.config_path}, using defaults")
            self.data = self._get_default_config()
            return
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.data = yaml.safe_load(f)
            logger.info(f"Config loaded from {self.config_path}")
        except Exception as e:
            logger.error(f"Failed to load config: {e}")
            self.data = self._get_default_config()
    
    def save(self):
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                yaml.dump(self.data, f, default_flow_style=False, allow_unicode=True)
            logger.info(f"Config saved to {self.config_path}")
        except Exception as e:
            logger.error(f"Failed to save config: {e}")
    
    def get(self, key: str, default=None):
        keys = key.split('.')
        value = self.data
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default
        return value
    
    def set(self, key: str, value):
        keys = key.split('.')
        config = self.data
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value
    
    def _get_default_config(self) -> Dict:
        return {
            'app': {
                'name': 'Virtual Companion',
                'version': '0.1.0',
                'debug': False
            },
            'ai': {
                'mode': 'api',
                'api': {
                    'provider': 'openai',
                    'api_key': '',
                    'base_url': 'https://api.openai.com/v1',
                    'model': 'gpt-4',
                    'temperature': 0.8,
                    'max_tokens': 2000
                }
            },
            'companion': {
                'default_role': 'friend',
                'personality': {
                    'openness': 0.7,
                    'conscientiousness': 0.6,
                    'extraversion': 0.5,
                    'agreeableness': 0.5,
                    'neuroticism': 0.3
                },
                'emotion': {
                    'enabled': True,
                    'intensity': 0.7,
                    'decay_rate': 0.1
                }
            },
            'memory': {
                'enabled': True,
                'storage_path': 'data/memories',
                'max_history': 1000,
                'summary_interval': 50
            },
            'hardware': {
                'camera': {
                    'enabled': False,
                    'device_id': 0,
                    'fps': 30,
                    'resolution': [640, 480]
                }
            },
            'server': {
                'host': '0.0.0.0',
                'port': 8000,
                'cors_origins': ['*']
            }
        }

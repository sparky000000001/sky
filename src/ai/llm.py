from typing import List, Dict, Optional
from loguru import logger
import httpx


class LLMClient:
    def __init__(self, config: Dict):
        self.mode = config.get('mode', 'api')
        self.api_config = config.get('api', {})
        self.local_config = config.get('local', {})
        
        self.api_key = self.api_config.get('api_key', '')
        self.base_url = self.api_config.get('base_url', 'https://api.openai.com/v1')
        self.model = self.api_config.get('model', 'gpt-4')
        self.temperature = self.api_config.get('temperature', 0.8)
        self.max_tokens = self.api_config.get('max_tokens', 2000)
        
        self.local_model = None
        if self.mode == 'local':
            self._load_local_model()
    
    def _load_local_model(self):
        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer
            import torch
            
            model_path = self.local_config.get('model_path', 'data/models/local_model')
            device = self.local_config.get('device', 'cpu')
            
            logger.info(f"Loading local model from {model_path}")
            self.tokenizer = AutoTokenizer.from_pretrained(model_path)
            self.model_obj = AutoModelForCausalLM.from_pretrained(model_path)
            self.model_obj.to(device)
            logger.info("Local model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load local model: {e}")
            self.mode = 'api'
    
    def chat(self, messages: List[Dict]) -> str:
        if self.mode == 'api':
            return self._chat_api(messages)
        else:
            return self._chat_local(messages)
    
    async def chat_async(self, messages: List[Dict]) -> str:
        if self.mode == 'api':
            return await self._chat_api_async(messages)
        else:
            return self._chat_local(messages)
    
    def _chat_api(self, messages: List[Dict]) -> str:
        try:
            import openai
            
            client = openai.OpenAI(
                api_key=self.api_key,
                base_url=self.base_url
            )
            
            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"API chat error: {e}")
            return f"抱歉，我遇到了一些问题：{str(e)}"
    
    async def _chat_api_async(self, messages: List[Dict]) -> str:
        try:
            import openai
            
            client = openai.AsyncOpenAI(
                api_key=self.api_key,
                base_url=self.base_url
            )
            
            response = await client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Async API chat error: {e}")
            return f"抱歉，我遇到了一些问题：{str(e)}"
    
    def _chat_local(self, messages: List[Dict]) -> str:
        try:
            import torch
            
            prompt = self._format_messages_to_prompt(messages)
            inputs = self.tokenizer(prompt, return_tensors="pt").to(self.local_config.get('device', 'cpu'))
            
            with torch.no_grad():
                outputs = self.model_obj.generate(
                    **inputs,
                    max_new_tokens=self.max_tokens,
                    temperature=self.temperature,
                    do_sample=True
                )
            
            response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            return response[len(prompt):]
        except Exception as e:
            logger.error(f"Local chat error: {e}")
            return f"抱歉，我遇到了一些问题：{str(e)}"
    
    def _format_messages_to_prompt(self, messages: List[Dict]) -> str:
        prompt = ""
        for msg in messages:
            role = msg.get('role', 'user')
            content = msg.get('content', '')
            if role == 'system':
                prompt += f"System: {content}\n"
            elif role == 'user':
                prompt += f"User: {content}\n"
            elif role == 'assistant':
                prompt += f"Assistant: {content}\n"
        prompt += "Assistant: "
        return prompt

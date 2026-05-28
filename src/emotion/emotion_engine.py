from typing import Dict, List, Optional
from datetime import datetime
from loguru import logger
import re

from src.emotion.emotion_types import EmotionType, BasicEmotion


class EmotionEngine:
    def __init__(self, intensity: float = 0.7, decay_rate: float = 0.1):
        self.base_intensity = intensity
        self.decay_rate = decay_rate
        self.emotions: Dict[EmotionType, BasicEmotion] = {}
        self.emotion_history: List[Dict] = []
        self.mood_baseline = 0.5
        
        self._init_emotion_durations()
    
    def _init_emotion_durations(self):
        self.emotion_durations = {
            EmotionType.JOY: 5.0,
            EmotionType.SADNESS: 8.0,
            EmotionType.ANGER: 4.0,
            EmotionType.FEAR: 3.0,
            EmotionType.SURPRISE: 2.0,
            EmotionType.DISGUST: 3.0,
            EmotionType.TRUST: 10.0,
            EmotionType.ANTICIPATION: 6.0,
            EmotionType.LOVE: 15.0,
            EmotionType.PRIDE: 5.0,
            EmotionType.SHAME: 7.0,
            EmotionType.GUILT: 6.0,
            EmotionType.JEALOUSY: 5.0,
            EmotionType.GRATITUDE: 8.0,
            EmotionType.DISAPPOINTMENT: 6.0,
            EmotionType.HOPE: 7.0,
            EmotionType.ANXIETY: 4.0,
            EmotionType.CONTENTMENT: 10.0,
            EmotionType.LONELINESS: 12.0,
            EmotionType.EMPATHY: 6.0
        }
    
    def add_emotion(self, emotion_type: EmotionType, intensity: float, trigger: str = ""):
        intensity *= self.base_intensity
        
        if emotion_type in self.emotions and self.emotions[emotion_type].is_active():
            existing = self.emotions[emotion_type]
            intensity = max(existing.intensity, intensity)
            duration = max(existing.remaining_duration, self.emotion_durations[emotion_type])
        else:
            duration = self.emotion_durations[emotion_type]
        
        self.emotions[emotion_type] = BasicEmotion(
            emotion_type=emotion_type,
            intensity=intensity,
            duration=duration,
            trigger=trigger
        )
        
        logger.debug(f"Emotion added: {emotion_type.value} (intensity: {intensity:.2f})")
    
    def update_emotions(self, delta_time: float = 1.0):
        for emotion in list(self.emotions.values()):
            emotion.update(delta_time)
        
        self.emotions = {
            k: v for k, v in self.emotions.items() if v.is_active()
        }
    
    def update_from_interaction(self, user_message: str, assistant_response: str):
        self._analyze_user_message(user_message)
        self.update_emotions()
        self._record_emotion_state()
    
    def _analyze_user_message(self, message: str):
        message_lower = message.lower()
        
        positive_patterns = [
            (r'(谢谢|感谢|感激)', EmotionType.GRATITUDE, 0.6),
            (r'(喜欢|爱|爱你|好喜欢)', EmotionType.LOVE, 0.8),
            (r'(开心|高兴|快乐|棒|太好了)', EmotionType.JOY, 0.7),
            (r'(相信|信任)', EmotionType.TRUST, 0.6),
            (r'(期待|希望)', EmotionType.HOPE, 0.5),
            (r'(惊喜|哇|天哪)', EmotionType.SURPRISE, 0.6),
        ]
        
        negative_patterns = [
            (r'(生气|愤怒|可恶)', EmotionType.ANGER, 0.7),
            (r'(难过|伤心|悲伤|哭)', EmotionType.SADNESS, 0.7),
            (r'(失望)', EmotionType.DISAPPOINTMENT, 0.6),
            (r'(害怕|担心|恐惧)', EmotionType.FEAR, 0.6),
            (r'(讨厌|恶心)', EmotionType.DISGUST, 0.6),
            (r'(孤独|寂寞)', EmotionType.LONELINESS, 0.7),
            (r'(焦虑|紧张)', EmotionType.ANXIETY, 0.5),
        ]
        
        complex_patterns = [
            (r'(嫉妒|羡慕)', EmotionType.JEALOUSY, 0.6),
            (r'(抱歉|对不起|惭愧)', EmotionType.EMPATHY, 0.5),
            (r'(骄傲|自豪)', EmotionType.PRIDE, 0.6),
        ]
        
        for pattern, emotion, intensity in positive_patterns + negative_patterns + complex_patterns:
            if re.search(pattern, message_lower):
                self.add_emotion(emotion, intensity, trigger=message[:50])
    
    def get_current_emotions(self) -> Dict:
        active_emotions = {
            k.value: v.to_dict()
            for k, v in self.emotions.items()
            if v.is_active()
        }
        
        dominant_emotion = None
        max_intensity = 0
        for emotion_data in active_emotions.values():
            if emotion_data["intensity"] > max_intensity:
                max_intensity = emotion_data["intensity"]
                dominant_emotion = emotion_data["type"]
        
        return {
            "active_emotions": active_emotions,
            "dominant_emotion": dominant_emotion,
            "mood_level": round(self._calculate_mood(), 3)
        }
    
    def get_emotion_description(self) -> str:
        emotions = self.get_current_emotions()
        
        if not emotions["active_emotions"]:
            return "心情平静"
        
        dominant = emotions["dominant_emotion"]
        mood_level = emotions["mood_level"]
        
        emotion_translations = {
            "joy": "开心",
            "sadness": "难过",
            "anger": "生气",
            "fear": "害怕",
            "surprise": "惊讶",
            "disgust": "厌恶",
            "trust": "信任",
            "anticipation": "期待",
            "love": "有爱意",
            "pride": "自豪",
            "shame": "羞愧",
            "guilt": "内疚",
            "jealousy": "嫉妒",
            "gratitude": "感激",
            "disappointment": "失望",
            "hope": "充满希望",
            "anxiety": "焦虑",
            "contentment": "满足",
            "loneliness": "孤独",
            "empathy": "共情"
        }
        
        dominant_text = emotion_translations.get(dominant, dominant)
        
        if mood_level > 0.7:
            mood_text = "心情很好"
        elif mood_level > 0.5:
            mood_text = "心情不错"
        elif mood_level > 0.3:
            mood_text = "心情一般"
        else:
            mood_text = "心情不太好"
        
        return f"{mood_text}，感觉{dominant_text}"
    
    def _calculate_mood(self) -> float:
        positive_emotions = [
            EmotionType.JOY, EmotionType.LOVE, EmotionType.TRUST,
            EmotionType.GRATITUDE, EmotionType.PRIDE, EmotionType.CONTENTMENT,
            EmotionType.HOPE, EmotionType.EMPATHY
        ]
        
        negative_emotions = [
            EmotionType.SADNESS, EmotionType.ANGER, EmotionType.FEAR,
            EmotionType.DISGUST, EmotionType.SHAME, EmotionType.GUILT,
            EmotionType.JEALOUSY, EmotionType.DISAPPOINTMENT,
            EmotionType.ANXIETY, EmotionType.LONELINESS
        ]
        
        positive_score = sum(
            self.emotions[e].intensity
            for e in positive_emotions
            if e in self.emotions and self.emotions[e].is_active()
        )
        
        negative_score = sum(
            self.emotions[e].intensity
            for e in negative_emotions
            if e in self.emotions and self.emotions[e].is_active()
        )
        
        mood = self.mood_baseline + (positive_score - negative_score) * 0.3
        return max(0.0, min(1.0, mood))
    
    def _record_emotion_state(self):
        state = {
            "timestamp": datetime.now().isoformat(),
            "emotions": self.get_current_emotions()
        }
        self.emotion_history.append(state)
        
        if len(self.emotion_history) > 100:
            self.emotion_history = self.emotion_history[-100:]

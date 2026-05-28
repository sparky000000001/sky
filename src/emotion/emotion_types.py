from enum import Enum
from typing import Dict, List


class EmotionType(str, Enum):
    JOY = "joy"
    SADNESS = "sadness"
    ANGER = "anger"
    FEAR = "fear"
    SURPRISE = "surprise"
    DISGUST = "disgust"
    TRUST = "trust"
    ANTICIPATION = "anticipation"
    LOVE = "love"
    PRIDE = "pride"
    SHAME = "shame"
    GUILT = "guilt"
    JEALOUSY = "jealousy"
    GRATITUDE = "gratitude"
    DISAPPOINTMENT = "disappointment"
    HOPE = "hope"
    ANXIETY = "anxiety"
    CONTENTMENT = "contentment"
    LONELINESS = "loneliness"
    EMPATHY = "empathy"


class BasicEmotion:
    def __init__(
        self,
        emotion_type: EmotionType,
        intensity: float = 0.0,
        duration: float = 1.0,
        trigger: str = ""
    ):
        self.emotion_type = emotion_type
        self.intensity = max(0.0, min(1.0, intensity))
        self.base_duration = duration
        self.remaining_duration = duration
        self.trigger = trigger
    
    def update(self, delta_time: float):
        self.remaining_duration -= delta_time
        if self.remaining_duration > 0:
            decay_factor = self.remaining_duration / self.base_duration
            self.intensity *= (0.5 + 0.5 * decay_factor)
        else:
            self.intensity = 0.0
    
    def is_active(self) -> bool:
        return self.intensity > 0.05 and self.remaining_duration > 0
    
    def to_dict(self) -> dict:
        return {
            "type": self.emotion_type.value,
            "intensity": round(self.intensity, 3),
            "remaining_duration": round(self.remaining_duration, 2)
        }

"""
岛叶 —— 身体反应 → 主观感受的转换器

岛叶将身体的生理反应转化为主观的情绪感受：
- 心跳加速 → "我紧张了"
- 胸口发闷 → "我难过了"
- 胃部不适 → "我焦虑了"
- 脸颊发热 → "我害羞了"
- 身体发冷 → "我害怕了"

这是情感体验中"感觉"（feeling）的神经基础——
先有身体反应，后有主观感受。
"""
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger


@dataclass
class BodySensation:
    sensation_type: str
    intensity: float = 0.0
    location: str = ""
    timestamp: float = field(default_factory=lambda: datetime.now().timestamp())


@dataclass
class SubjectiveFeeling:
    feeling_label: str
    intensity: float = 0.0
    body_source: str = ""
    description: str = ""
    timestamp: float = field(default_factory=lambda: datetime.now().timestamp())


class Insula:
    """
    岛叶 —— 身体→感受的转换站

    核心映射表：
    身体反应 → 主观感受
    """

    BODY_TO_FEELING_MAP = {
        "heart_racing": ("紧张/激动", 0.7),
        "heart_pounding": ("恐惧/极度兴奋", 0.9),
        "chest_tight": ("难过/压抑", 0.7),
        "chest_warm": ("温暖/感动", 0.6),
        "stomach_churn": ("焦虑/不安", 0.6),
        "stomach_butterfly": ("心动/期待", 0.5),
        "face_flush": ("害羞/尴尬", 0.5),
        "face_warm": ("愉悦/温暖", 0.4),
        "body_cold": ("恐惧/孤独", 0.7),
        "body_warm": ("安心/舒适", 0.5),
        "muscle_tense": ("愤怒/紧张", 0.7),
        "muscle_relax": ("放松/满足", 0.5),
        "tears": ("悲伤/感动", 0.8),
        "smile_natural": ("开心/愉悦", 0.6),
        "breath_shallow": ("焦虑/紧张", 0.6),
        "breath_deep": ("平静/放松", 0.4),
        "throat_tight": ("想哭/克制", 0.7),
        "energy_high": ("兴奋/期待", 0.6),
        "energy_low": ("疲惫/低落", 0.5),
    }

    EMOTION_TO_BODY = {
        "joy": ["heart_racing", "face_warm", "smile_natural", "energy_high"],
        "sadness": ["chest_tight", "tears", "throat_tight", "energy_low"],
        "anger": ["heart_racing", "muscle_tense", "face_flush", "energy_high"],
        "fear": ["heart_pounding", "body_cold", "breath_shallow", "muscle_tense"],
        "surprise": ["heart_racing", "breath_shallow", "energy_high"],
        "disgust": ["stomach_churn", "throat_tight"],
        "love": ["chest_warm", "heart_racing", "stomach_butterfly", "body_warm"],
        "anxiety": ["stomach_churn", "breath_shallow", "muscle_tense", "heart_racing"],
        "contentment": ["muscle_relax", "breath_deep", "body_warm", "energy_low"],
        "gratitude": ["chest_warm", "tears", "body_warm"],
        "jealousy": ["stomach_churn", "heart_racing", "muscle_tense"],
        "shame": ["face_flush", "stomach_churn", "body_cold"],
        "pride": ["chest_warm", "energy_high", "smile_natural"],
        "loneliness": ["chest_tight", "body_cold", "energy_low"],
        "guilt": ["stomach_churn", "chest_tight", "throat_tight"],
        "hope": ["stomach_butterfly", "energy_high", "breath_deep"],
        "disappointment": ["chest_tight", "energy_low", "muscle_relax"],
        "empathy": ["chest_tight", "tears", "body_warm"],
        "trust": ["muscle_relax", "breath_deep", "body_warm"],
    }

    def __init__(self):
        self.current_sensations: List[BodySensation] = []
        self.current_feelings: List[SubjectiveFeeling] = []
        self.sensation_history: List[Dict] = []
        self.feeling_history: List[Dict] = []

    def generate_body_sensations(self, emotion: str, intensity: float) -> List[BodySensation]:
        body_patterns = self.EMOTION_TO_BODY.get(emotion, ["energy_low"])
        sensations = []
        for pattern in body_patterns:
            if pattern in self.BODY_TO_FEELING_MAP:
                _, base_intensity = self.BODY_TO_FEELING_MAP[pattern]
                sensation = BodySensation(
                    sensation_type=pattern,
                    intensity=min(1.0, base_intensity * intensity * 1.5),
                    location=self._get_body_location(pattern),
                )
                sensations.append(sensation)
        self.current_sensations = sensations
        self.sensation_history.append({
            "timestamp": datetime.now().timestamp(),
            "emotion": emotion,
            "sensations": [(s.sensation_type, s.intensity) for s in sensations],
        })
        return sensations

    def convert_to_feelings(self, sensations: Optional[List[BodySensation]] = None) -> List[SubjectiveFeeling]:
        source = sensations or self.current_sensations
        feelings = []
        for sensation in source:
            if sensation.sensation_type in self.BODY_TO_FEELING_MAP:
                label, base_intensity = self.BODY_TO_FEELING_MAP[sensation.sensation_type]
                feeling = SubjectiveFeeling(
                    feeling_label=label,
                    intensity=sensation.intensity * base_intensity,
                    body_source=sensation.sensation_type,
                    description=f"因为{sensation.location}的{sensation.sensation_type}，感觉{label}",
                )
                feelings.append(feeling)
        self.current_feelings = feelings
        self.feeling_history.append({
            "timestamp": datetime.now().timestamp(),
            "feelings": [(f.feeling_label, f.intensity) for f in feelings],
        })
        return feelings

    def _get_body_location(self, sensation_type: str) -> str:
        locations = {
            "heart_racing": "心跳",
            "heart_pounding": "心脏",
            "chest_tight": "胸口",
            "chest_warm": "胸口",
            "stomach_churn": "胃部",
            "stomach_butterfly": "腹部",
            "face_flush": "脸颊",
            "face_warm": "面部",
            "body_cold": "全身",
            "body_warm": "全身",
            "muscle_tense": "肌肉",
            "muscle_relax": "肌肉",
            "tears": "眼眶",
            "smile_natural": "嘴角",
            "breath_shallow": "呼吸",
            "breath_deep": "呼吸",
            "throat_tight": "喉咙",
            "energy_high": "全身",
            "energy_low": "全身",
        }
        return locations.get(sensation_type, "身体")

    def get_dominant_feeling(self) -> Optional[str]:
        if not self.current_feelings:
            return None
        dominant = max(self.current_feelings, key=lambda f: f.intensity)
        return dominant.feeling_label

    def get_feeling_description(self) -> str:
        if not self.current_feelings:
            return "身体感觉平静"
        parts = []
        for feeling in self.current_feelings[:3]:
            if feeling.intensity > 0.3:
                parts.append(feeling.description)
        return "；".join(parts) if parts else "身体感觉平稳"

    def get_stats(self) -> Dict:
        return {
            "current_sensations": [(s.sensation_type, round(s.intensity, 2))
                                    for s in self.current_sensations],
            "current_feelings": [(f.feeling_label, round(f.intensity, 2))
                                  for f in self.current_feelings],
            "dominant_feeling": self.get_dominant_feeling(),
            "description": self.get_feeling_description(),
        }
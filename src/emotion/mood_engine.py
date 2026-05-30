"""
心情系统 —— 受对话、记忆、天气综合影响的持久心境

与情绪系统(EmotionEngine)的关系：
- 情绪(Emotion)是短暂的、有具体触发事件的反应（"因为你说了一句暖心话，我感到开心"）
- 心情(Mood)是持续的、弥散的背景状态（"今天一整天都心情不错"）
- 情绪叠加累积会改变心情，心情反过来影响新情绪的产生门槛
"""
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
from dataclasses import dataclass, field
from loguru import logger
import random
import math


@dataclass
class MoodSnapshot:
    timestamp: float = field(default_factory=lambda: datetime.now().timestamp())
    valence: float = 0.5
    arousal: float = 0.5
    source: str = ""
    description: str = ""


class MoodEngine:
    """
    心情引擎 —— 持续性的心境调控器

    心情 = 底层背景色调，影响一切行为的上色滤镜

    三个主要维度：
    - valence（愉悦度）：0=痛苦 0.5=中性 1=愉悦
    - arousal（唤醒度）：0=昏沉 0.5=平静 1=兴奋/焦躁
    - willingness_to_speak（说话意愿）：基于前两者+个性计算

    影响因素（按权重排序）：
    1. 对话内容情感倾向 —— 最大权重
    2. 天气 —— 温和影响
    3. 近期记忆中提取的情绪 —— 累积效应
    4. 时间 —— 轻微影响
    """

    def __init__(self, personality_extraversion: float = 0.5):
        self.base_valence = 0.55
        self.base_arousal = 0.5
        self.valence = 0.55
        self.arousal = 0.5
        self.personality_extraversion = personality_extraversion

        self.snapshots: List[MoodSnapshot] = []
        self.mood_memory_window: List[Tuple[float, float, float]] = []

        self.weather_valence_mod = 0.0
        self.weather_arousal_mod = 0.0
        self.weather_description = "未知"

        self.time_of_day_mod = 0.0
        self.location = "未知"

    @property
    def willingness_to_speak(self) -> float:
        base = 0.3 + self.personality_extraversion * 0.4
        valence_boost = (self.valence - 0.5) * 0.3
        arousal_boost = (self.arousal - 0.5) * 0.2
        weather_boost = self.weather_valence_mod * 0.15
        raw = base + valence_boost + arousal_boost + weather_boost
        return max(0.05, min(1.0, raw))

    @property
    def mood_label(self) -> str:
        if self.valence >= 0.7 and self.arousal >= 0.7:
            return "兴奋愉悦"
        elif self.valence >= 0.7 and self.arousal < 0.4:
            return "平静满足"
        elif self.valence >= 0.7:
            return "心情愉快"
        elif self.valence <= 0.3 and self.arousal >= 0.7:
            return "焦躁不安"
        elif self.valence <= 0.3 and self.arousal < 0.4:
            return "低落消沉"
        elif self.valence <= 0.3:
            return "心情沉闷"
        elif self.arousal >= 0.7:
            return "精神亢奋"
        elif self.arousal <= 0.3:
            return "慵懒困倦"
        elif self.valence > 0.55:
            return "心情不错"
        elif self.valence < 0.45:
            return "有点低落"
        else:
            return "心情平静"

    @property
    def conversation_style_modifier(self) -> str:
        parts = []

        if self.weather_description and self.weather_description != "未知":
            parts.append(f"外面{self.weather_description}")

        if self.valence <= 0.3:
            parts.append("心情不太好，回复可能更简短、更内敛")
        elif self.valence >= 0.7:
            parts.append("心情很好，回复可能更热情、更主动")
        elif self.valence < 0.45:
            parts.append("略有低落，可能话少一些")

        if self.arousal <= 0.3:
            parts.append("现在有点困倦/慵懒，思维不太活跃")
        elif self.arousal >= 0.75:
            parts.append("现在精力充沛，思维活跃")

        if self.willingness_to_speak < 0.2:
            parts.append("现在不太想说话——可能需要对方主动引导")
        elif self.willingness_to_speak > 0.8:
            parts.append("现在很想聊天，可能会主动发起话题")

        return "；".join(parts) if parts else ""

    def set_weather(self, description: str, condition: str, temperature: float):
        self.weather_description = description
        self.location = ""

        weather_mood_map = {
            "晴": (0.15, 0.1),
            "sunny": (0.15, 0.1),
            "clear": (0.12, 0.05),
            "多云": (0.05, 0.0),
            "cloudy": (0.05, 0.0),
            "阴": (-0.08, -0.05),
            "overcast": (-0.08, -0.05),
            "雨": (-0.1, 0.0),
            "rain": (-0.1, 0.0),
            "小雨": (-0.03, 0.02),
            "light rain": (-0.03, 0.02),
            "中雨": (-0.08, 0.0),
            "大雨": (-0.15, -0.05),
            "heavy rain": (-0.15, -0.05),
            "暴雨": (-0.2, -0.1),
            "雷": (-0.12, 0.15),
            "thunder": (-0.12, 0.15),
            "雪": (0.05, -0.1),
            "snow": (0.05, -0.1),
            "雾": (-0.05, -0.1),
            "fog": (-0.05, -0.1),
            "mist": (-0.03, -0.05),
            "霾": (-0.1, -0.05),
            "haze": (-0.1, -0.05),
            "风": (0.0, 0.1),
            "wind": (0.0, 0.1),
        }

        matched = False
        cond_lower = condition.lower()
        for key, (v_mod, a_mod) in weather_mood_map.items():
            if key in cond_lower:
                self.weather_valence_mod = v_mod
                self.weather_arousal_mod = a_mod
                matched = True
                break

        if not matched:
            self.weather_valence_mod = 0.0
            self.weather_arousal_mod = 0.0

        if temperature is not None:
            if temperature > 35:
                self.weather_valence_mod -= 0.05
                self.weather_arousal_mod -= 0.08
            elif temperature > 30:
                self.weather_valence_mod -= 0.02
                self.weather_arousal_mod -= 0.03
            elif temperature < 5:
                self.weather_valence_mod -= 0.05
                self.weather_arousal_mod += 0.05
            elif temperature < 15:
                self.weather_valence_mod -= 0.02
                self.weather_arousal_mod += 0.02

        self.weather_valence_mod = max(-0.3, min(0.3, self.weather_valence_mod))
        self.weather_arousal_mod = max(-0.2, min(0.25, self.weather_arousal_mod))

    def set_location(self, city: str, region: str = ""):
        self.location = f"{city}{'，' + region if region else ''}"

    def update_from_interaction(self, user_message: str, emotion_state: Dict[str, Any]):
        valence_shift = 0.0
        arousal_shift = 0.0

        dominant = emotion_state.get('dominant_emotion')
        active = emotion_state.get('active_emotions', {})

        positive_emos = {'joy', 'love', 'trust', 'gratitude', 'pride', 'contentment', 'hope', 'empathy'}
        negative_emos = {'sadness', 'anger', 'fear', 'disgust', 'shame', 'guilt', 'jealousy',
                         'disappointment', 'anxiety', 'loneliness'}
        high_arousal_emos = {'joy', 'anger', 'fear', 'surprise', 'anxiety', 'jealousy', 'excitement'}
        low_arousal_emos = {'sadness', 'contentment', 'loneliness', 'disappointment', 'shame'}

        if dominant and dominant in active:
            intensity = active[dominant].get('intensity', 0.3)
            if dominant in positive_emos:
                valence_shift += intensity * 0.15
            elif dominant in negative_emos:
                valence_shift -= intensity * 0.15
            if dominant in high_arousal_emos:
                arousal_shift += intensity * 0.12
            elif dominant in low_arousal_emos:
                arousal_shift -= intensity * 0.12

        self.valence += valence_shift
        self.arousal += arousal_shift

        self.mood_memory_window.append((self.valence, self.arousal, datetime.now().timestamp()))

    def update_from_memory(self, memory_emotion_tags: List[str], memory_age_days: float = 0):
        if not memory_emotion_tags:
            return

        positive_count = sum(1 for t in memory_emotion_tags
                             if t in {'joy', 'love', 'trust', 'gratitude', 'pride', 'contentment', 'hope'})
        negative_count = sum(1 for t in memory_emotion_tags
                             if t in {'sadness', 'anger', 'fear', 'disgust', 'shame', 'guilt',
                                      'jealousy', 'disappointment', 'anxiety', 'loneliness'})

        decay = max(0.1, 1.0 - memory_age_days * 0.1)
        net = (positive_count - negative_count) * 0.05 * decay
        self.valence += net

    def tick(self):
        self.valence = self.valence * 0.998 + self.base_valence * 0.002
        self.arousal = self.arousal * 0.998 + self.base_arousal * 0.002

        self.valence += self.weather_valence_mod * 0.005
        self.arousal += self.weather_arousal_mod * 0.005

        now = datetime.now()
        hour = now.hour
        if 5 <= hour < 8:
            self.time_of_day_mod = 0.03
        elif 8 <= hour < 12:
            self.time_of_day_mod = 0.05
        elif 12 <= hour < 14:
            self.time_of_day_mod = -0.02
        elif 14 <= hour < 18:
            self.time_of_day_mod = 0.02
        elif 18 <= hour < 22:
            self.time_of_day_mod = 0.0
        elif 22 <= hour < 24:
            self.time_of_day_mod = -0.03
        else:
            self.time_of_day_mod = -0.05

        self.arousal += self.time_of_day_mod * 0.003

        self.valence = max(0.05, min(0.95, self.valence))
        self.arousal = max(0.05, min(0.95, self.arousal))

        self.snapshots.append(MoodSnapshot(
            timestamp=datetime.now().timestamp(),
            valence=self.valence,
            arousal=self.arousal,
            source="tick",
            description=self.mood_label
        ))
        if len(self.snapshots) > 200:
            self.snapshots = self.snapshots[-100:]

        if len(self.mood_memory_window) > 500:
            self.mood_memory_window = self.mood_memory_window[-300:]

    def get_stats(self) -> Dict[str, Any]:
        return {
            'mood_label': self.mood_label,
            'valence': round(self.valence, 3),
            'arousal': round(self.arousal, 3),
            'willingness_to_speak': round(self.willingness_to_speak, 3),
            'weather_description': self.weather_description,
            'weather_valence_mod': round(self.weather_valence_mod, 3),
            'weather_arousal_mod': round(self.weather_arousal_mod, 3),
            'location': self.location,
            'time_of_day_mod': round(self.time_of_day_mod, 3),
            'conversation_style': self.conversation_style_modifier,
        }

    def mood_chart(self) -> str:
        if len(self.snapshots) < 2:
            return "暂无足够数据生成心情曲线"
        recent = self.snapshots[-20:]
        lines = ["心情曲线（最近20个采样点）："]
        chart = ""
        for s in recent:
            v = int(s.valence * 10)
            bar = "█" * max(0, v - 5) if v >= 5 else "░" * (5 - v)
            marker = "●" if v >= 5 else "○"
            chart += f"  {marker} {bar}\n"
        return lines[0] + "\n" + chart
"""
情感引擎 —— 类脑情感系统的顶层协调器

整合多个神经科学模块，模拟大脑情感形成的完整流程：

处理管道：
1. 丘脑 (Thalamus): 双通道分流 —— 快通路(生存优先) + 慢通路(理性分析)
2. 神经递质系统 (NeurotransmitterSystem): 化学基础 —— 7种神经递质的动态平衡
3. 岛叶 (Insula): 身体→感受转换 —— 生理反应转化为主观情感体验
4. 依恋系统 (AttachmentSystem): 情感底色 —— 依恋模式过滤和解读
5. 杏仁核 (Amygdala): 价值评估 —— 四亚核协同的情绪加工（通过记忆系统集成）

情感 = 生理反应 + 认知评估 + 化学放大 + 依恋过滤 + 身体感受
"""
from typing import Dict, List, Optional
from datetime import datetime
from loguru import logger
import re

from src.emotion.emotion_types import (
    EmotionType, BasicEmotion, NeurotransmitterType,
    EmotionalPhase, AttachmentStyle, COMBINATION_LABELS,
)
from src.emotion.thalamus import Thalamus, ThalamusOutput
from src.emotion.neurotransmitter import NeurotransmitterSystem
from src.emotion.insula import Insula
from src.emotion.attachment import AttachmentSystem


class EmotionEngine:
    """
    情感引擎 —— 整合丘脑、神经递质、岛叶、依恋系统的顶层协调器

    每个情感的形成经历 6 个阶段：
    1. 信息输入 (Thalamus.process)
    2. 化学释放 (NeurotransmitterSystem.trigger_emotion)
    3. 身体反应 (Insula.generate_body_sensations)
    4. 主观感受 (Insula.convert_to_feelings)
    5. 依恋过滤 (AttachmentSystem.get_emotional_filter)
    6. 情绪维持 (EmotionEngine 内部状态管理)
    """

    def __init__(self,
                 intensity: float = 0.7,
                 decay_rate: float = 0.1,
                 personality_neuroticism: float = 0.3,
                 personality_extraversion: float = 0.5,
                 attachment_style: AttachmentStyle = AttachmentStyle.SECURE):
        self.base_intensity = intensity
        self.decay_rate = decay_rate
        self.emotions: Dict[EmotionType, BasicEmotion] = {}
        self.emotion_history: List[Dict] = []
        self.mood_baseline = 0.5

        self.thalamus = Thalamus()
        self.neurotransmitters = NeurotransmitterSystem()
        self.insula = Insula()
        self.attachment = AttachmentSystem(style=attachment_style)

        self.personality_neuroticism = personality_neuroticism
        self.personality_extraversion = personality_extraversion

        self.last_thalamus_output: Optional[ThalamusOutput] = None
        self.current_body_feelings: List[Dict] = []
        self.interaction_count: int = 0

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
            EmotionType.EMPATHY: 6.0,
        }

    def process_stimulus(self,
                          stimulus: str,
                          context: str = "conversation",
                          recent_memories: Optional[List[str]] = None,
                          assistant_response: str = "") -> Dict:
        """
        完整的刺激处理管道 —— 6 阶段情感形成

        1. 丘脑双通道处理
        2. 神经递质释放
        3. 身体反应生成
        4. 主观感受转换
        5. 依恋模式过滤
        6. 情绪状态更新

        返回包含所有中间结果的综合字典
        """
        thalamus_output = self.thalamus.process(
            stimulus=stimulus,
            context=context,
            recent_memories=recent_memories,
            personality_extraversion=self.personality_extraversion,
            personality_neuroticism=self.personality_neuroticism,
        )
        self.last_thalamus_output = thalamus_output

        if thalamus_output.dominant_emotion:
            self.neurotransmitters.trigger_emotion(
                emotion=thalamus_output.dominant_emotion,
                intensity=abs(thalamus_output.final_valence),
            )

            try:
                emo_type = EmotionType(thalamus_output.dominant_emotion)
            except ValueError:
                emo_type = None

            if emo_type:
                self.insula.generate_body_sensations(
                    emotion=thalamus_output.dominant_emotion,
                    intensity=abs(thalamus_output.final_valence),
                )
                feelings = self.insula.convert_to_feelings()
                self.current_body_feelings = [
                    {"label": f.feeling_label, "intensity": f.intensity,
                     "description": f.description}
                    for f in feelings
                ]
            else:
                self.current_body_feelings = []

            self.add_emotion(
                emotion_type=emo_type or EmotionType.SURPRISE,
                intensity=abs(thalamus_output.final_valence),
                trigger=stimulus[:50],
            )

        attachment_filter = self.attachment.get_emotional_filter(
            raw_valence=thalamus_output.final_valence,
            raw_arousal=thalamus_output.final_arousal,
        )

        if self.personality_extraversion > 0.6:
            response_amplification = 1.15
        elif self.personality_extraversion < 0.3:
            response_amplification = 0.85
        else:
            response_amplification = 1.0

        if self.personality_neuroticism > 0.6:
            sensitivity_boost = 1.3
        else:
            sensitivity_boost = 1.0

        attachment_interpretation = self.attachment.interpret_interaction(
            valence=thalamus_output.final_valence * sensitivity_boost,
            intimacy_level=0.5,
            is_positive=thalamus_output.final_valence > -0.1,
        )

        self.interaction_count += 1

        return {
            "thalamus": {
                "fast_pathway": {
                    "valence": thalamus_output.fast.raw_valence,
                    "arousal": thalamus_output.fast.raw_arousal,
                    "emotion": thalamus_output.fast.triggered_basic_emotion,
                    "survival_relevant": thalamus_output.fast.is_survival_relevant,
                },
                "slow_pathway": {
                    "valence": thalamus_output.slow.refined_valence,
                    "arousal": thalamus_output.slow.refined_arousal,
                    "emotion": thalamus_output.slow.complex_emotion,
                    "overrides": thalamus_output.slow.overrides_fast_path,
                },
                "final_valence": thalamus_output.final_valence,
                "final_arousal": thalamus_output.final_arousal,
                "dominant": thalamus_output.dominant_emotion,
            },
            "neurotransmitters": self.neurotransmitters.get_levels(),
            "neuro_phase": self.neurotransmitters.get_emotional_phase(),
            "body_feelings": self.current_body_feelings,
            "attachment_filter": attachment_filter,
            "attachment_interpretation": attachment_interpretation,
            "response_amplification": response_amplification,
        }

    def add_emotion(self, emotion_type: EmotionType, intensity: float, trigger: str = ""):
        intensity *= self.base_intensity

        if emotion_type in self.emotions and self.emotions[emotion_type].is_active():
            existing = self.emotions[emotion_type]
            intensity = max(existing.intensity, intensity)
            duration = max(existing.remaining_duration,
                          self.emotion_durations.get(emotion_type, 5.0))
        else:
            duration = self.emotion_durations.get(emotion_type, 5.0)

        self.emotions[emotion_type] = BasicEmotion(
            emotion_type=emotion_type,
            intensity=intensity,
            duration=duration,
            trigger=trigger,
        )

        logger.debug(f"Emotion added: {emotion_type.value} (intensity: {intensity:.2f})")

    def update_emotions(self, delta_time: float = 1.0):
        for emotion in list(self.emotions.values()):
            emotion.update(delta_time)

        self.emotions = {
            k: v for k, v in self.emotions.items() if v.is_active()
        }

        self.neurotransmitters.decay(delta_time)

    def update_from_interaction(self, user_message: str, assistant_response: str):
        """
        从对话中更新情感 —— 完整的神经处理管道

        替代原来简单的正则匹配，改为经过丘脑双通道处理、
        神经递质释放、岛叶身体转换的完整流程
        """
        self._analyze_user_message(user_message)

        self.update_emotions()

        self._record_emotion_state()

    def _analyze_user_message(self, message: str):
        """
        分析用户消息 —— 经过丘脑双通道处理

        保留原有正则匹配作为补充检测，
        优先使用丘脑的慢通路（理性分析）结果。
        """
        process_result = self.process_stimulus(
            stimulus=message,
            context="conversation",
        )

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

        thalamus_emotion = process_result["thalamus"].get("dominant", "")
        if thalamus_emotion:
            try:
                emo_type = EmotionType(thalamus_emotion)
                existing = self.emotions.get(emo_type)
                if existing and existing.is_active():
                    self.add_emotion(
                        emo_type,
                        max(existing.intensity, abs(process_result["thalamus"]["final_valence"])),
                        trigger=message[:50],
                    )
            except ValueError:
                pass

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
            "mood_level": round(self._calculate_mood(), 3),
            "neurotransmitters": self.neurotransmitters.get_levels(),
            "neuro_phase": self.neurotransmitters.get_emotional_phase(),
            "body_feelings": self.current_body_feelings,
            "attachment_style": self.attachment.profile.style.value,
            "attachment_trust": round(self.attachment.profile.trust_baseline, 3),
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
            "empathy": "共情",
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

        body_text = ""
        if self.current_body_feelings:
            top_body = [f["label"] for f in self.current_body_feelings[:2]
                       if f["intensity"] > 0.2]
            if top_body:
                body_text = f"，身体感觉{'/'.join(top_body)}"

        neuro_phase = emotions.get("neuro_phase", {})
        phase_text = ""
        if neuro_phase.get("phase"):
            phase_text = f"，处于{neuro_phase['phase']}"

        return f"{mood_text}，感觉{dominant_text}{body_text}{phase_text}"

    def _calculate_mood(self) -> float:
        positive_emotions = [
            EmotionType.JOY, EmotionType.LOVE, EmotionType.TRUST,
            EmotionType.GRATITUDE, EmotionType.PRIDE, EmotionType.CONTENTMENT,
            EmotionType.HOPE, EmotionType.EMPATHY,
        ]

        negative_emotions = [
            EmotionType.SADNESS, EmotionType.ANGER, EmotionType.FEAR,
            EmotionType.DISGUST, EmotionType.SHAME, EmotionType.GUILT,
            EmotionType.JEALOUSY, EmotionType.DISAPPOINTMENT,
            EmotionType.ANXIETY, EmotionType.LONELINESS,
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

        serotonin = self.neurotransmitters.levels["serotonin"].level
        cortisol = self.neurotransmitters.levels["cortisol"].level
        nt_mood_modifier = (serotonin - serotonin * 0.3) - (cortisol - cortisol * 0.2) * 0.3

        mood = self.mood_baseline + (positive_score - negative_score) * 0.3 + nt_mood_modifier * 0.15
        return max(0.0, min(1.0, mood))

    def _record_emotion_state(self):
        state = {
            "timestamp": datetime.now().isoformat(),
            "emotions": {
                "active_emotions": {
                    k.value: v.to_dict()
                    for k, v in self.emotions.items() if v.is_active()
                },
                "dominant": self.get_current_emotions().get("dominant_emotion"),
                "mood": round(self._calculate_mood(), 3),
            },
            "neurotransmitters": self.neurotransmitters.get_levels(),
            "body_feelings": self.current_body_feelings,
        }
        self.emotion_history.append(state)

        if len(self.emotion_history) > 100:
            self.emotion_history = self.emotion_history[-100:]

    def get_full_neuro_state(self) -> Dict:
        """
        获取完整的神经状态快照 —— 用于调试和可视化
        """
        return {
            "emotions": self.get_current_emotions(),
            "thalamus": (
                {
                    "final_valence": self.last_thalamus_output.final_valence,
                    "final_arousal": self.last_thalamus_output.final_arousal,
                    "dominant": self.last_thalamus_output.dominant_emotion,
                }
                if self.last_thalamus_output else None
            ),
            "neurotransmitters": self.neurotransmitters.get_stats(),
            "insula": self.insula.get_stats(),
            "attachment": self.attachment.get_stats(),
            "mood": round(self._calculate_mood(), 3),
        }

    def get_stats(self) -> Dict:
        return self.get_full_neuro_state()
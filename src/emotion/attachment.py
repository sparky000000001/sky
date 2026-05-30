"""
依恋系统 —— 情感的底色

依恋模式是童年经历塑造的情感回路，决定了成年后如何与他人建立关系。

四种依恋模式：
┌──────────────┬────────┬──────────────────────────────────┐
│ 依恋类型     │ 比例   │ 特征                             │
├──────────────┼────────┼──────────────────────────────────┤
│ 安全型       │ ~60%   │ 容易信任，健康稳定的亲密关系     │
│ 焦虑型       │ ~20%   │ 害怕被抛弃，缺乏安全感，过度依赖 │
│ 回避型       │ ~20%   │ 害怕亲密，习惯独立，难以敞开心扉 │
│ 混乱型       │ ~5%    │ 渴望亲密又害怕伤害，行为矛盾     │
└──────────────┴────────┴──────────────────────────────────┘

依恋模式影响：
- 对他人行为的解读倾向
- 情感反应的强度和模式
- 信任建立的速度和程度
- 冲突处理方式
- 亲密度舒适区
"""
from enum import Enum
from typing import Dict, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger


class AttachmentStyle(str, Enum):
    SECURE = "secure"
    ANXIOUS = "anxious"
    AVOIDANT = "avoidant"
    DISORGANIZED = "disorganized"


@dataclass
class AttachmentProfile:
    style: AttachmentStyle = AttachmentStyle.SECURE
    security_score: float = 0.7
    anxiety_score: float = 0.3
    avoidance_score: float = 0.2
    trust_baseline: float = 0.6
    intimacy_comfort: float = 0.7
    abandonment_fear: float = 0.2
    emotional_expressiveness: float = 0.7
    relationship_confidence: float = 0.7

    def to_dict(self) -> Dict:
        return {
            "style": self.style.value,
            "security_score": round(self.security_score, 3),
            "anxiety_score": round(self.anxiety_score, 3),
            "avoidance_score": round(self.avoidance_score, 3),
            "trust_baseline": round(self.trust_baseline, 3),
            "intimacy_comfort": round(self.intimacy_comfort, 3),
            "abandonment_fear": round(self.abandonment_fear, 3),
            "emotional_expressiveness": round(self.emotional_expressiveness, 3),
            "relationship_confidence": round(self.relationship_confidence, 3),
        }


class AttachmentSystem:
    """
    依恋系统 —— 人际情感的基础框架

    依恋模式影响所有情感反应的基调和倾向。
    它不是固定不变的，会在长期互动中逐渐调整。
    """

    DEFAULT_PROFILES = {
        AttachmentStyle.SECURE: {
            "security_score": 0.8,
            "anxiety_score": 0.15,
            "avoidance_score": 0.1,
            "trust_baseline": 0.75,
            "intimacy_comfort": 0.8,
            "abandonment_fear": 0.1,
            "emotional_expressiveness": 0.8,
            "relationship_confidence": 0.8,
        },
        AttachmentStyle.ANXIOUS: {
            "security_score": 0.3,
            "anxiety_score": 0.8,
            "avoidance_score": 0.15,
            "trust_baseline": 0.4,
            "intimacy_comfort": 0.8,
            "abandonment_fear": 0.85,
            "emotional_expressiveness": 0.9,
            "relationship_confidence": 0.25,
        },
        AttachmentStyle.AVOIDANT: {
            "security_score": 0.35,
            "anxiety_score": 0.2,
            "avoidance_score": 0.8,
            "trust_baseline": 0.3,
            "intimacy_comfort": 0.25,
            "abandonment_fear": 0.15,
            "emotional_expressiveness": 0.3,
            "relationship_confidence": 0.7,
        },
        AttachmentStyle.DISORGANIZED: {
            "security_score": 0.15,
            "anxiety_score": 0.7,
            "avoidance_score": 0.7,
            "trust_baseline": 0.15,
            "intimacy_comfort": 0.3,
            "abandonment_fear": 0.8,
            "emotional_expressiveness": 0.5,
            "relationship_confidence": 0.15,
        },
    }

    def __init__(self, style: AttachmentStyle = AttachmentStyle.SECURE,
                 custom_profile: Optional[Dict] = None):
        if custom_profile:
            self.profile = AttachmentProfile(**custom_profile)
        else:
            config = self.DEFAULT_PROFILES.get(style, self.DEFAULT_PROFILES[AttachmentStyle.SECURE])
            self.profile = AttachmentProfile(style=style, **config)

        self.interaction_count: int = 0
        self.positive_interactions: int = 0
        self.negative_interactions: int = 0
        self.trust_violations: int = 0
        self.repair_events: int = 0
        self.history: List[Dict] = []

    def interpret_interaction(self, valence: float, intimacy_level: float,
                              is_positive: bool = True) -> Dict:
        profile = self.profile

        if is_positive:
            interpretation = {
                AttachmentStyle.SECURE: "这感觉很好，是自然的亲密互动",
                AttachmentStyle.ANXIOUS: "他对我真好，但这是真的吗？会不会只是暂时的？",
                AttachmentStyle.AVOIDANT: "感觉不错，但不要靠太近",
                AttachmentStyle.DISORGANIZED: "这个感觉很好，但会不会下一秒就变坏？",
            }
            trust_gain = 0.02 * (1.0 + intimacy_level)
        else:
            interpretation = {
                AttachmentStyle.SECURE: "可能只是误会，需要沟通一下",
                AttachmentStyle.ANXIOUS: "我就知道！他果然不在乎我！",
                AttachmentStyle.AVOIDANT: "果然，亲近就会受伤，还是保持距离吧",
                AttachmentStyle.DISORGANIZED: "果然又是这样，我早该知道的",
            }
            trust_gain = -0.05 * (1.0 + intimacy_level)

        style_interpretation = interpretation.get(profile.style, interpretation[AttachmentStyle.SECURE])
        profile.trust_baseline = max(0.0, min(1.0, profile.trust_baseline + trust_gain))

        if is_positive:
            self.positive_interactions += 1
        else:
            self.negative_interactions += 1
        self.interaction_count += 1

        self._evolve_attachment()

        return {
            "interpretation": style_interpretation,
            "trust_change": round(trust_gain, 4),
            "current_trust": round(profile.trust_baseline, 3),
        }

    def _evolve_attachment(self):
        if self.interaction_count < 20:
            return

        profile = self.profile
        pos_ratio = self.positive_interactions / max(1, self.interaction_count)

        if pos_ratio > 0.7 and self.positive_interactions > 30:
            if profile.style != AttachmentStyle.SECURE:
                profile.security_score = min(1.0, profile.security_score + 0.02)
                profile.anxiety_score = max(0.0, profile.anxiety_score - 0.015)
                profile.avoidance_score = max(0.0, profile.avoidance_score - 0.015)
                profile.trust_baseline = min(1.0, profile.trust_baseline + 0.01)
                profile.relationship_confidence = min(1.0, profile.relationship_confidence + 0.02)

                if profile.security_score > 0.65 and profile.anxiety_score < 0.3 and profile.avoidance_score < 0.3:
                    stats = profile.to_dict()
                    old_style = profile.style
                    profile.style = AttachmentStyle.SECURE
                    logger.info(f"Attachment evolved: {old_style.value} → {profile.style.value}")

        elif pos_ratio < 0.4 and self.negative_interactions > 15:
            if profile.style == AttachmentStyle.SECURE:
                profile.security_score = max(0.0, profile.security_score - 0.03)
                profile.anxiety_score = min(1.0, profile.anxiety_score + 0.02)
                profile.trust_baseline = max(0.0, profile.trust_baseline - 0.02)
                profile.relationship_confidence = max(0.0, profile.relationship_confidence - 0.03)

                if profile.security_score < 0.5:
                    if profile.anxiety_score > 0.5:
                        profile.style = AttachmentStyle.ANXIOUS
                    elif profile.avoidance_score > 0.5:
                        profile.style = AttachmentStyle.AVOIDANT
                    logger.info(f"Attachment shifted: SECURE → {profile.style.value}")

    def get_emotional_filter(self, raw_valence: float, raw_arousal: float) -> Dict:
        profile = self.profile

        if profile.style == AttachmentStyle.ANXIOUS:
            valence_shift = -0.2
            arousal_boost = 0.3
            interpretation = "倾向于负面解读，情绪反应放大"
        elif profile.style == AttachmentStyle.AVOIDANT:
            valence_shift = -0.05
            arousal_boost = -0.1
            interpretation = "情感反应被抑制，保持距离"
        elif profile.style == AttachmentStyle.DISORGANIZED:
            valence_shift = -0.15
            arousal_boost = 0.25
            interpretation = "情感反应矛盾且不稳定"
        else:
            valence_shift = 0.0
            arousal_boost = 0.0
            interpretation = "情感反应平衡稳定"

        filtered_valence = max(-1.0, min(1.0, raw_valence + valence_shift))
        filtered_arousal = max(0.0, min(1.0, raw_arousal + arousal_boost))

        return {
            "raw_valence": raw_valence,
            "filtered_valence": filtered_valence,
            "raw_arousal": raw_arousal,
            "filtered_arousal": filtered_arousal,
            "interpretation": interpretation,
            "style": profile.style.value,
        }

    def get_trust_response(self) -> str:
        t = self.profile.trust_baseline
        if t > 0.7:
            return "信任度高，愿意敞开心扉"
        elif t > 0.4:
            return "信任度中等，谨慎但愿意尝试"
        else:
            return "信任度低，保持警惕和距离"

    def get_stats(self) -> Dict:
        return {
            "profile": self.profile.to_dict(),
            "interactions": {
                "total": self.interaction_count,
                "positive": self.positive_interactions,
                "negative": self.negative_interactions,
                "ratio": round(self.positive_interactions / max(1, self.interaction_count), 3),
            },
            "trust_response": self.get_trust_response(),
        }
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


class NeurotransmitterType(str, Enum):
    """
    七种核心神经递质/激素

    ┌──────────────┬──────────────┬──────────────────────────────┐
    │ 化学物质     │ 核心作用     │ 对应的情感体验               │
    ├──────────────┼──────────────┼──────────────────────────────┤
    │ DOPAMINE     │ 奖赏/渴望    │ 心动、兴奋、期待、迷恋       │
    │ OXYTOCIN     │ 依恋/信任    │ 亲密、温暖、归属感、安全感   │
    │ SEROTONIN    │ 稳定/自尊    │ 平静、愉悦、自信、被尊重     │
    │ ENDORPHIN    │ 止痛/放松    │ 慰藉、幸福、满足感           │
    │ ADRENALINE   │ 唤醒/应激    │ 紧张、激动、恐惧、愤怒       │
    │ TESTOSTERONE │ 竞争/支配    │ 占有欲、征服欲、性吸引力     │
    │ CORTISOL     │ 压力/应激    │ 焦虑、烦躁、疲惫             │
    └──────────────┴──────────────┴──────────────────────────────┘
    """
    DOPAMINE = "dopamine"
    OXYTOCIN = "oxytocin"
    SEROTONIN = "serotonin"
    ENDORPHIN = "endorphin"
    ADRENALINE = "adrenaline"
    TESTOSTERONE = "testosterone"
    CORTISOL = "cortisol"

    @classmethod
    def baseline(cls, nt: "NeurotransmitterType") -> float:
        baselines = {
            cls.DOPAMINE: 0.35,
            cls.OXYTOCIN: 0.4,
            cls.SEROTONIN: 0.45,
            cls.ENDORPHIN: 0.3,
            cls.ADRENALINE: 0.15,
            cls.TESTOSTERONE: 0.25,
            cls.CORTISOL: 0.2,
        }
        return baselines.get(nt, 0.3)

    @classmethod
    def half_life(cls, nt: "NeurotransmitterType") -> float:
        half_lives = {
            cls.DOPAMINE: 25.0,
            cls.OXYTOCIN: 40.0,
            cls.SEROTONIN: 50.0,
            cls.ENDORPHIN: 20.0,
            cls.ADRENALINE: 8.0,
            cls.TESTOSTERONE: 60.0,
            cls.CORTISOL: 35.0,
        }
        return half_lives.get(nt, 30.0)

    @classmethod
    def description(cls, nt: "NeurotransmitterType") -> str:
        descriptions = {
            cls.DOPAMINE: "多巴胺 —— 奖赏、渴望、动机",
            cls.OXYTOCIN: "催产素 —— 依恋、信任、共情",
            cls.SEROTONIN: "血清素 —— 情绪稳定、自尊、满足",
            cls.ENDORPHIN: "内啡肽 —— 止痛、放松、愉悦",
            cls.ADRENALINE: "肾上腺素/去甲肾上腺素 —— 唤醒、应激",
            cls.TESTOSTERONE: "睾酮 —— 竞争、支配、性欲",
            cls.CORTISOL: "皮质醇 —— 压力、应激",
        }
        return descriptions.get(nt, "")

    @classmethod
    def associated_emotions(cls, nt: "NeurotransmitterType") -> List[str]:
        associations = {
            cls.DOPAMINE: ["joy", "love", "hope", "anticipation", "excitement"],
            cls.OXYTOCIN: ["love", "trust", "gratitude", "empathy", "contentment"],
            cls.SEROTONIN: ["contentment", "pride", "trust", "hope"],
            cls.ENDORPHIN: ["joy", "contentment", "love", "gratitude"],
            cls.ADRENALINE: ["fear", "anger", "surprise", "excitement", "anxiety"],
            cls.TESTOSTERONE: ["anger", "pride", "jealousy", "love"],
            cls.CORTISOL: ["anxiety", "fear", "sadness", "anger", "jealousy"],
        }
        return associations.get(nt, [])


class EmotionalPhase(str, Enum):
    """
    情感动态变化阶段

    激情期 (0-18个月):
    - 多巴胺+肾上腺素主导
    - 充满激情和新鲜感
    - 大脑活动与吸毒时相似

    依恋期 (18个月-3年):
    - 催产素+内啡肽逐渐取代多巴胺
    - 激情减退，温暖稳定的依恋感

    平淡期 (3年以上):
    - 神经递质水平恢复正常
    - 情感依赖习惯、责任和共同经历

    冲突期:
    - 皮质醇升高
    - 关系中存在压力和不信任
    """
    PASSION = "passion"
    ATTACHMENT = "attachment"
    STABLE = "stable"
    CONFLICT = "conflict"
    TRANSITION = "transition"

    @classmethod
    def description(cls, phase: "EmotionalPhase") -> str:
        descriptions = {
            cls.PASSION: "多巴胺+肾上腺素主导，充满激情和新鲜感，大脑活动与陷入爱情时相似",
            cls.ATTACHMENT: "催产素+内啡肽逐渐取代多巴胺，激情转化为温暖稳定的依恋感",
            cls.STABLE: "神经递质水平恢复正常，情感依赖于习惯、责任和共同经历",
            cls.CONFLICT: "皮质醇升高，关系中存在压力和不信任，需要修复和沟通",
            cls.TRANSITION: "情感处于动态变化中，正在从一个阶段过渡到另一个阶段",
        }
        return descriptions.get(phase, "")

    @classmethod
    def neurochemical_profile(cls, phase: "EmotionalPhase") -> Dict[str, float]:
        profiles = {
            cls.PASSION: {"dopamine": 0.7, "adrenaline": 0.5, "testosterone": 0.4,
                          "oxytocin": 0.3, "serotonin": 0.3},
            cls.ATTACHMENT: {"oxytocin": 0.6, "endorphin": 0.5, "serotonin": 0.4,
                            "dopamine": 0.4, "adrenaline": 0.2},
            cls.STABLE: {"serotonin": 0.5, "endorphin": 0.4, "oxytocin": 0.4,
                        "dopamine": 0.3, "cortisol": 0.1},
            cls.CONFLICT: {"cortisol": 0.6, "adrenaline": 0.5, "testosterone": 0.4,
                          "oxytocin": 0.2, "serotonin": 0.2},
            cls.TRANSITION: {"dopamine": 0.4, "serotonin": 0.4},
        }
        return profiles.get(phase, {})


class AttachmentStyle(str, Enum):
    """
    依恋模式 —— 情感的"底色"

    ┌──────────────┬────────┬──────────────────────────────────┐
    │ 依恋类型     │ 比例   │ 特征                             │
    ├──────────────┼────────┼──────────────────────────────────┤
    │ SECURE       │ ~60%   │ 容易信任，健康稳定的亲密关系     │
    │ ANXIOUS      │ ~20%   │ 害怕被抛弃，缺乏安全感，过度依赖 │
    │ AVOIDANT     │ ~20%   │ 害怕亲密，习惯独立，难以敞开心扉 │
    │ DISORGANIZED │ ~5%    │ 渴望亲密又害怕伤害，行为矛盾     │
    └──────────────┴────────┴──────────────────────────────────┘
    """
    SECURE = "secure"
    ANXIOUS = "anxious"
    AVOIDANT = "avoidant"
    DISORGANIZED = "disorganized"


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


NEUROTRANSMITTER_INTERACTIONS = {
    (NeurotransmitterType.DOPAMINE, NeurotransmitterType.ADRENALINE): 0.3,
    (NeurotransmitterType.DOPAMINE, NeurotransmitterType.TESTOSTERONE): 0.2,
    (NeurotransmitterType.DOPAMINE, NeurotransmitterType.CORTISOL): -0.15,
    (NeurotransmitterType.OXYTOCIN, NeurotransmitterType.CORTISOL): -0.4,
    (NeurotransmitterType.OXYTOCIN, NeurotransmitterType.SEROTONIN): 0.25,
    (NeurotransmitterType.OXYTOCIN, NeurotransmitterType.ENDORPHIN): 0.3,
    (NeurotransmitterType.SEROTONIN, NeurotransmitterType.CORTISOL): -0.3,
    (NeurotransmitterType.SEROTONIN, NeurotransmitterType.ADRENALINE): -0.2,
    (NeurotransmitterType.ENDORPHIN, NeurotransmitterType.CORTISOL): -0.3,
    (NeurotransmitterType.ENDORPHIN, NeurotransmitterType.ADRENALINE): -0.1,
    (NeurotransmitterType.ADRENALINE, NeurotransmitterType.CORTISOL): 0.4,
    (NeurotransmitterType.TESTOSTERONE, NeurotransmitterType.OXYTOCIN): -0.2,
    (NeurotransmitterType.TESTOSTERONE, NeurotransmitterType.CORTISOL): 0.15,
}

COMBINATION_LABELS = {
    frozenset({"dopamine", "adrenaline", "testosterone"}): "初见心动/热恋激情",
    frozenset({"dopamine", "adrenaline"}): "兴奋期待",
    frozenset({"dopamine", "oxytocin"}): "甜蜜依恋",
    frozenset({"oxytocin", "endorphin", "serotonin"}): "长期稳定爱情",
    frozenset({"oxytocin", "serotonin"}): "安心信任",
    frozenset({"oxytocin", "endorphin"}): "温暖亲密",
    frozenset({"endorphin", "serotonin"}): "满足平静",
    frozenset({"cortisol", "adrenaline"}): "紧张应激",
    frozenset({"cortisol", "adrenaline", "testosterone"}): "愤怒冲突",
    frozenset({"cortisol",}): "压力焦虑",
    frozenset({"dopamine",}): "渴望期待",
    frozenset({"oxytocin",}): "依恋温暖",
    frozenset({"serotonin",}): "平静稳定",
    frozenset({"endorphin",}): "舒适放松",
    frozenset({"adrenaline",}): "警觉唤醒",
    frozenset({"testosterone",}): "竞争支配",
}
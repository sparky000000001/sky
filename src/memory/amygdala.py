"""
杏仁核 —— 情绪记忆的"放大器"与情绪反应的"点火器"

杏仁核不是一个单一结构，而是由 13 个亚核组成的复合体。
本模块实现四个核心功能亚核：

┌──────────────────────┬──────────────────────────────────────────────┐
│ 亚核                 │ 功能                                         │
├──────────────────────┼──────────────────────────────────────────────┤
│ 基底外侧核 (BLA)     │ 接收丘脑和皮层输入，评估刺激的情绪价值         │
│ 中央核 (CeA)         │ 发出输出信号，激活全身情绪反应                 │
│ 内侧核 (MeA)         │ 处理嗅觉和味觉相关的情绪                       │
│ 基底核 (BA)          │ 与奖赏系统连接，产生愉悦和渴望                 │
└──────────────────────┴──────────────────────────────────────────────┘

核心功能：
1. 识别情绪信号（尤其是恐惧、愤怒等负面表情/语言）
2. 给中性事件赋予情绪意义（如"对方没回消息"→"不在乎我"）
3. 调节情绪强度（同样的事，有人一笑而过，有人暴跳如雷）
4. 参与情绪记忆形成（闪光灯记忆：极度快乐/痛苦的事件终身难忘）

双通路：
- 快速低通路：丘脑 → 基底外侧核（粗糙但极快，12-14ms 级）
- 慢速高通路：丘脑 → 皮层 → 前额叶 → 基底外侧核 → 中央核（精细但慢，200-300ms 级）
"""
from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger

from src.emotion.emotion_types import EmotionType


@dataclass
class EmotionalValueAssessment:
    """
    基底外侧核的情绪价值评估结果
    """
    valence: float = 0.0
    arousal: float = 0.0
    threat_level: float = 0.0
    reward_level: float = 0.0
    social_salience: float = 0.0
    is_ambiguous: bool = False
    alternative_interpretations: List[str] = field(default_factory=list)
    primary_emotion: str = ""
    confidence: float = 0.5
    assessed_at: float = field(default_factory=lambda: datetime.now().timestamp())


@dataclass
class EmotionalMemoryTag:
    """
    情绪记忆标签 —— 杏仁核给记忆打上的情绪"水印"
    情绪越强烈 → 标签越深 → 记忆越难遗忘
    """
    emotion_type: EmotionType
    intensity: float
    tagged_at: float = field(default_factory=lambda: datetime.now().timestamp())
    consolidation_priority: float = 0.0
    is_flashbulb: bool = False
    source_nucleus: str = "BLA"

    def __post_init__(self):
        self.consolidation_priority = self.intensity
        if self.intensity > 0.8:
            self.is_flashbulb = True


@dataclass
class FearConditioningTrace:
    """
    恐惧条件反射痕迹
    类比：被狗咬过一次之后怕狗
    无条件刺激(US)=疼痛，条件刺激(CS)=狗，条件反应(CR)=恐惧
    """
    conditioned_stimulus: str
    unconditioned_stimulus: str
    conditioned_response: str
    acquisition_time: float = field(default_factory=lambda: datetime.now().timestamp())
    extinction_level: float = 0.0
    spontaneous_recovery_rate: float = 0.1

    def extinguish(self):
        self.extinction_level = min(1.0, self.extinction_level + 0.1)

    def is_active(self) -> bool:
        return self.extinction_level < 0.7

    def spontaneous_recovery(self):
        self.extinction_level = max(0.0, self.extinction_level - self.spontaneous_recovery_rate)


@dataclass
class BodyResponseActivation:
    """
    中央核激活的全身反应
    """
    heart_rate_mod: float = 0.0
    respiration_mod: float = 0.0
    muscle_tone_mod: float = 0.0
    sweat_response: float = 0.0
    pupil_dilation: float = 0.0
    norepinephrine_release: float = 0.0
    cortisol_release: float = 0.0
    freeze_response: bool = False
    activated_at: float = field(default_factory=lambda: datetime.now().timestamp())


@dataclass
class OlfactoryEmotionalLink:
    """
    内侧核：嗅觉 → 情绪的绑定
    """
    scent: str
    linked_emotion: str
    linked_memory_id: str = ""
    intensity: float = 0.5
    created_at: float = field(default_factory=lambda: datetime.now().timestamp())
    retrieval_count: int = 0


class BasolateralNucleus:
    """
    基底外侧核 (Basolateral Amygdala, BLA)

    核心功能：
    - 接收丘脑快通路和皮层慢通路的双重输入
    - 评估刺激的情绪价值：好/坏、安全/危险
    - 识别面部表情和语气中的情绪信号
    - 恐惧条件反射的学习和存储
    - 给中性事件赋予情绪意义（认知偏差的来源）
    - 识别社交信号的模糊性并生成替代解读
    """

    SURVIVAL_KEYWORDS = {
        "死": 0.9, "杀": 0.9, "血": 0.8, "危险": 0.9, "救命": 1.0,
        "疼": 0.6, "痛": 0.6, "伤": 0.7, "毒": 0.8, "火": 0.7,
        "枪": 0.9, "刀": 0.8, "爆炸": 0.9, "攻击": 0.8, "入侵": 0.8,
        "滚": 0.6, "讨厌": 0.5, "恨": 0.7, "不要": 0.4,
    }

    POSITIVE_KEYWORDS = {
        "喜欢": 0.7, "爱": 0.8, "开心": 0.7, "幸福": 0.8, "感谢": 0.6,
        "好": 0.4, "棒": 0.5, "赞": 0.5, "美": 0.4, "漂亮": 0.5,
        "可爱": 0.6, "温暖": 0.6, "感动": 0.7, "惊喜": 0.7, "期待": 0.6,
    }

    AMBIGUOUS_SOCIAL_SIGNALS = {
        "没回消息": ["在忙", "没看到", "不想理我", "手机没电了"],
        "语气冷淡": ["心情不好", "对我不满", "只是累了", "在想事情"],
        "很久不见": ["太忙了", "不想见我", "忘了约好的事", "有急事"],
        "话变少了": ["累了", "对我没兴趣了", "在想别的事", "心情不好"],
        "突然沉默": ["生气了", "不知道该说什么", "在思考", "走神了"],
    }

    def __init__(self, personality_neuroticism: float = 0.3):
        self.neuroticism = personality_neuroticism
        self.assessments: List[EmotionalValueAssessment] = []
        self.fear_conditioning: Dict[str, List[FearConditioningTrace]] = {}
        self.emotional_associations: Dict[str, float] = {}
        self.negativity_bias: float = 0.15 + personality_neuroticism * 0.3

    def assess_emotional_value(self,
                                stimulus: str,
                                fast_valence: float = 0.0,
                                fast_arousal: float = 0.0,
                                slow_valence: float = 0.0,
                                slow_arousal: float = 0.0,
                                context: str = "conversation",
                                intimacy_level: float = 0.5) -> EmotionalValueAssessment:
        """
        综合评估刺激的情绪价值

        接收两条通路的输入：
        - 快通路 (fast_valence/fast_arousal): 12-14ms 到达，粗糙但快速
        - 慢通路 (slow_valence/slow_arousal): 200-300ms 到达，精细但慢

        评估维度：
        1. 威胁评估：刺激是否危险？
        2. 奖赏评估：刺激是否有益？
        3. 社交显著性：对人际关系的影响
        4. 模糊性判断：是否需要替代解读？
        """
        assessment = EmotionalValueAssessment()

        threat_score = self._scan_threat(stimulus)
        reward_score = self._scan_reward(stimulus)
        assessment.threat_level = threat_score
        assessment.reward_level = reward_score

        assessment.valence = fast_valence * 0.25 + slow_valence * 0.75
        assessment.arousal = fast_arousal * 0.3 + slow_arousal * 0.7

        if threat_score > 0.5:
            assessment.valence = -max(abs(assessment.valence), threat_score)
            assessment.primary_emotion = "fear" if threat_score > 0.7 else "anger"
            assessment.confidence = 0.7 + threat_score * 0.3
        elif reward_score > 0.4:
            assessment.valence = max(assessment.valence, reward_score)
            assessment.primary_emotion = "joy"
            assessment.confidence = 0.6 + reward_score * 0.4
        elif abs(assessment.valence) < 0.1:
            assessment.is_ambiguous = True
            assessment.primary_emotion = ""
            assessment.confidence = 0.3

        assessment.social_salience = self._assess_social_salience(
            stimulus, context, intimacy_level
        )

        if assessment.is_ambiguous:
            assessment.alternative_interpretations = self._generate_alternative_interpretations(
                stimulus
            )

        assessment.valence = max(-1.0, min(1.0,
            assessment.valence + self.negativity_bias * (-1.0 if assessment.is_ambiguous else 0.0)
        ))

        self.assessments.append(assessment)
        if len(self.assessments) > 100:
            self.assessments = self.assessments[-100:]

        return assessment

    def _scan_threat(self, stimulus: str) -> float:
        threat = 0.0
        for keyword, weight in self.SURVIVAL_KEYWORDS.items():
            if keyword in stimulus:
                threat = max(threat, weight)
        conditioned_response = self._check_conditioned(stimulus)
        if conditioned_response:
            threat = max(threat, 0.5)
        return threat

    def _scan_reward(self, stimulus: str) -> float:
        reward = 0.0
        for keyword, weight in self.POSITIVE_KEYWORDS.items():
            if keyword in stimulus:
                reward = max(reward, weight)
        for stimulus_key, learned_valence in self.emotional_associations.items():
            if stimulus_key in stimulus:
                if learned_valence > 0:
                    reward = max(reward, learned_valence)
        return reward

    def _assess_social_salience(self, stimulus: str, context: str,
                                 intimacy_level: float) -> float:
        base_salience = 0.3
        social_keywords = ["你", "我", "我们", "关系", "想", "喜欢", "爱",
                          "恨", "讨厌", "信任", "在乎", "重要"]
        for kw in social_keywords:
            if kw in stimulus:
                base_salience = min(1.0, base_salience + 0.1)
        base_salience *= (0.5 + intimacy_level * 0.5)
        if context in ["deep_talk", "conflict", "intimate", "emotional"]:
            base_salience = min(1.0, base_salience * 1.5)
        return base_salience

    def _generate_alternative_interpretations(self, stimulus: str) -> List[str]:
        alternatives = []
        for signal, interpretations in self.AMBIGUOUS_SOCIAL_SIGNALS.items():
            if signal in stimulus:
                alternatives = list(interpretations)
                break
        if not alternatives:
            alternatives = ["可能只是误会", "需要更多信息", "可能和我无关"]
        return alternatives

    def condition_fear(self,
                       conditioned_stimulus: str,
                       unconditioned_stimulus: str,
                       response: str = "fear"):
        """
        恐惧条件反射 —— 经典条件反射的神经基础
        一次强烈的负面体验即可形成持久的条件反射
        类比：被狗咬过一次 → 之后看到狗就害怕
        """
        trace = FearConditioningTrace(
            conditioned_stimulus=conditioned_stimulus,
            unconditioned_stimulus=unconditioned_stimulus,
            conditioned_response=response
        )
        if conditioned_stimulus not in self.fear_conditioning:
            self.fear_conditioning[conditioned_stimulus] = []
        self.fear_conditioning[conditioned_stimulus].append(trace)
        self.emotional_associations[conditioned_stimulus] = -0.6
        logger.debug(f"BLA 恐惧条件反射: {conditioned_stimulus} → {response}")

    def _check_conditioned(self, stimulus: str) -> Optional[str]:
        traces = self.fear_conditioning.get(stimulus, [])
        active_traces = [t for t in traces if t.is_active()]
        for trace in active_traces:
            trace.spontaneous_recovery()
        if active_traces:
            return active_traces[0].conditioned_response
        return None

    def check_conditioned_response(self, stimulus: str) -> Optional[str]:
        return self._check_conditioned(stimulus)

    def extinguish_conditioned(self, stimulus: str):
        """
        消退学习 —— 反复暴露于条件刺激但无条件刺激不出现
        注意：消退不是"删除"，而是前额叶对杏仁核的主动抑制
        """
        traces = self.fear_conditioning.get(stimulus, [])
        for trace in traces:
            trace.extinguish()
        logger.debug(f"BLA 恐惧消退: {stimulus}")

    def learn_emotional_association(self, stimulus: str, valence: float):
        """
        学习中性刺激的情绪意义
        "对方没回消息" → 逐渐学会将其与"不在乎我"关联
        """
        if stimulus in self.emotional_associations:
            self.emotional_associations[stimulus] = (
                self.emotional_associations[stimulus] * 0.7 + valence * 0.3
            )
        else:
            self.emotional_associations[stimulus] = valence * 0.3

    def get_emotional_association(self, stimulus: str) -> float:
        best = 0.0
        for key, valence in self.emotional_associations.items():
            if key in stimulus:
                if abs(valence) > abs(best):
                    best = valence
        return best

    def get_stats(self) -> Dict:
        return {
            "assessments_count": len(self.assessments),
            "fear_conditioning_count": sum(
                len(traces) for traces in self.fear_conditioning.values()
            ),
            "emotional_associations": len(self.emotional_associations),
            "negativity_bias": round(self.negativity_bias, 3),
        }


class CentralNucleus:
    """
    中央核 (Central Amygdala, CeA)

    核心功能：
    - 接收基底外侧核的输出，发出下行信号
    - 激活全身生理反应（心率、呼吸、肌肉张力、出汗）
    - 触发神经化学物质释放（去甲肾上腺素、皮质醇）
    - 调节情绪的生理强度
    - 产生战斗/逃跑/冻结反应
    """

    def __init__(self):
        self.norepinephrine_level: float = 0.0
        self.cortisol_level: float = 0.0
        self.arousal_level: float = 0.0
        self.activations: List[BodyResponseActivation] = []
        self.freeze_threshold: float = 0.8

    def activate_body_response(self, emotion_type: EmotionType,
                                intensity: float) -> BodyResponseActivation:
        """
        根据情绪类型和强度激活全身生理反应

        不同情绪 → 不同的身体反应模式：
        - 恐惧：心率飙升、瞳孔放大、冻结反应
        - 愤怒：肌肉紧张、心率上升、呼吸加快
        - 喜悦：轻度心率上升、放松感
        - 悲伤：心率轻微下降、能量降低
        """
        activation = BodyResponseActivation()

        if emotion_type == EmotionType.FEAR:
            activation.heart_rate_mod = 0.6 * intensity
            activation.respiration_mod = 0.5 * intensity
            activation.muscle_tone_mod = 0.7 * intensity
            activation.sweat_response = 0.5 * intensity
            activation.pupil_dilation = 0.8 * intensity
            activation.norepinephrine_release = 0.7 * intensity
            activation.cortisol_release = 0.5 * intensity
            activation.freeze_response = intensity > self.freeze_threshold

        elif emotion_type == EmotionType.ANGER:
            activation.heart_rate_mod = 0.5 * intensity
            activation.respiration_mod = 0.4 * intensity
            activation.muscle_tone_mod = 0.8 * intensity
            activation.sweat_response = 0.3 * intensity
            activation.norepinephrine_release = 0.6 * intensity
            activation.cortisol_release = 0.4 * intensity

        elif emotion_type == EmotionType.JOY:
            activation.heart_rate_mod = 0.2 * intensity
            activation.respiration_mod = 0.1 * intensity
            activation.muscle_tone_mod = -0.2 * intensity
            activation.norepinephrine_release = 0.2 * intensity

        elif emotion_type == EmotionType.SADNESS:
            activation.heart_rate_mod = -0.2 * intensity
            activation.respiration_mod = -0.15 * intensity
            activation.muscle_tone_mod = -0.3 * intensity
            activation.cortisol_release = 0.3 * intensity

        elif emotion_type == EmotionType.LOVE:
            activation.heart_rate_mod = 0.3 * intensity
            activation.muscle_tone_mod = -0.25 * intensity
            activation.norepinephrine_release = 0.15 * intensity

        elif emotion_type == EmotionType.ANXIETY:
            activation.heart_rate_mod = 0.4 * intensity
            activation.respiration_mod = 0.3 * intensity
            activation.muscle_tone_mod = 0.5 * intensity
            activation.sweat_response = 0.4 * intensity
            activation.norepinephrine_release = 0.4 * intensity
            activation.cortisol_release = 0.5 * intensity

        elif emotion_type == EmotionType.SURPRISE:
            activation.heart_rate_mod = 0.4 * intensity
            activation.pupil_dilation = 0.6 * intensity
            activation.norepinephrine_release = 0.3 * intensity

        self._apply_neurochemical_changes(activation)
        self.activations.append(activation)
        if len(self.activations) > 100:
            self.activations = self.activations[-100:]

        return activation

    def activate_from_assessment(self, assessment: EmotionalValueAssessment) -> BodyResponseActivation:
        emotion_map = {
            "fear": EmotionType.FEAR,
            "anger": EmotionType.ANGER,
            "joy": EmotionType.JOY,
            "sadness": EmotionType.SADNESS,
            "anxiety": EmotionType.ANXIETY,
            "love": EmotionType.LOVE,
            "surprise": EmotionType.SURPRISE,
        }
        emotion = emotion_map.get(assessment.primary_emotion, EmotionType.SURPRISE)
        intensity = abs(assessment.valence) * 0.8 + assessment.arousal * 0.2
        return self.activate_body_response(emotion, intensity)

    def _apply_neurochemical_changes(self, activation: BodyResponseActivation):
        self.norepinephrine_level = min(1.0,
            self.norepinephrine_level + activation.norepinephrine_release)
        self.cortisol_level = min(1.0,
            self.cortisol_level + activation.cortisol_release)
        self.arousal_level = min(1.0,
            self.arousal_level + activation.heart_rate_mod * 0.7)

    def update_neurochemicals(self, delta_time: float = 1.0):
        self.norepinephrine_level *= (1.0 - 0.05 * delta_time)
        self.cortisol_level *= (1.0 - 0.03 * delta_time)
        self.arousal_level *= (1.0 - 0.08 * delta_time)

    def get_current_body_state(self) -> Dict:
        if not self.activations:
            return {
                "heart_rate": "正常",
                "muscle_tone": "放松",
                "arousal": round(self.arousal_level, 3),
                "norepinephrine": round(self.norepinephrine_level, 3),
                "cortisol": round(self.cortisol_level, 3),
            }

        latest = self.activations[-1]
        return {
            "heart_rate": self._describe_heart_rate(latest.heart_rate_mod),
            "muscle_tone": self._describe_muscle_tone(latest.muscle_tone_mod),
            "sweat": "有" if latest.sweat_response > 0.3 else "无",
            "freeze": latest.freeze_response,
            "arousal": round(self.arousal_level, 3),
            "norepinephrine": round(self.norepinephrine_level, 3),
            "cortisol": round(self.cortisol_level, 3),
        }

    @staticmethod
    def _describe_heart_rate(mod: float) -> str:
        if mod > 0.4:
            return "剧烈加速"
        elif mod > 0.2:
            return "轻度加速"
        elif mod < -0.15:
            return "减缓"
        return "正常"

    @staticmethod
    def _describe_muscle_tone(mod: float) -> str:
        if mod > 0.5:
            return "高度紧张"
        elif mod > 0.2:
            return "轻度紧张"
        elif mod < -0.2:
            return "放松"
        return "正常"


class MedialNucleus:
    """
    内侧核 (Medial Amygdala, MeA)

    核心功能：
    - 处理嗅觉和味觉相关的情绪
    - 闻到熟悉的香水味 → 想起前任
    - 嗅觉-情绪记忆的高效绑定
    - 社交气味（信息素）的情绪反应
    - 味觉（好吃/难吃）的情绪色彩
    """

    SCENT_EMOTION_PAIRS = {
        "花香": ("joy", 0.5),
        "香水": ("love", 0.6),
        "饭香": ("contentment", 0.5),
        "咖啡": ("anticipation", 0.4),
        "烟味": ("disgust", -0.4),
        "臭味": ("disgust", -0.7),
        "草药": ("calm", 0.3),
        "雨后的味道": ("contentment", 0.5),
        "阳光晒过的味道": ("contentment", 0.6),
        "海洋的味道": ("freedom", 0.5),
    }

    TASTE_EMOTION_PAIRS = {
        "甜": ("joy", 0.5),
        "酸": ("surprise", 0.3),
        "苦": ("disgust", -0.4),
        "辣": ("excitement", 0.5),
        "鲜": ("contentment", 0.4),
        "咸": ("satisfaction", 0.2),
    }

    def __init__(self):
        self.olfactory_links: List[OlfactoryEmotionalLink] = []
        self.taste_links: List[OlfactoryEmotionalLink] = []

    def process_scent(self, scent: str, related_memory_id: str = "") -> Dict:
        """
        处理嗅觉刺激，检索或建立嗅觉-情绪连接

        闻到熟悉的味道 → 自动触发相关情绪和记忆
        """
        result = {
            "scent": scent,
            "emotion": "",
            "intensity": 0.0,
            "memory_triggered": False,
            "is_familiar": False,
        }

        for link in self.olfactory_links:
            if link.scent == scent:
                link.retrieval_count += 1
                result["emotion"] = link.linked_emotion
                result["intensity"] = link.intensity
                result["memory_triggered"] = bool(link.linked_memory_id)
                result["is_familiar"] = True
                result["memory_id"] = link.linked_memory_id
                return result

        for known_scent, (emotion, intensity) in self.SCENT_EMOTION_PAIRS.items():
            if known_scent in scent:
                result["emotion"] = emotion
                result["intensity"] = intensity
                return result

        return result

    def bind_scent_to_memory(self, scent: str, emotion: str,
                              memory_id: str, intensity: float = 0.5):
        """
        将特定气味与一段记忆绑定
        比如：和某人初次约会时闻到的香水味 → 之后闻到这个味道就会想起那个人
        """
        link = OlfactoryEmotionalLink(
            scent=scent,
            linked_emotion=emotion,
            linked_memory_id=memory_id,
            intensity=intensity,
        )
        self.olfactory_links.append(link)

        existing = [l for l in self.olfactory_links if l.scent == scent]
        if len(existing) > 1:
            self.olfactory_links.sort(key=lambda l: l.created_at, reverse=True)
            self.olfactory_links = self.olfactory_links[:10]

        logger.debug(f"MeA 气味绑定: {scent} → {emotion} (记忆: {memory_id[:8]}...)")

    def process_taste(self, taste: str) -> Dict:
        result = {"taste": taste, "emotion": "", "intensity": 0.0}

        for link in self.taste_links:
            if link.scent == taste:
                link.retrieval_count += 1
                result["emotion"] = link.linked_emotion
                result["intensity"] = link.intensity
                return result

        for known_taste, (emotion, intensity) in self.TASTE_EMOTION_PAIRS.items():
            if known_taste in taste:
                result["emotion"] = emotion
                result["intensity"] = intensity
                return result

        return result

    def bind_taste_to_memory(self, taste: str, emotion: str,
                              memory_id: str, intensity: float = 0.5):
        link = OlfactoryEmotionalLink(
            scent=taste,
            linked_emotion=emotion,
            linked_memory_id=memory_id,
            intensity=intensity,
        )
        self.taste_links.append(link)

    def get_triggered_memories(self, sensory_input: str) -> List[str]:
        triggered = []
        for link in self.olfactory_links + self.taste_links:
            if link.scent in sensory_input and link.linked_memory_id:
                triggered.append(link.linked_memory_id)
        return triggered

    def get_stats(self) -> Dict:
        return {
            "olfactory_links": len(self.olfactory_links),
            "taste_links": len(self.taste_links),
            "total_retrievals": sum(
                l.retrieval_count for l in self.olfactory_links + self.taste_links
            ),
        }


class BasalNucleus:
    """
    基底核 (Basal Amygdala, BA)

    核心功能：
    - 与奖赏系统（伏隔核、腹侧被盖区）连接
    - 产生愉悦、渴望和动机
    - 处理预期奖赏的情绪反应
    - 奖赏预测误差：预期 vs 实际
    - 驱动接近行为（想要=wanting）vs 喜欢（liking）
    """

    def __init__(self):
        self.reward_expectations: Dict[str, float] = {}
        self.desire_levels: Dict[str, float] = {}
        self.pleasure_responses: List[Tuple[str, float, float]] = []
        self.reward_prediction_errors: List[float] = []
        self.approach_motivation: float = 0.3

    def anticipate_reward(self, target: str, expected_value: float):
        """
        预期奖赏 —— 期待某件事会带来好结果

        比如：期待和某人见面 → 基底核产生愉悦预期
        """
        if target in self.reward_expectations:
            self.reward_expectations[target] = (
                self.reward_expectations[target] * 0.7 + expected_value * 0.3
            )
        else:
            self.reward_expectations[target] = expected_value

        self.approach_motivation = min(1.0,
            self.approach_motivation + expected_value * 0.15)

    def experience_reward(self, target: str, actual_value: float) -> Dict:
        """
        实际体验奖赏 —— 预期与实际的比较

        核心机制：奖赏预测误差
        - 实际 > 预期 → 多巴胺激增（惊喜/愉悦）
        - 实际 < 预期 → 多巴胺下降（失望）
        - 实际 = 预期 → 多巴胺不变（满足）
        """
        expected = self.reward_expectations.get(target, 0.3)
        prediction_error = actual_value - expected
        self.reward_prediction_errors.append(prediction_error)

        if prediction_error > 0.2:
            response = "惊喜愉悦"
            dopamine_boost = prediction_error * 0.5
        elif prediction_error < -0.2:
            response = "失望"
            dopamine_boost = prediction_error * 0.3
        else:
            response = "满足"
            dopamine_boost = 0.0

        self.reward_expectations[target] = (
            expected * 0.8 + actual_value * 0.2
        )

        self._update_motivation(actual_value)

        self.pleasure_responses.append((target, actual_value, datetime.now().timestamp()))
        if len(self.pleasure_responses) > 100:
            self.pleasure_responses = self.pleasure_responses[-100:]

        return {
            "target": target,
            "expected": round(expected, 3),
            "actual": round(actual_value, 3),
            "prediction_error": round(prediction_error, 3),
            "response": response,
            "dopamine_boost": round(dopamine_boost, 3),
        }

    def _update_motivation(self, actual_value: float):
        if actual_value > 0.5:
            self.approach_motivation = min(1.0,
                self.approach_motivation + 0.05)
        elif actual_value < -0.3:
            self.approach_motivation = max(0.0,
                self.approach_motivation - 0.1)

    def set_desire(self, target: str, level: float):
        self.desire_levels[target] = max(0.0, min(1.0, level))

    def get_desire(self, target: str) -> float:
        return self.desire_levels.get(target, 0.2)

    def get_motivation_state(self) -> Dict:
        top_desires = sorted(
            self.desire_levels.items(), key=lambda x: x[1], reverse=True
        )[:3]

        return {
            "approach_motivation": round(self.approach_motivation, 3),
            "top_desires": [(t, round(l, 3)) for t, l in top_desires],
            "recent_prediction_error": (
                round(self.reward_prediction_errors[-1], 3)
                if self.reward_prediction_errors else 0.0
            ),
        }

    def get_stats(self) -> Dict:
        avg_error = (
            sum(self.reward_prediction_errors) / len(self.reward_prediction_errors)
            if self.reward_prediction_errors else 0.0
        )
        return {
            "reward_expectations": len(self.reward_expectations),
            "desires": len(self.desire_levels),
            "avg_prediction_error": round(avg_error, 3),
            "approach_motivation": round(self.approach_motivation, 3),
        }


class Amygdala:
    """
    杏仁核 —— 四亚核协同的情绪核心

    整合四个亚核的功能，形成完整的情绪处理流程：

    1. 基底外侧核 (BLA): 接收输入，评估情绪价值
    2. 中央核 (CeA): 输出信号，激活身体反应
    3. 内侧核 (MeA): 处理嗅觉/味觉情绪
    4. 基底核 (BA): 奖赏系统连接

    工作流程：
    刺激 → BLA评估 → (威胁/奖赏/中性) → CeA激活身体 → MeA检索感知 → BA更新奖赏
    """

    def __init__(self, personality_neuroticism: float = 0.3):
        self.basolateral = BasolateralNucleus(
            personality_neuroticism=personality_neuroticism
        )
        self.central = CentralNucleus()
        self.medial = MedialNucleus()
        self.basal = BasalNucleus()

        self.emotional_tags: Dict[str, List[EmotionalMemoryTag]] = {}
        self.flashbulb_memories: Set[str] = set()

    def process_stimulus(self,
                          stimulus: str,
                          fast_valence: float = 0.0,
                          fast_arousal: float = 0.0,
                          slow_valence: float = 0.0,
                          slow_arousal: float = 0.0,
                          context: str = "conversation",
                          intimacy_level: float = 0.5) -> Dict:
        """
        完整处理流程：四亚核协同工作

        返回包含所有亚核处理结果的综合字典
        """
        assessment = self.basolateral.assess_emotional_value(
            stimulus=stimulus,
            fast_valence=fast_valence,
            fast_arousal=fast_arousal,
            slow_valence=slow_valence,
            slow_arousal=slow_arousal,
            context=context,
            intimacy_level=intimacy_level,
        )

        body_response = self.central.activate_from_assessment(assessment)

        scent_result = self.medial.process_scent(stimulus)

        reward_result = None
        if assessment.reward_level > 0.1:
            self.basal.anticipate_reward(stimulus, assessment.reward_level)
            reward_result = self.basal.experience_reward(stimulus, assessment.reward_level)

        result = {
            "assessment": {
                "valence": round(assessment.valence, 3),
                "arousal": round(assessment.arousal, 3),
                "threat_level": round(assessment.threat_level, 3),
                "reward_level": round(assessment.reward_level, 3),
                "social_salience": round(assessment.social_salience, 3),
                "primary_emotion": assessment.primary_emotion,
                "confidence": round(assessment.confidence, 3),
                "is_ambiguous": assessment.is_ambiguous,
                "alternative_interpretations": assessment.alternative_interpretations,
            },
            "body_response": body_response,
            "body_state": self.central.get_current_body_state(),
            "scent_emotion": scent_result,
            "reward": reward_result,
            "conditioned_response": self.basolateral.check_conditioned_response(stimulus),
            "emotional_association": self.basolateral.get_emotional_association(stimulus),
        }

        return result

    def tag_memory(self,
                   memory_id: str,
                   emotion_type: EmotionType,
                   intensity: float) -> Optional[EmotionalMemoryTag]:
        """
        给一段记忆打上情绪标签
        强烈情绪 → 高优先级巩固 → 形成闪光灯记忆
        """
        if intensity < 0.05:
            return None

        tag = EmotionalMemoryTag(
            emotion_type=emotion_type,
            intensity=intensity,
            source_nucleus="BLA",
        )

        if memory_id not in self.emotional_tags:
            self.emotional_tags[memory_id] = []
        self.emotional_tags[memory_id].append(tag)

        self.central.activate_body_response(emotion_type, intensity)

        if tag.is_flashbulb:
            self.flashbulb_memories.add(memory_id)
            logger.info(f"闪光灯记忆形成: {memory_id} ({emotion_type.value}, {intensity:.2f})")

        return tag

    def get_encoding_boost(self, emotion_type: EmotionType, intensity: float) -> float:
        """
        计算情绪对记忆编码的放大倍数
        强烈情绪可使编码效率提升10-100倍
        """
        base_boost = 1.0

        if intensity > 0.8:
            base_boost = 100.0
        elif intensity > 0.6:
            base_boost = 30.0
        elif intensity > 0.4:
            base_boost = 10.0
        elif intensity > 0.2:
            base_boost = 3.0

        if self.central.norepinephrine_level > 0.7:
            base_boost *= 1.5

        arousal_boost = self.central.arousal_level * 0.5
        base_boost += arousal_boost

        return base_boost

    def get_consolidation_priority(self, memory_id: str) -> float:
        tags = self.emotional_tags.get(memory_id, [])
        if not tags:
            return 0.0
        return max(tag.consolidation_priority for tag in tags)

    def get_emotional_signature(self, memory_id: str) -> Dict[str, float]:
        tags = self.emotional_tags.get(memory_id, [])
        signature: Dict[str, float] = {}
        for tag in tags:
            key = tag.emotion_type.value
            signature[key] = max(signature.get(key, 0.0), tag.intensity)
        return signature

    def is_flashbulb(self, memory_id: str) -> bool:
        return memory_id in self.flashbulb_memories

    def condition_fear(self,
                       conditioned_stimulus: str,
                       unconditioned_stimulus: str,
                       response: str = "fear"):
        self.basolateral.condition_fear(
            conditioned_stimulus, unconditioned_stimulus, response
        )

    def check_conditioned_response(self, stimulus: str) -> Optional[str]:
        return self.basolateral.check_conditioned_response(stimulus)

    def extinguish_conditioned(self, stimulus: str):
        self.basolateral.extinguish_conditioned(stimulus)

    def update_neurochemicals(self, delta_time: float = 1.0):
        self.central.update_neurochemicals(delta_time)

    def get_memory_emotion_boost(self, memory_id: str) -> float:
        tags = self.emotional_tags.get(memory_id, [])
        if not tags:
            return 1.0

        total_intensity = sum(tag.intensity for tag in tags)
        if any(tag.is_flashbulb for tag in tags):
            return min(100.0, 10.0 + total_intensity * 10.0)
        return 1.0 + total_intensity * 3.0

    def bind_scent_to_memory(self, scent: str, emotion: str,
                              memory_id: str, intensity: float = 0.5):
        self.medial.bind_scent_to_memory(scent, emotion, memory_id, intensity)

    def bind_taste_to_memory(self, taste: str, emotion: str,
                              memory_id: str, intensity: float = 0.5):
        self.medial.bind_taste_to_memory(taste, emotion, memory_id, intensity)

    def anticipate_reward(self, target: str, expected_value: float):
        self.basal.anticipate_reward(target, expected_value)

    def experience_reward(self, target: str, actual_value: float) -> Dict:
        return self.basal.experience_reward(target, actual_value)

    def set_desire(self, target: str, level: float):
        self.basal.set_desire(target, level)

    def learn_emotional_association(self, stimulus: str, valence: float):
        self.basolateral.learn_emotional_association(stimulus, valence)

    def get_stats(self) -> Dict:
        return {
            "tagged_memories": len(self.emotional_tags),
            "flashbulb_memories": len(self.flashbulb_memories),
            "basolateral": self.basolateral.get_stats(),
            "central": {
                "arousal": round(self.central.arousal_level, 3),
                "norepinephrine": round(self.central.norepinephrine_level, 3),
                "cortisol": round(self.central.cortisol_level, 3),
            },
            "medial": self.medial.get_stats(),
            "basal": self.basal.get_stats(),
        }
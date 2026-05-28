"""
杏仁核 —— 情绪记忆的"放大器"

核心功能：
1. 编码和存储与强烈情绪相关的记忆
2. 情绪唤醒 → 释放肾上腺素和皮质醇 → 显著增强海马体记忆编码
3. "闪光灯记忆"：高度情绪化的事件形成终身难忘的记忆
4. 恐惧条件反射：与负面情绪绑定的快速学习机制
5. 记忆的情绪着色：中性事件因为情绪而变得难忘

情绪放大效应：强烈情绪可使记忆编码效率提升100倍

工作机制：
- 快速通路：感觉信息 → 丘脑 → 杏仁核（快速但粗糙）
- 慢通路：感觉信息 → 丘脑 → 感觉皮层 → 杏仁核（慢但精细）
"""
from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger

from src.emotion.emotion_types import EmotionType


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


class Amygdala:
    """
    杏仁核 —— 情绪记忆放大器

    两个核心通路：
    1. 快速低通路：丘脑→杏仁核（粗糙但极快，生死攸关）
    2. 慢速高通路：丘脑→皮层→杏仁核（精细但较慢）

    情绪唤醒如何增强记忆：
    1. 强烈情绪 → 杏仁核激活 → 释放去甲肾上腺素
    2. 去甲肾上腺素 → 激活海马体NMDA受体 → LTP增强
    3. 释放皮质醇 → 进一步加强记忆巩固
    4. 结果：情绪记忆的编码效率提升可达100倍

    闪光灯记忆特性：
    - 极度清晰、详细
    - 似乎是"永久保存"的
    - 但不一定准确（每次回忆都在重构）
    """

    def __init__(self):
        self.emotional_tags: Dict[str, List[EmotionalMemoryTag]] = {}
        self.fear_conditioning: Dict[str, List[FearConditioningTrace]] = {}
        self.arousal_level: float = 0.0
        self.norepinephrine_level: float = 0.0
        self.cortisol_level: float = 0.0
        self.flashbulb_memories: Set[str] = set()
        self.valence_bias: float = 0.0
        self.rapid_pathway_active: bool = False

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
            intensity=intensity
        )

        if memory_id not in self.emotional_tags:
            self.emotional_tags[memory_id] = []
        self.emotional_tags[memory_id].append(tag)

        self._update_neurochemical_levels(emotion_type, intensity)

        if tag.is_flashbulb:
            self.flashbulb_memories.add(memory_id)
            logger.info(f"闪光灯记忆形成: {memory_id} ({emotion_type.value}, {intensity:.2f})")

        self.rapid_pathway_active = intensity > 0.6

        return tag

    def _update_neurochemical_levels(self, emotion_type: EmotionType, intensity: float):
        if emotion_type in [EmotionType.FEAR, EmotionType.ANGER,
                            EmotionType.ANXIETY, EmotionType.JEALOUSY]:
            self.norepinephrine_level = min(1.0, self.norepinephrine_level + intensity * 0.4)
            self.cortisol_level = min(1.0, self.cortisol_level + intensity * 0.3)
        elif emotion_type in [EmotionType.JOY, EmotionType.LOVE,
                              EmotionType.EXCITEMENT if hasattr(EmotionType, 'EXCITEMENT') else EmotionType.HOPE]:
            self.norepinephrine_level = min(1.0, self.norepinephrine_level + intensity * 0.2)
        else:
            self.norepinephrine_level = min(1.0, self.norepinephrine_level + intensity * 0.1)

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

        if self.norepinephrine_level > 0.7:
            base_boost *= 1.5

        arousal_boost = self.arousal_level * 0.5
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
        """
        恐惧条件反射 —— 经典条件反射的神经基础
        一次强烈负面体验即可形成持久条件反射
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

        logger.debug(f"杏仁核条件反射: {conditioned_stimulus} → {response}")

    def check_conditioned_response(self, stimulus: str) -> Optional[str]:
        traces = self.fear_conditioning.get(stimulus, [])
        active_traces = [t for t in traces if t.is_active()]

        for trace in active_traces:
            trace.spontaneous_recovery()

        if active_traces:
            return active_traces[0].conditioned_response
        return None

    def extinguish_conditioned(self, stimulus: str):
        """
        消退学习 —— 反复暴露于条件刺激但无条件刺激不出现
        注意：消退不是"删除"，而是前额叶对杏仁核的主动抑制
        这就是为什么恐惧可能"自发恢复"
        """
        traces = self.fear_conditioning.get(stimulus, [])
        for trace in traces:
            trace.extinguish()
        logger.debug(f"杏仁核消退: {stimulus}")

    def update_neurochemicals(self, delta_time: float = 1.0):
        self.norepinephrine_level *= (1.0 - 0.05 * delta_time)
        self.cortisol_level *= (1.0 - 0.03 * delta_time)
        self.arousal_level *= (1.0 - 0.08 * delta_time)

    def get_memory_emotion_boost(self, memory_id: str) -> float:
        tags = self.emotional_tags.get(memory_id, [])
        if not tags:
            return 1.0

        total_intensity = sum(tag.intensity for tag in tags)
        if any(tag.is_flashbulb for tag in tags):
            return min(100.0, 10.0 + total_intensity * 10.0)
        return 1.0 + total_intensity * 3.0

    def get_stats(self) -> Dict:
        return {
            "tagged_memories": len(self.emotional_tags),
            "flashbulb_memories": len(self.flashbulb_memories),
            "fear_conditioning_count": sum(len(traces) for traces in self.fear_conditioning.values()),
            "arousal_level": round(self.arousal_level, 3),
            "norepinephrine": round(self.norepinephrine_level, 3),
            "cortisol": round(self.cortisol_level, 3)
        }
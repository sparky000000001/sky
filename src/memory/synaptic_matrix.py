"""
突触可塑性基础设施 —— 记忆的物理基础

赫布定律："一起放电的神经元，连接在一起"
记忆不是"存储数据"，而是"改变连接"——每次学习和回忆，都在重塑连接强度。

LTP（长时程增强）: 高频刺激 → 谷氨酸释放 → NMDA受体激活 → Ca²⁺内流 → AMPA受体增加 → 突触增强
LTD（长时程抑制）: 低频/异步刺激 → 适度Ca²⁺ → 磷酸酶激活 → AMPA受体内化 → 突触减弱
"""
import math
import random
from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Synapse:
    source: str
    target: str
    strength: float = 0.0
    plasticity_tag: float = 0.0
    nmda_threshold: float = 0.5
    created_at: float = field(default_factory=lambda: datetime.now().timestamp())
    last_modified: float = field(default_factory=lambda: datetime.now().timestamp())
    coactivation_count: int = 0
    ltp_events: int = 0
    ltd_events: int = 0

    def apply_plasticity(self, co_active: bool, learning_rate: float = 0.01):
        if co_active:
            self.coactivation_count += 1
            self.plasticity_tag += learning_rate * (1.0 - self.plasticity_tag)

            if self.plasticity_tag > self.nmda_threshold:
                delta = learning_rate * (1.0 - self.strength) * self.plasticity_tag
                self.strength += delta
                self.ltp_events += 1
            else:
                delta = learning_rate * 0.3 * (1.0 - self.strength)
                self.strength += delta
        else:
            self.plasticity_tag *= 0.9
            delta = -learning_rate * 0.5 * self.strength * (1.0 - self.plasticity_tag)
            self.strength += delta
            if delta < -0.001:
                self.ltd_events += 1

        self.strength = max(0.0, min(1.0, self.strength))
        self.last_modified = datetime.now().timestamp()

    @property
    def is_consolidated(self) -> bool:
        return self.strength > 0.7 and self.ltp_events > 3


class SynapticMatrix:
    """
    突触连接矩阵 —— 记忆存储的物理介质
    模拟约100万亿个突触连接的简化版本
    每个神经元之间的连接强度代表一段记忆痕迹
    """

    def __init__(self, initial_size: int = 1000):
        self.synapses: Dict[Tuple[str, str], Synapse] = {}
        self.neurons: Set[str] = set()
        self.initial_size = initial_size
        self.total_ltp_events: int = 0
        self.total_ltd_events: int = 0

    def ensure_neuron(self, neuron_id: str):
        self.neurons.add(neuron_id)

    def connect(self, source: str, target: str, initial_strength: float = 0.0) -> Synapse:
        self.ensure_neuron(source)
        self.ensure_neuron(target)

        key = (source, target)
        if key not in self.synapses:
            self.synapses[key] = Synapse(
                source=source,
                target=target,
                strength=initial_strength
            )
        return self.synapses[key]

    def get_synapse(self, source: str, target: str) -> Optional[Synapse]:
        return self.synapses.get((source, target))

    def get_strength(self, source: str, target: str) -> float:
        synapse = self.synapses.get((source, target))
        return synapse.strength if synapse else 0.0

    def coactivate(self, source_neurons: Set[str], target_neurons: Set[str],
                   learning_rate: float = 0.01):
        """
        同时激活两组神经元时，它们之间的突触连接增强
        赫布定律：fire together → wire together
        """
        for src in source_neurons:
            for tgt in target_neurons:
                synapse = self.connect(src, tgt, 0.01)
                synapse.apply_plasticity(co_active=True, learning_rate=learning_rate)
                if synapse.strength > 0.5:
                    self.total_ltp_events += 1

    def decouple(self, source_neurons: Set[str], target_neurons: Set[str],
                 learning_rate: float = 0.01):
        """
        异步激活导致突触减弱
        fire apart → wire apart
        """
        for src in source_neurons:
            for tgt in target_neurons:
                synapse = self.get_synapse(src, tgt)
                if synapse and synapse.strength > 0.01:
                    synapse.apply_plasticity(co_active=False, learning_rate=learning_rate)
                    if synapse.strength < 0.3:
                        self.total_ltd_events += 1

    def associative_activation(self, cue_neurons: Set[str]) -> Dict[str, float]:
        """
        联想激活：给定线索神经元，计算所有关联神经元的激活强度
        模拟大脑的自由联想——线索激活一个神经元，
        通过突触连接扩散激活相关神经元
        """
        activations: Dict[str, float] = {}
        visited: Set[str] = set()
        queue: List[Tuple[str, float]] = [(n, 1.0) for n in cue_neurons]

        max_depth = 3
        for depth in range(max_depth):
            next_queue: List[Tuple[str, float]] = []
            for neuron, incoming_strength in queue:
                if neuron in visited:
                    continue
                visited.add(neuron)

                for (src, tgt), synapse in self.synapses.items():
                    if src == neuron and tgt not in visited:
                        propagated = incoming_strength * synapse.strength
                        if propagated > 0.05:
                            activations[tgt] = max(activations.get(tgt, 0.0), propagated)
                            next_queue.append((tgt, propagated))
            queue = next_queue

        return activations

    def get_strongest_connections(self, neuron_id: str, top_k: int = 10) -> List[Synapse]:
        connected = [
            s for (src, tgt), s in self.synapses.items()
            if src == neuron_id or tgt == neuron_id
        ]
        connected.sort(key=lambda s: s.strength, reverse=True)
        return connected[:top_k]

    def get_total_synapse_count(self) -> int:
        return len(self.synapses)

    def get_average_strength(self) -> float:
        if not self.synapses:
            return 0.0
        return sum(s.strength for s in self.synapses.values()) / len(self.synapses)


class HebbianPlasticity:
    """
    赫布可塑性调控器
    管理LTP/LTD的全局参数，模拟神经调质系统
    """

    def __init__(self):
        self.base_learning_rate: float = 0.01
        self.ltp_threshold: float = 0.5
        self.ltd_ratio: float = 0.5
        self.dopamine_modulation: float = 1.0
        self.norepinephrine_modulation: float = 1.0
        self.acetylcholine_modulation: float = 1.0

    def effective_learning_rate(self) -> float:
        return (self.base_learning_rate *
                self.dopamine_modulation *
                self.norepinephrine_modulation *
                self.acetylcholine_modulation)

    def set_attention_level(self, level: float):
        """
        注意力调节乙酰胆碱水平
        高注意力 → 乙酰胆碱升高 → 学习率提升
        """
        self.acetylcholine_modulation = 0.5 + level * 1.5

    def set_emotional_arousal(self, level: float):
        """
        情绪唤醒调节去甲肾上腺素水平
        强烈情绪 → 去甲肾上腺素升高 → 编码增强（闪光灯记忆）
        """
        self.norepinephrine_modulation = 0.3 + level * 2.0

    def set_reward_expectation(self, level: float):
        """
        奖赏预期调节多巴胺水平
        正面预期 → 多巴胺升高 → 突触增强
        """
        self.dopamine_modulation = 0.5 + level * 1.5

    def should_induce_ltp(self, coactivation_score: float) -> bool:
        return coactivation_score > self.ltp_threshold

    def get_ltp_boost(self, coactivation_score: float) -> float:
        if coactivation_score > self.ltp_threshold:
            return 1.0 + (coactivation_score - self.ltp_threshold) * 2.0
        return 1.0
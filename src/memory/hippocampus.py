"""
海马体 —— 记忆的"索引员"与临时仓库

核心功能：
- 位置细胞(Place Cells)：编码空间/情境位置，构成"认知地图"
- 时间细胞(Time Cells)：编码事件发生的时序
- CA1-CA3区：整合多感官信息，生成"时空索引"
- 齿状回(DG)：模式分离，将相似记忆区分开
- 与新皮层协同：海马存"索引"，新皮层存"内容"

损伤后果：无法形成新记忆（顺行性遗忘），但旧记忆不受影响
"""
import hashlib
import random
from typing import Dict, List, Optional, Set, Tuple, Any
from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger

from src.memory.synaptic_matrix import SynapticMatrix, HebbianPlasticity
from src.emotion.emotion_types import EmotionType


@dataclass
class EpisodicIndex:
    """
    情景记忆索引 —— 一段个人经历的"时空快照"
    不存储内容本身，只存储"去哪里找内容"的索引
    """
    index_id: str
    timestamp: float
    context_hash: str
    emotional_signature: Dict[str, float] = field(default_factory=dict)
    sensory_fragments: Dict[str, List[str]] = field(default_factory=dict)
    retrieval_count: int = 0
    last_retrieved: Optional[float] = None
    consolidation_level: float = 0.0
    hippocampal_binding_strength: float = 1.0

    def increment_retrieval(self):
        self.retrieval_count += 1
        self.last_retrieved = datetime.now().timestamp()

    @property
    def needs_consolidation(self) -> bool:
        return self.consolidation_level < 0.3 and self.retrieval_count > 0


@dataclass
class PlaceCell:
    """位置细胞 —— 编码一个情境位置"""
    cell_id: str
    receptive_field: str
    firing_rate: float = 0.0
    connections: Set[str] = field(default_factory=set)

    def activate(self, context: str) -> float:
        similarity = self._context_similarity(self.receptive_field, context)
        self.firing_rate = max(0.0, min(1.0, similarity))
        return self.firing_rate

    @staticmethod
    def _context_similarity(a: str, b: str) -> float:
        set_a = set(a)
        set_b = set(b)
        if not set_a or not set_b:
            return 0.0
        intersection = set_a & set_b
        union = set_a | set_b
        return len(intersection) / len(union) if union else 0.0


@dataclass
class TimeCell:
    """时间细胞 —— 编码事件发生的顺序"""
    cell_id: str
    sequence_position: float
    temporal_context: str = ""

    def get_sequence_score(self, position: float) -> float:
        distance = abs(self.sequence_position - position)
        return max(0.0, 1.0 - distance * 0.1)


class Hippocampus:
    """
    海马体 —— 情景记忆的编码器与索引器

    工作流程：
    1. 接收感官输入 → 齿状回(DG)模式分离 → 区分相似记忆
    2. CA3区：自联想网络 → 从部分线索恢复完整记忆
    3. CA1区：整合输出 → 生成记忆索引
    4. 向新皮层传输索引 → "内容在新皮层，索引在海马"

    尖波涟漪(SWR)：非REM睡眠期间，海马快速重放白天记忆
    → 向新皮层传输，完成系统巩固
    """

    def __init__(self, matrix: SynapticMatrix, plasticity: HebbianPlasticity):
        self.matrix = matrix
        self.plasticity = plasticity
        self.place_cells: Dict[str, PlaceCell] = {}
        self.time_cells: Dict[str, TimeCell] = {}
        self.indices: Dict[str, EpisodicIndex] = {}
        self.indices_by_time: List[str] = []
        self.ca3_autoassociative: Dict[str, List[str]] = {}
        self.temporal_sequence: List[float] = []
        self.swr_active: bool = False

        self._init_place_cells()
        self._init_time_cells()

    def _init_place_cells(self, count: int = 100):
        contexts = [
            "home", "work", "outdoor", "social", "alone",
            "morning", "afternoon", "evening", "night",
            "happy_place", "safe_place", "new_place",
            "familiar", "unfamiliar", "intimate", "public",
            "learning", "playing", "resting", "reflecting"
        ]
        for i in range(count):
            ctx = contexts[i % len(contexts)]
            cell_id = f"place_{i}"
            self.place_cells[cell_id] = PlaceCell(
                cell_id=cell_id,
                receptive_field=f"{ctx}_{random.randint(0, 100)}"
            )

    def _init_time_cells(self, count: int = 50):
        for i in range(count):
            cell_id = f"time_{i}"
            self.time_cells[cell_id] = TimeCell(
                cell_id=cell_id,
                sequence_position=float(i),
                temporal_context=""
            )

    def encode_episode(self,
                       content_hash: str,
                       context: str,
                       emotion_state: Dict[str, float],
                       sensory_data: Dict[str, Any]) -> EpisodicIndex:
        """
        编码一段新的情景记忆
        类比：海马体CA1-CA3区整合多感官信息，生成时空快照
        """
        timestamp = datetime.now().timestamp()
        index_id = hashlib.sha256(
            f"{content_hash}_{timestamp}_{context}".encode()
        ).hexdigest()[:16]

        active_place_cells = self._activate_place_cells(context)
        active_time_cells = self._activate_time_cells(timestamp)

        for pc_id in active_place_cells:
            for tc_id in active_time_cells:
                self.matrix.coactivate({pc_id}, {tc_id}, self.plasticity.effective_learning_rate())

        sensory_fragments = {}
        for modality, data in sensory_data.items():
            fragments = self._fragment_sensory_input(modality, str(data)[:100])
            sensory_fragments[modality] = fragments
            for frag_id in fragments:
                for pc_id in active_place_cells:
                    self.matrix.coactivate(
                        {pc_id}, {frag_id},
                        self.plasticity.effective_learning_rate()
                    )

        emotional_signature = {}
        for emotion_name, intensity in emotion_state.items():
            if intensity > 0.1:
                emotional_signature[emotion_name] = intensity

        index = EpisodicIndex(
            index_id=index_id,
            timestamp=timestamp,
            context_hash=hashlib.md5(context.encode()).hexdigest()[:8],
            emotional_signature=emotional_signature,
            sensory_fragments=sensory_fragments,
        )

        self.indices[index_id] = index
        self.indices_by_time.append(index_id)
        self.temporal_sequence.append(timestamp)

        self._update_ca3_network(index_id, active_place_cells, emotional_signature)

        logger.debug(f"海马体编码情景记忆: {index_id} (情绪: {list(emotional_signature.keys())})")
        return index

    def _activate_place_cells(self, context: str) -> Set[str]:
        active_cells: Set[str] = set()
        for cell in self.place_cells.values():
            rate = cell.activate(context)
            if rate > 0.3:
                active_cells.add(cell.cell_id)
        if len(active_cells) < 5:
            for cell in list(self.place_cells.values())[:10]:
                active_cells.add(cell.cell_id)
        return active_cells

    def _activate_time_cells(self, timestamp: float) -> Set[str]:
        active_cells: Set[str] = set()
        position = len(self.temporal_sequence)

        for cell in self.time_cells.values():
            score = cell.get_sequence_score(position)
            if score > 0.3:
                active_cells.add(cell.cell_id)
        if len(active_cells) < 3:
            for cell in list(self.time_cells.values())[:5]:
                active_cells.add(cell.cell_id)
        return active_cells

    def _fragment_sensory_input(self, modality: str, data: str) -> List[str]:
        fragments = []
        chunk_size = max(4, len(data) // 5)
        for i in range(0, min(len(data), 50), chunk_size):
            frag_id = hashlib.md5(f"{modality}_{i}_{data[i:i+chunk_size]}".encode()).hexdigest()[:8]
            fragments.append(frag_id)
        return fragments

    def _update_ca3_network(self, index_id: str, place_cells: Set[str],
                            emotional_signature: Dict[str, float]):
        """
        CA3自联想网络：通过部分线索恢复完整记忆
        """
        if index_id not in self.ca3_autoassociative:
            self.ca3_autoassociative[index_id] = []
        self.ca3_autoassociative[index_id].extend(place_cells)

        arousal = sum(emotional_signature.values())
        if arousal > 0.7:
            for other_id in self.indices_by_time[-5:]:
                if other_id != index_id and other_id in self.ca3_autoassociative:
                    overlap = set(self.ca3_autoassociative[index_id]) & set(
                        self.ca3_autoassociative.get(other_id, [])
                    )
                    if overlap:
                        for cell_id in overlap:
                            self.matrix.connect(index_id, cell_id, initial_strength=arousal * 0.3)

    def retrieve_by_cue(self, cue_context: str, emotion_filter: Optional[Dict] = None,
                        time_range: Optional[Tuple[float, float]] = None,
                        top_k: int = 5) -> List[EpisodicIndex]:
        """
        线索依赖检索：上下文线索触发海马体索引查找
        """
        active_place = self._activate_place_cells(cue_context)
        cue_neurons = active_place

        activations = self.matrix.associative_activation(cue_neurons)

        scored_indices: List[Tuple[EpisodicIndex, float]] = []
        for index in self.indices.values():
            score = 0.0

            for modality, fragments in index.sensory_fragments.items():
                for frag in fragments:
                    score += activations.get(frag, 0.0)

            context_similarity = 0.0
            for pc_id in active_place:
                context_similarity += activations.get(index.index_id, 0.0)
            score += context_similarity

            if emotion_filter and index.emotional_signature:
                emo_match = sum(
                    min(index.emotional_signature.get(k, 0), v)
                    for k, v in emotion_filter.items()
                ) / max(len(emotion_filter), 1)
                score += emo_match * 0.5

            if time_range:
                t = index.timestamp
                if t < time_range[0] or t > time_range[1]:
                    continue

            score += index.emotional_signature.get('joy', 0.0) * 0.1 + \
                     index.emotional_signature.get('sadness', 0.0) * 0.05

            if score > 0.01:
                scored_indices.append((index, score))

        scored_indices.sort(key=lambda x: x[1], reverse=True)

        for idx, _ in scored_indices[:top_k]:
            idx.increment_retrieval()

        return [idx for idx, _ in scored_indices[:top_k]]

    def get_recent_episodes(self, count: int = 10) -> List[EpisodicIndex]:
        recent_ids = self.indices_by_time[-count:]
        return [self.indices[idx] for idx in recent_ids if idx in self.indices]

    def generate_swr_replay(self) -> List[str]:
        """
        尖波涟漪(SWR)重放 —— 模拟睡眠中的记忆巩固
        海马体快速重放最近的记忆，向新皮层传输
        """
        self.swr_active = True
        recent = self.indices_by_time[-20:]
        replay_order = recent.copy()
        random.shuffle(replay_order)
        self.swr_active = False
        return replay_order

    def get_unconsolidated_indices(self) -> List[EpisodicIndex]:
        return [idx for idx in self.indices.values() if idx.needs_consolidation]

    def mark_consolidated(self, index_id: str):
        if index_id in self.indices:
            self.indices[index_id].consolidation_level = min(1.0,
                self.indices[index_id].consolidation_level + 0.25)
            self.indices[index_id].hippocampal_binding_strength *= 0.7
            logger.debug(f"海马索引 {index_id} 巩固级别: {self.indices[index_id].consolidation_level:.2f}")

    def get_stats(self) -> Dict:
        return {
            "total_indices": len(self.indices),
            "place_cells": len(self.place_cells),
            "time_cells": len(self.time_cells),
            "ca3_networks": len(self.ca3_autoassociative),
            "swr_active": self.swr_active,
            "temporal_span": len(self.temporal_sequence)
        }
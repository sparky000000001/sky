"""
新皮层 —— 记忆的"永久仓库"

占大脑体积80%，不同分区负责不同类型信息：
- 视觉皮层：存图像、场景
- 听觉皮层：存声音、对话
- 体感皮层：存触觉、身体感受
- 前额叶：存抽象概念、规则
- 颞叶：存语义知识、事实

长期记忆经过系统巩固后，会完全脱离海马体，
永久存储在新皮层的分布式网络中。

关键特性：一个记忆分散存储在多个脑区，即使部分受损也不会完全丢失。
"""
import hashlib
import json
import os
from typing import Dict, List, Optional, Any, Tuple, Set
from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger

from src.memory.synaptic_matrix import SynapticMatrix


@dataclass
class CorticalTrace:
    """皮层记忆痕迹 —— 分布在新皮层中的一段记忆碎片"""
    trace_id: str
    modality: str
    content: str
    embedding_hint: str
    strength: float = 0.5
    created_at: float = field(default_factory=lambda: datetime.now().timestamp())
    last_accessed: float = field(default_factory=lambda: datetime.now().timestamp())
    access_count: int = 0
    emotional_tag: Optional[str] = None
    semantic_category: str = "general"
    degraded: bool = False

    def strengthen(self, amount: float = 0.05):
        self.strength = min(1.0, self.strength + amount)
        self.last_accessed = datetime.now().timestamp()
        self.access_count += 1
        self.degraded = False

    def weaken(self, amount: float = 0.02):
        self.strength = max(0.0, self.strength - amount)
        if self.strength < 0.1:
            self.degraded = True

    def reconstruct(self) -> str:
        """
        记忆重构 —— 不像计算机那样精确回放，
        而是根据当前上下文的'再创作'
        """
        if self.degraded:
            degradation = min(0.8, (1.0 - self.strength))
            if degradation > 0.5:
                return f"{self.content[:max(1, int(len(self.content) * (1 - degradation)))]}..."
            return self.content
        return self.content


class CorticalRegion:
    """皮层区域 —— 专门处理某一类型信息的神经元集群"""

    def __init__(self, name: str, modality: str):
        self.name = name
        self.modality = modality
        self.traces: Dict[str, CorticalTrace] = {}
        self.connection_matrix: Dict[str, Set[str]] = {}

    def store(self, trace: CorticalTrace):
        self.traces[trace.trace_id] = trace

    def retrieve(self, trace_id: str) -> Optional[CorticalTrace]:
        trace = self.traces.get(trace_id)
        if trace:
            trace.strengthen()
        return trace

    def retrieve_by_category(self, category: str) -> List[CorticalTrace]:
        results = [t for t in self.traces.values()
                   if t.semantic_category == category and not t.degraded]
        results.sort(key=lambda t: t.strength, reverse=True)
        return results

    def retrieve_by_emotion(self, emotion_tag: str) -> List[CorticalTrace]:
        results = [t for t in self.traces.values()
                   if t.emotional_tag == emotion_tag and not t.degraded]
        results.sort(key=lambda t: t.strength, reverse=True)
        return results

    def retrieve_strongest(self, count: int = 10) -> List[CorticalTrace]:
        active = [t for t in self.traces.values() if not t.degraded]
        active.sort(key=lambda t: t.strength, reverse=True)
        return active[:count]

    def connect_traces(self, trace_id_1: str, trace_id_2: str):
        if trace_id_1 not in self.connection_matrix:
            self.connection_matrix[trace_id_1] = set()
        if trace_id_2 not in self.connection_matrix:
            self.connection_matrix[trace_id_2] = set()
        self.connection_matrix[trace_id_1].add(trace_id_2)
        self.connection_matrix[trace_id_2].add(trace_id_1)

    def get_connected_traces(self, trace_id: str) -> List[CorticalTrace]:
        connected_ids = self.connection_matrix.get(trace_id, set())
        return [self.traces[tid] for tid in connected_ids if tid in self.traces]

    def prune_weak(self, threshold: float = 0.15):
        to_remove = [tid for tid, t in self.traces.items() if t.strength < threshold]
        for tid in to_remove:
            del self.traces[tid]
            if tid in self.connection_matrix:
                del self.connection_matrix[tid]
        if to_remove:
            logger.debug(f"{self.name}: 剪除 {len(to_remove)} 个弱痕迹")

    def get_stats(self) -> Dict:
        return {
            "name": self.name,
            "modality": self.modality,
            "total_traces": len(self.traces),
            "active_traces": sum(1 for t in self.traces.values() if not t.degraded),
            "avg_strength": sum(t.strength for t in self.traces.values()) / max(1, len(self.traces))
        }


class Neocortex:
    """
    新皮层 —— 分布式长期记忆存储系统

    架构设计对应人脑皮层分区：
    - visual_ctx: 视觉皮层 → 存储视觉描述、场景信息
    - auditory_ctx: 听觉皮层 → 存储对话内容、声音
    - somatosensory_ctx: 体感皮层 → 存储身体感受、情绪体验
    - temporal_ctx: 颞叶 → 存储语义知识、事实、概念
    - prefrontal_ctx: 前额叶 → 存储计划、规则、抽象推理

    分布式存储的优势：
    - 一个概念（如"生日"）可能同时激活多个区域
    - 视觉区存蛋糕画面、听觉区存生日歌、体感区存温暖感受
    - 即使某个区域受损，记忆不会完全消失
    """

    def __init__(self, matrix: SynapticMatrix):
        self.matrix = matrix
        self.regions: Dict[str, CorticalRegion] = {
            'visual': CorticalRegion("视觉皮层", "visual"),
            'auditory': CorticalRegion("听觉皮层", "auditory"),
            'somatosensory': CorticalRegion("体感皮层", "somatosensory"),
            'temporal_semantic': CorticalRegion("颞叶语义区", "semantic"),
            'prefrontal_abstract': CorticalRegion("前额叶抽象区", "abstract"),
        }
        self.semantic_categories: Dict[str, List[str]] = {}
        self.distributed_index: Dict[str, Dict[str, str]] = {}

    def encode_multimodal(self,
                          content: str,
                          modalities: Optional[List[str]] = None,
                          emotional_tag: Optional[str] = None,
                          semantic_category: str = "general") -> Dict[str, str]:
        """
        多模态编码：将一段内容分布式编码到多个皮层区域
        类比：大脑看到一个苹果时，
        - 视觉皮层存"红色圆形"
        - 颞叶存"可以吃的水果"
        - 体感皮层存"咬下去脆脆的"
        """
        if modalities is None:
            modalities = ['temporal_semantic', 'auditory']

        trace_ids: Dict[str, str] = {}
        content_hash = hashlib.md5(content.encode()).hexdigest()

        for modality in modalities:
            region = self.regions.get(modality)
            if not region:
                continue

            trace_id = f"{modality}_{content_hash[:8]}_{len(region.traces)}"

            if modality == 'visual':
                processed = self._process_visual(content)
            elif modality == 'auditory':
                processed = self._process_auditory(content)
            elif modality == 'somatosensory':
                processed = self._process_somatosensory(content)
            elif modality == 'temporal_semantic':
                processed = self._process_semantic(content)
            elif modality == 'prefrontal_abstract':
                processed = self._process_abstract(content)
            else:
                processed = content[:200]

            trace = CorticalTrace(
                trace_id=trace_id,
                modality=modality,
                content=processed,
                embedding_hint=content_hash[:12],
                emotional_tag=emotional_tag,
                semantic_category=semantic_category,
            )

            region.store(trace)
            trace_ids[modality] = trace_id

        if len(trace_ids) > 1:
            trace_id_list = list(trace_ids.values())
            for i in range(len(trace_id_list) - 1):
                mid1 = trace_id_list[i].split('_')[0]
                mid2 = trace_id_list[i + 1].split('_')[0]
                r1 = self.regions.get(mid1)
                if r1:
                    r1.connect_traces(trace_id_list[i], trace_id_list[i + 1])

        semantic_key = f"{semantic_category}_{content_hash[:8]}"
        if semantic_key not in self.semantic_categories:
            self.semantic_categories[semantic_key] = []
        self.semantic_categories[semantic_key].extend(trace_ids.values())

        self.distributed_index[content_hash[:12]] = trace_ids

        return trace_ids

    def _process_visual(self, content: str) -> str:
        visual_keywords = ['看到', '画面', '场景', '颜色', '光线', '外观',
                           'look', 'see', 'scene', 'image', 'picture']
        sentences = content.replace('。', '。|').replace('.', '.|').replace('！', '！|').split('|')
        visual_sentences = [
            s for s in sentences
            if any(kw in s for kw in visual_keywords)
        ]
        if not visual_sentences:
            return f"[视觉印象] {content[:80]}"
        return f"[视觉] {' '.join(visual_sentences[:2])}"

    def _process_auditory(self, content: str) -> str:
        auditory_keywords = ['说', '听', '声音', '告诉', '讲', '聊',
                             'say', 'hear', 'sound', 'tell', 'talk']
        sentences = content.replace('。', '。|').replace('.', '.|').split('|')
        auditory_sentences = [
            s for s in sentences
            if any(kw in s for kw in auditory_keywords)
        ]
        if not auditory_sentences:
            return f"[对话] {content[:80]}"
        return f"[对话] {' '.join(auditory_sentences[:2])}"

    def _process_somatosensory(self, content: str) -> str:
        body_keywords = ['感觉', '感受', '温暖', '冷', '痛', '舒服', '紧张',
                         'feel', 'warm', 'cold', 'pain', 'touch']
        sentences = content.replace('。', '。|').split('|')
        body_sentences = [s for s in sentences if any(kw in s for kw in body_keywords)]
        if not body_sentences:
            return f"[感受] {content[:80]}"
        return f"[感受] {' '.join(body_sentences[:2])}"

    def _process_semantic(self, content: str) -> str:
        facts = []
        sentences = content.replace('。', '。|').split('|')
        for s in sentences:
            s = s.strip()
            if not s:
                continue
            if any(kw in s for kw in ['是', '因为', '所以', '可以', '知道',
                                        '事实', '知识', '了解', '认为']):
                facts.append(s)
        if not facts:
            return f"[知识] {content[:100]}"
        return f"[语义] {' '.join(facts[:3])}"

    def _process_abstract(self, content: str) -> str:
        abstract_keywords = ['计划', '目标', '规则', '原则', '应该', '必须',
                             'plan', 'goal', 'rule', 'should', 'must']
        sentences = content.replace('。', '。|').split('|')
        abstract_sentences = [s for s in sentences if any(kw in s for kw in abstract_keywords)]
        if not abstract_sentences:
            return f"[抽象] {content[:100]}"
        return f"[抽象] {' '.join(abstract_sentences[:3])}"

    def retrieve_distributed(self, content_hint: str,
                             preferred_modalities: Optional[List[str]] = None) -> Dict[str, str]:
        """
        分布式检索：激活多个皮层区域，重组完整记忆
        类比：回忆"上次生日"，视觉皮层激活蛋糕画面，
        听觉皮层激活祝福语，体感皮层激活温暖感受
        """
        if preferred_modalities is None:
            preferred_modalities = ['temporal_semantic', 'auditory', 'somatosensory']

        results: Dict[str, str] = {}

        content_hash = hashlib.md5(content_hint.encode()).hexdigest()[:12]

        trace_ids = self.distributed_index.get(content_hash, {})
        if not trace_ids:
            for modality, tid_map in self.distributed_index.items():
                if content_hash[:6] in modality:
                    trace_ids = tid_map
                    break

        if trace_ids:
            for modality, trace_id in trace_ids.items():
                if modality in preferred_modalities:
                    region = self.regions.get(modality)
                    if region:
                        trace = region.retrieve(trace_id)
                        if trace:
                            results[modality] = trace.reconstruct()
        else:
            for modality in preferred_modalities:
                region = self.regions.get(modality)
                if region:
                    strong_traces = region.retrieve_strongest(3)
                    matching = [t for t in strong_traces
                                if content_hint[:20] in t.content]
                    if matching:
                        results[modality] = matching[0].reconstruct()

        if not results:
            semantic_region = self.regions.get('temporal_semantic')
            if semantic_region:
                all_traces = list(semantic_region.traces.values())
                best_match = None
                best_score = 0.0
                for trace in all_traces:
                    score = self._semantic_similarity(content_hint, trace.content)
                    if score > best_score:
                        best_score = score
                        best_match = trace
                if best_match and best_score > 0.1:
                    results['temporal_semantic'] = best_match.reconstruct()

        return results

    def _semantic_similarity(self, a: str, b: str) -> float:
        words_a = set(a)
        words_b = set(b)
        if not words_a or not words_b:
            return 0.0
        intersection = words_a & words_b
        return len(intersection) / max(len(words_a), len(words_b))

    def retrieve_by_emotion(self, emotion_tag: str, count: int = 5) -> List[str]:
        memories = []
        for region in self.regions.values():
            traces = region.retrieve_by_emotion(emotion_tag)[:count]
            for t in traces:
                memories.append(f"[{region.name}] {t.reconstruct()}")
        return memories

    def retrieve_by_category(self, category: str, count: int = 5) -> List[str]:
        memories = []
        for region in self.regions.values():
            traces = region.retrieve_by_category(category)[:count]
            for t in traces:
                memories.append(f"[{region.name}] {t.reconstruct()}")
        return memories

    def integrate_memories(self, memory_fragments: Dict[str, str]) -> str:
        """
        记忆整合：将分布在不同皮层的记忆碎片整合为完整叙述
        类比：大脑把视觉、听觉、触觉、语义信息组合成一个完整的记忆
        """
        order = ['temporal_semantic', 'auditory', 'visual',
                 'somatosensory', 'prefrontal_abstract']
        parts = []
        for modality in order:
            if modality in memory_fragments:
                parts.append(memory_fragments[modality])
        return " | ".join(parts) if parts else ""

    def weaken_unaccessed(self, days_threshold: float = 7.0):
        now = datetime.now().timestamp()
        for region in self.regions.values():
            for trace in list(region.traces.values()):
                days_since_access = (now - trace.last_accessed) / 86400.0
                if days_since_access > days_threshold:
                    trace.weaken(amount=0.01 * days_since_access)

    def get_stats(self) -> Dict:
        region_stats = {name: region.get_stats() for name, region in self.regions.items()}
        return {
            "regions": region_stats,
            "total_traces": sum(r["total_traces"] for r in region_stats.values()),
            "semantic_categories": len(self.semantic_categories)
        }
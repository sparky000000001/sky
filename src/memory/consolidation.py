"""
记忆巩固引擎 —— 模拟睡眠中的记忆处理

睡眠的关键作用：
- 非快速眼动睡眠(NREM)期间，海马体产生"尖波涟漪"(SWR)
- 重新激活白天的记忆，将其传输到新皮层存储
- 这就是为什么"睡一觉记得更牢"

巩固的两个阶段：
1. 突触巩固：学习后数小时内完成，通过LTP增强突触连接
2. 系统巩固：数天至数年完成，海马体→新皮层转移

睡眠阶段模拟：
- NREM 慢波睡眠：海马体SWR → 向新皮层传输记忆
- REM 快速眼动睡眠：情绪记忆整合、创造性联想
"""
import random
import threading
import time
from typing import Dict, List, Optional, Set, Callable
from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger

from src.memory.hippocampus import Hippocampus
from src.memory.neocortex import Neocortex
from src.memory.amygdala import Amygdala
from src.emotion.emotion_types import EmotionType


@dataclass
class ConsolidationEvent:
    """一次巩固事件 —— 一个记忆从海马向皮层的传输"""
    index_id: str
    emotional_priority: float
    target_regions: List[str]
    result: str = "pending"
    timestamp: float = field(default_factory=lambda: datetime.now().timestamp())


class SleepCycle:
    """睡眠周期模拟"""

    def __init__(self):
        self.is_sleeping: bool = False
        self.sleep_stage: str = "awake"
        self.stage_duration: float = 0.0
        self.nrem_ratio: float = 0.75
        self.rem_ratio: float = 0.25
        self.cycle_count: int = 0

    def start_sleep(self):
        self.is_sleeping = True
        self.sleep_stage = "nrem_slow_wave"
        self.stage_duration = 0.0
        self.cycle_count += 1
        logger.info("进入睡眠状态 — 开始记忆巩固")

    def advance_stage(self, delta: float = 1.0) -> str:
        if not self.is_sleeping:
            return "awake"

        self.stage_duration += delta

        if self.sleep_stage == "nrem_slow_wave":
            if self.stage_duration > 60.0 * self.nrem_ratio:
                self.sleep_stage = "rem"
                self.stage_duration = 0.0
        elif self.sleep_stage == "rem":
            if self.stage_duration > 30.0 * self.rem_ratio:
                self.sleep_stage = "nrem_slow_wave"
                self.stage_duration = 0.0

        return self.sleep_stage

    def wake_up(self):
        self.is_sleeping = False
        self.sleep_stage = "awake"
        self.stage_duration = 0.0
        logger.info("醒来 — 记忆巩固完成一轮")


class ConsolidationEngine:
    """
    记忆巩固引擎 —— 模拟睡眠中的记忆处理过程

    流程：
    1. NREM慢波睡眠 → 海马体产生尖波涟漪(SWR)
    2. SWR → 海马快速重放白天记忆
    3. 重放 → 新皮层对应区域被同步激活
    4. 同步激活 → 皮层内突触连接增强(LTP)
    5. 多轮巩固后 → 记忆完全脱离海马，永久存入新皮层
    6. REM睡眠 → 情绪记忆整合、跨模态创造性联想

    情绪优先级：杏仁核标记的高情绪记忆优先巩固
    """

    def __init__(self, hippocampus: Hippocampus, neocortex: Neocortex,
                 amygdala: Amygdala):
        self.hippocampus = hippocampus
        self.neocortex = neocortex
        self.amygdala = amygdala
        self.sleep_cycle = SleepCycle()
        self.consolidation_events: List[ConsolidationEvent] = []
        self.consolidation_thread: Optional[threading.Thread] = None
        self.running: bool = False
        self.on_consolidation_complete: Optional[Callable] = None

    def consolidate_single(self, index_id: str) -> bool:
        """
        巩固单个情景记忆
        将海马体的索引指向的记忆内容固化到新皮层
        """
        if index_id not in self.hippocampus.indices:
            return False

        ep_idx = self.hippocampus.indices[index_id]

        emotional_priority = self.amygdala.get_consolidation_priority(index_id)
        emotion_boost = self.amygdala.get_memory_emotion_boost(index_id)

        target_regions: List[str] = ['temporal_semantic', 'auditory']
        if emotional_priority > 0.5:
            target_regions.append('somatosensory')
        if emotional_priority > 0.7:
            target_regions.append('visual')

        emo_sig = ep_idx.emotional_signature
        emotional_tag = max(emo_sig, key=emo_sig.get) if emo_sig else None

        content_parts = []
        for modality in target_regions:
            region = self.neocortex.regions.get(modality)
            if not region:
                continue

            relevant_traces = [
                t for t in region.traces.values()
                if t.embedding_hint and not t.degraded
            ]
            for trace in relevant_traces[:3]:
                trace.strengthen(amount=0.03 * emotion_boost * (1 + emotional_priority))

        content_parts_str = " ".join(content_parts) if content_parts else "consolidated_memory"

        trace_ids = self.neocortex.encode_multimodal(
            content=content_parts_str,
            modalities=target_regions,
            emotional_tag=emotional_tag,
            semantic_category="episodic"
        )

        self.hippocampus.mark_consolidated(index_id)

        event = ConsolidationEvent(
            index_id=index_id,
            emotional_priority=emotional_priority,
            target_regions=target_regions,
            result="consolidated"
        )
        self.consolidation_events.append(event)

        logger.debug(f"记忆巩固: {index_id} → 新皮层 ({', '.join(target_regions)})")
        return True

    def run_consolidation_cycle(self):
        """
        运行一轮完整的巩固周期
        模拟一个睡眠周期的记忆处理
        """
        self.sleep_cycle.start_sleep()

        unconsolidated = sorted(
            self.hippocampus.get_unconsolidated_indices(),
            key=lambda idx: self.amygdala.get_consolidation_priority(idx.index_id),
            reverse=True
        )

        for idx in unconsolidated:
            if idx.emotional_signature:
                emotion_type_name = max(idx.emotional_signature,
                                        key=idx.emotional_signature.get)
                try:
                    emo_type = EmotionType(emotion_type_name)
                    priority = idx.emotional_signature[emotion_type_name]
                    self.amygdala.tag_memory(idx.index_id, emo_type, priority)
                except ValueError:
                    pass

        nrem_targets = unconsolidated[:15]
        for idx in nrem_targets:
            self.sleep_cycle.advance_stage(3.0)
            self.consolidate_single(idx.index_id)

        self.sleep_cycle.advance_stage(100.0)

        rem_targets = [idx for idx in unconsolidated
                       if self.amygdala.get_consolidation_priority(idx.index_id) > 0.5]
        for idx in rem_targets[:5]:
            emotional_boost = self.amygdala.get_memory_emotion_boost(idx.index_id)
            if emotional_boost > 5.0:
                self.consolidate_single(idx.index_id)

        self.sleep_cycle.wake_up()

        if self.on_consolidation_complete:
            self.on_consolidation_complete()

        logger.info(f"巩固周期完成: {len(nrem_targets)} NREM + {len(rem_targets)} REM")

    def start_background_consolidation(self, interval_minutes: int = 60):
        """
        启动后台巩固线程
        模拟"睡眠"——在空闲时自动运行巩固
        """
        self.running = True

        def _run():
            while self.running:
                time.sleep(interval_minutes * 60)
                if self.running:
                    self.run_consolidation_cycle()

        self.consolidation_thread = threading.Thread(target=_run, daemon=True)
        self.consolidation_thread.start()
        logger.info(f"后台记忆巩固启动 (间隔: {interval_minutes}分钟)")

    def stop_background_consolidation(self):
        self.running = False
        logger.info("后台记忆巩固停止")

    def get_stats(self) -> Dict:
        return {
            "sleep_stage": self.sleep_cycle.sleep_stage,
            "sleep_cycles": self.sleep_cycle.cycle_count,
            "total_consolidation_events": len(self.consolidation_events),
            "recent_events": len([e for e in self.consolidation_events
                                  if e.result == "consolidated"])
        }
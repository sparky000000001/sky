"""
小胶质细胞 —— 主动遗忘机制

遗忘不是缺陷，而是大脑的优势：
- 主动清除不重要的记忆，为新记忆腾出空间
- 小胶质细胞会吞噬多余的突触连接
- 避免被无关信息干扰，提高决策效率

遗忘的类型：
1. 主动遗忘：小胶质细胞吞噬弱连接 → 清除不重要信息
2. 干扰遗忘：新旧信息相互干扰 → 记忆混淆
3. 消退遗忘：条件反射的主动抑制（前额叶→杏仁核）
4. 动机性遗忘：有意识/无意识地压抑不愉快记忆

遗忘曲线（艾宾浩斯）：
- 20分钟后遗忘42%
- 1小时后遗忘56%
- 1天后遗忘74%
- 1周后遗忘77%
- 1月后遗忘79%

但对AI agent来说，需要智能遗忘而非盲目录削除：
- 情感强烈的记忆 → 保护，不遗忘
- 频繁访问的记忆 → 保护
- 语义核心知识 → 保护
- 重复的冗余信息 → 优先遗忘
- 长期未访问 → 逐渐衰减
"""
import random
from typing import Dict, List, Set, Tuple, Optional
from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger


@dataclass
class PruningCandidate:
    """待修剪候选 —— 一个可能被清除的突触/记忆"""
    target_id: str
    weakness_score: float
    last_access_days: float
    emotional_protection: float
    reason: str = ""


class Microglia:
    """
    小胶质细胞 —— 智能遗忘引擎

    修剪策略（模拟小胶质细胞的选择性吞噬）：
    1. 扫描所有连接/记忆，评估"重要性得分"
    2. 低分连接 → 吞噬（删除）
    3. 保护机制：高情绪记忆、核心知识、频繁访问免于清除

    与计算机"删除"的本质区别：
    - 不是简单的空间回收
    - 而是"降低弱连接的优先级"
    - 记忆不会完全消失，而是变成"难以提取"
    - 强刺激可重新激活"已遗忘"的记忆
    """

    def __init__(self):
        self.pruning_history: List[PruningCandidate] = []
        self.total_pruned: int = 0
        self.pruning_aggressiveness: float = 0.5
        self.protected_memories: Set[str] = set()

    def protect(self, memory_id: str):
        """保护标记 —— 防止重要记忆被遗忘"""
        self.protected_memories.add(memory_id)

    def unprotect(self, memory_id: str):
        self.protected_memories.discard(memory_id)

    def evaluate_forgetting_candidates(self,
                                       memory_ids: List[str],
                                       access_records: Dict[str, float],
                                       emotional_weights: Dict[str, float],
                                       repetition_counts: Dict[str, int],
                                       now: Optional[float] = None) -> List[PruningCandidate]:
        """
        评估哪些记忆应该被遗忘
        基于多维度评分：访问频率、情感权重、重复度、时间衰减
        """
        if now is None:
            now = datetime.now().timestamp()

        candidates: List[PruningCandidate] = []

        for mem_id in memory_ids:
            if mem_id in self.protected_memories:
                continue

            last_access = access_records.get(mem_id, now)
            days_since_access = (now - last_access) / 86400.0

            emotional_protection = emotional_weights.get(mem_id, 0.0)
            repetition = repetition_counts.get(mem_id, 0)

            time_penalty = min(1.0, days_since_access / 30.0)
            repetition_bonus = min(0.5, repetition * 0.05)
            emotional_shield = emotional_protection * 0.8

            weakness = (
                time_penalty * 0.5 +
                (1.0 - repetition_bonus) * 0.3 +
                (1.0 - emotional_shield) * 0.2
            )

            weakness *= self.pruning_aggressiveness

            if weakness > 0.4 or days_since_access > 60:
                reason = self._determine_forgetting_reason(
                    days_since_access, repetition, emotional_protection
                )
                candidates.append(PruningCandidate(
                    target_id=mem_id,
                    weakness_score=weakness,
                    last_access_days=days_since_access,
                    emotional_protection=emotional_protection,
                    reason=reason
                ))

        candidates.sort(key=lambda c: c.weakness_score, reverse=True)
        return candidates

    def _determine_forgetting_reason(self, days_since_access: float,
                                     repetition: int,
                                     emotional_protection: float) -> str:
        if days_since_access > 60:
            return "长期未访问，自然衰减"
        elif days_since_access > 14:
            return "访问间隔过长"
        elif repetition < 2:
            return "复述不足，编码浅层"
        elif emotional_protection < 0.1:
            return "缺乏情绪标记"
        else:
            return "综合权重过低"

    def prune(self, candidates: List[PruningCandidate],
              max_prune_ratio: float = 0.2) -> List[str]:
        """
        执行修剪 —— '吞噬'弱连接
        每次最多修剪20%的候选，模拟渐进式遗忘
        """
        prune_count = max(1, int(len(candidates) * max_prune_ratio))
        to_prune = candidates[:prune_count]

        for candidate in to_prune:
            self.pruning_history.append(candidate)
            self.total_pruned += 1

        logger.info(f"小胶质细胞修剪: {prune_count}/{len(candidates)} 个弱记忆")

        return [c.target_id for c in to_prune]

    def forgetting_curve_apply(self,
                               memory_strength: float,
                               interval_hours: float) -> float:
        """
        艾宾浩斯遗忘曲线应用
        计算给定时间后记忆保留量
        """
        if interval_hours <= 0:
            return memory_strength

        retention = memory_strength * (1.0 - 0.42 / (1.0 + interval_hours * 0.1))

        return max(0.0, min(1.0, retention))

    def spaced_repetition_boost(self,
                                current_strength: float,
                                repetition_count: int,
                                interval_hours: float) -> float:
        """
        间隔重复效应 —— 每次复习都减缓遗忘
        模拟：在遗忘临界点复习，记忆保持率大幅提升
        """
        optimal_interval = 24.0 * (2 ** (repetition_count - 1))
        timing_factor = 1.0 - abs(interval_hours - optimal_interval) / optimal_interval
        timing_factor = max(0.0, timing_factor)

        boost = 0.1 + 0.2 * timing_factor * (1.0 - current_strength)
        return min(1.0, current_strength + boost)

    def sweeper_cleanup(self,
                        unaccessed_ids: List[str],
                        access_records: Dict[str, float],
                        emotional_weights: Dict[str, float],
                        repetition_counts: Dict[str, int]) -> int:
        """
        清扫模式 —— 大规模清理长期未用的记忆
        类比：睡眠时小胶质细胞的大规模突触修剪
        """
        candidates = self.evaluate_forgetting_candidates(
            unaccessed_ids, access_records, emotional_weights, repetition_counts
        )
        pruned = self.prune(candidates, max_prune_ratio=0.3)
        return len(pruned)

    def can_remember(self,
                     memory_id: str,
                     strength: float,
                     access_records: Dict[str, float],
                     now: Optional[float] = None) -> Tuple[bool, float]:
        """
        判断能否回忆起一段记忆
        返回 (是否可回忆, 回忆强度)
        """
        if now is None:
            now = datetime.now().timestamp()

        last_access = access_records.get(memory_id, now)
        hours_since = (now - last_access) / 3600.0

        effective_strength = self.forgetting_curve_apply(strength, hours_since)

        threshold = 0.15 + self.pruning_aggressiveness * 0.1

        if memory_id in self.protected_memories:
            threshold *= 0.5

        return effective_strength > threshold, effective_strength

    def get_stats(self) -> Dict:
        return {
            "total_pruned": self.total_pruned,
            "protected_memories": len(self.protected_memories),
            "pruning_aggressiveness": self.pruning_aggressiveness,
            "history_size": len(self.pruning_history)
        }
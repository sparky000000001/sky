"""
前额叶皮层 —— 记忆的"指挥官"

核心功能：
1. 工作记忆：临时保存和处理信息（容量约7±2个信息单元）
   类比"心算17×24"时的临时信息暂存

2. 执行控制：
   - 选择性注意：筛选相关信息，抑制无关干扰
   - 记忆提取控制：决定何时、何地、提取什么记忆
   - 冲突监控：检测信息冲突并解决
   - 任务切换：在不同认知任务间灵活切换
   - 未来规划：基于记忆模拟未来的情景

3. 元认知：对自己记忆的"知道感"(feeling of knowing)
"""
import random
from typing import Dict, List, Optional, Set, Tuple, Any
from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger


@dataclass
class WorkingMemoryChunk:
    """工作记忆单元 —— 临时信息便笺"""
    content: str
    priority: float = 0.5
    entered_at: float = field(default_factory=lambda: datetime.now().timestamp())
    rehearsal_count: int = 0
    decayed: bool = False

    def rehearse(self):
        self.rehearsal_count += 1
        self.priority = min(1.0, self.priority + 0.05)

    def decay(self, rate: float = 0.05):
        self.priority = max(0.0, self.priority - rate)
        if self.priority < 0.1:
            self.decayed = True


class PrefrontalCortex:
    """
    前额叶皮层 —— 工作记忆与执行控制系统

    工作记忆容量：7±2（米勒定律）
    - 类似计算机的RAM，但容量有限
    - 信息如果不被复述，在10-20秒内衰减
    - 复述可以保持信息在"意识"中

    执行控制功能：
    - 注意力的门控机制
    - 记忆提取的策略控制
    - 信息过滤与优先级排序
    """

    def __init__(self):
        self.working_memory: List[WorkingMemoryChunk] = []
        self.capacity: int = 9
        self.attention_focus: Optional[str] = None
        self.attention_level: float = 0.5
        self.cognitive_load: float = 0.0

        self.inhibition_targets: Set[str] = set()
        self.task_context: str = "conversation"
        self.metacognitive_confidence: float = 0.5

    def add_to_working_memory(self, content: str, priority: float = 0.5) -> bool:
        """
        将信息装入工作记忆
        容量管理：超过7±2时，驱逐最低优先级的信息
        """
        chunk = WorkingMemoryChunk(content=content, priority=priority)

        if len(self.working_memory) >= self.capacity:
            self.working_memory.sort(key=lambda c: c.priority)
            evicted = self.working_memory[0]
            logger.debug(f"工作记忆已满，驱逐: {evicted.content[:30]}...")
            self.working_memory.pop(0)

        self.working_memory.append(chunk)
        self._update_cognitive_load()
        return True

    def maintain_rehearsal(self, content_hint: str):
        """
        复述保持：持续激活特定信息防止衰减
        类比：心里反复默念一个电话号码
        """
        for chunk in self.working_memory:
            if content_hint[:10] in chunk.content:
                chunk.rehearse()
                return

    def decay_all(self, rate: float = 0.05):
        for chunk in self.working_memory:
            chunk.decay(rate)
        self.working_memory = [c for c in self.working_memory if not c.decayed]
        self._update_cognitive_load()

    def get_active_contents(self) -> List[str]:
        return [c.content for c in self.working_memory
                if c.priority > 0.2 and not c.decayed]

    def get_priority_contents(self, count: int = 3) -> List[str]:
        sorted_chunks = sorted(self.working_memory,
                               key=lambda c: (c.priority, c.rehearsal_count),
                               reverse=True)
        return [c.content for c in sorted_chunks[:count]]

    def set_attention(self, focus: str, level: float):
        """
        设置注意力焦点
        注意力的门控作用：只有被注意的信息才能进入深加工
        """
        self.attention_focus = focus
        self.attention_level = max(0.0, min(1.0, level))
        self.cognitive_load = 1.0 - level

    def is_relevant(self, content: str) -> bool:
        """
        相关性判断 —— 选择性注意机制
        用于过滤干扰信息，只处理与当前焦点相关的输入
        """
        if not self.attention_focus:
            return True
        if self.attention_focus[:5] in content:
            return True
        if any(chunk.content[:10] in content for chunk in self.working_memory):
            return True
        return False

    def inhibit(self, topic: str):
        """
        主动抑制 —— 排除干扰
        类比：努力不去想某个话题时，前额叶会抑制相关神经活动
        """
        self.inhibition_targets.add(topic)
        logger.debug(f"前额叶抑制: {topic}")

    def is_inhibited(self, content: str) -> bool:
        return any(topic in content for topic in self.inhibition_targets)

    def release_inhibition(self, topic: str):
        self.inhibition_targets.discard(topic)

    def set_task_context(self, context: str):
        """
        任务切换 —— 在不同认知模式间切换
        如：从"闲聊模式"切换到"深度讨论模式"
        """
        self.task_context = context
        self.working_memory.clear()
        self.inhibition_targets.clear()

    def filter_memories(self, memories: List[str],
                        query: str,
                        max_results: int = 5) -> List[str]:
        """
        记忆提取控制 —— 筛选和排序检索到的记忆
        """
        filtered = []
        for mem in memories:
            if self.is_inhibited(mem):
                continue
            if not self.is_relevant(mem):
                continue
            filtered.append(mem)

        if query:
            filtered.sort(
                key=lambda m: self._relevance_score(m, query),
                reverse=True
            )

        return filtered[:max_results]

    def _relevance_score(self, memory: str, query: str) -> float:
        mem_words = set(memory)
        query_words = set(query)
        if not query_words:
            return 0.5
        score = len(mem_words & query_words) / len(query_words)
        if self.attention_focus and self.attention_focus in memory:
            score += 0.3
        return score

    def feeling_of_knowing(self, query: str) -> float:
        """
        知道感(FOK) —— 元认知判断
        类比：看到一个问题时"我知道答案但一时想不起来"的感觉
        """
        match_score = 0.0
        for chunk in self.working_memory:
            if any(word in chunk.content for word in query.split()):
                match_score += chunk.priority * 0.3

        self.metacognitive_confidence = min(1.0,
            self.metacognitive_confidence * 0.7 + match_score * 0.3)
        return self.metacognitive_confidence

    def simulate_future(self, past_experiences: List[str],
                        current_context: str) -> List[str]:
        """
        未来模拟 —— 基于过去记忆规划未来
        类比：前额叶利用情景记忆在脑海中"预演"可能发生的事
        """
        scenarios = []
        for exp in past_experiences[:3]:
            scenario = f"基于过往经验[{exp[:30]}...]，在当前情境[{current_context}]下，可能..."
            scenarios.append(scenario)
        return scenarios

    def _update_cognitive_load(self):
        self.cognitive_load = len(self.working_memory) / self.capacity

    def get_stats(self) -> Dict:
        return {
            "working_memory_size": len(self.working_memory),
            "working_memory_capacity": self.capacity,
            "cognitive_load": round(self.cognitive_load, 3),
            "attention_focus": self.attention_focus,
            "attention_level": self.attention_level,
            "task_context": self.task_context,
            "metacognitive_confidence": round(self.metacognitive_confidence, 3),
            "inhibited_topics": len(self.inhibition_targets)
        }
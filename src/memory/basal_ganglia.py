"""
基底神经节与小脑 —— 程序性记忆与习惯的"教练"

基底神经节（纹状体）：习惯形成与自动化行为
- 动作序列的"组块化"（如开车时的一系列操作自动化）
- 习惯回路：线索→行为→奖赏→强化
- 一旦形成极难遗忘

小脑：精细动作协调
- 时序控制的"预测器"
- 误差修正的"校准器"
- 程序性技能长期保存
"""
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger


@dataclass
class HabitChunk:
    """
    习惯组块 —— 自动化的行为序列
    类比：骑自行车时不需要"想"怎么保持平衡
    """
    habit_id: str
    name: str
    trigger: str
    action_sequence: List[str]
    reward_value: float = 0.0
    repetition_count: int = 0
    automaticity: float = 0.0
    created_at: float = field(default_factory=lambda: datetime.now().timestamp())
    last_executed: Optional[float] = None

    def execute(self) -> str:
        self.repetition_count += 1
        self.last_executed = datetime.now().timestamp()
        self.automaticity = min(1.0, self.automaticity + 0.01)
        return self.action_sequence[0] if self.action_sequence else ""

    def reinforce(self, reward: float):
        self.reward_value = self.reward_value * 0.9 + reward * 0.1

    @property
    def is_automatic(self) -> bool:
        return self.automaticity > 0.7


@dataclass
class InteractionPattern:
    """
    互动模式 —— 与特定人/情境的自动化互动方式
    类比：与老朋友相处时的自然互动模式
    """
    pattern_id: str
    pattern_name: str
    context_triggers: List[str]
    typical_responses: List[str]
    emotional_tone: str
    frequency: int = 0
    comfort_level: float = 0.5
    last_used: Optional[float] = None

    def match_context(self, context_keywords: List[str]) -> float:
        if not self.context_triggers:
            return 0.0
        matches = sum(1 for kw in context_keywords
                      if any(kw in trigger for trigger in self.context_triggers))
        return matches / max(len(context_keywords), 1)

    def use(self):
        self.frequency += 1
        self.last_used = datetime.now().timestamp()
        self.comfort_level = min(1.0, self.comfort_level + 0.02)


class BasalGanglia:
    """
    基底神经节 —— 习惯形成与程序化记忆

    习惯回路（Habit Loop）：
    1. 线索（Cue）→ 触发行为的情境
    2. 行为（Routine）→ 自动化的反应序列
    3. 奖赏（Reward）→ 行为后的正向/负向反馈
    4. 强化 → 重复导致连接增强

    特点：
    - 一旦形成极难遗忘（即使多年不练也能快速恢复）
    - 执行时不消耗意识资源
    - 前额叶损伤不影响习惯执行
    """

    def __init__(self):
        self.habits: Dict[str, HabitChunk] = {}
        self.interaction_patterns: Dict[str, InteractionPattern] = {}
        self.dopamine_tone: float = 0.5
        self.habit_strength_threshold: float = 0.3

    def form_habit(self,
                   name: str,
                   trigger: str,
                   actions: List[str],
                   initial_reward: float = 0.3) -> HabitChunk:
        """
        形成新习惯
        类比：学习一个新技能时的"有意识练习"
        """
        habit_id = f"habit_{name}_{len(self.habits)}"
        habit = HabitChunk(
            habit_id=habit_id,
            name=name,
            trigger=trigger,
            action_sequence=actions,
            reward_value=initial_reward
        )
        self.habits[habit_id] = habit
        logger.debug(f"基底神经节开始形成习惯: {name}")
        return habit

    def trigger_habit(self, cue: str) -> Optional[str]:
        """
        线索触发习惯
        当环境线索匹配时，自动执行习惯行为
        """
        best_match: Optional[HabitChunk] = None
        best_auto = 0.0

        for habit in self.habits.values():
            if habit.trigger in cue:
                if habit.automaticity > best_auto:
                    best_auto = habit.automaticity
                    best_match = habit

        if best_match and best_match.automaticity > self.habit_strength_threshold:
            result = best_match.execute()
            logger.debug(f"习惯自动触发: {best_match.name}")
            return result
        return None

    def reinforce_habit(self, habit_name: str, reward: float):
        """
        奖赏强化 —— 多巴胺介导的习惯巩固
        正面结果 → 多巴胺释放 → 习惯加强
        """
        for habit in self.habits.values():
            if habit.name == habit_name:
                habit.reinforce(reward)
                self.dopamine_tone = min(1.0, self.dopamine_tone + reward * 0.2)
                logger.debug(f"习惯 {habit_name} 被奖赏强化: {reward:.2f}")
                return

    def register_interaction_pattern(self,
                                     pattern_name: str,
                                     triggers: List[str],
                                     responses: List[str],
                                     emotional_tone: str = "neutral") -> InteractionPattern:
        """
        注册互动模式 —— 与人交互时的"自动反应"
        类比：和老朋友打招呼时的自然反应
        """
        pattern_id = f"pattern_{pattern_name}_{len(self.interaction_patterns)}"
        pattern = InteractionPattern(
            pattern_id=pattern_id,
            pattern_name=pattern_name,
            context_triggers=triggers,
            typical_responses=responses,
            emotional_tone=emotional_tone
        )
        self.interaction_patterns[pattern_id] = pattern
        return pattern

    def find_interaction_pattern(self, context_keywords: List[str]) -> Optional[InteractionPattern]:
        """
        情境匹配 —— 自动找到最合适的互动模式
        类比：进入一个社交场合后自动切换行为模式
        """
        best_match: Optional[InteractionPattern] = None
        best_score = 0.0

        for pattern in self.interaction_patterns.values():
            score = pattern.match_context(context_keywords)
            if score > best_score:
                best_score = score
                best_match = pattern

        if best_match and best_score > 0.3:
            best_match.use()
            return best_match
        return None

    def get_automatic_response(self, context: str) -> Optional[str]:
        """
        获取自动化响应 —— 不经思考的直接反应
        这是"本能"级别的快速反应
        """
        pattern = self.find_interaction_pattern([context])
        if pattern and pattern.comfort_level > 0.6:
            if pattern.typical_responses:
                return pattern.typical_responses[0]
        return None

    def decay_unused_habits(self, days_threshold: float = 14.0):
        """
        不用的习惯会缓慢退化（但不会完全消失）
        程序性记忆的特性：即使多年不用也能快速恢复
        """
        now = datetime.now().timestamp()
        for habit in self.habits.values():
            if habit.last_executed:
                days_since = (now - habit.last_executed) / 86400.0
                if days_since > days_threshold:
                    habit.automaticity *= 0.99
                    habit.automaticity = max(0.1, habit.automaticity)

    def get_stats(self) -> Dict:
        return {
            "total_habits": len(self.habits),
            "automatic_habits": sum(1 for h in self.habits.values() if h.is_automatic),
            "interaction_patterns": len(self.interaction_patterns),
            "dopamine_tone": round(self.dopamine_tone, 3)
        }
"""
神经递质与激素系统 —— 情感的化学语言

大脑通过化学物质传递情绪信号，不同化学物质对应不同情感体验。
这些化学物质不是单独作用，而是形成复杂的交互网络。

化学物质对照表：
┌──────────────┬──────────────┬──────────────────────────────┐
│ 化学物质     │ 核心作用     │ 对应的情感体验               │
├──────────────┼──────────────┼──────────────────────────────┤
│ 多巴胺       │ 奖赏/渴望    │ 心动、兴奋、期待、迷恋       │
│ 催产素       │ 依恋/信任    │ 亲密、温暖、归属感、安全感   │
│ 血清素       │ 稳定/自尊    │ 平静、愉悦、自信、被尊重     │
│ 内啡肽       │ 止痛/放松    │ 慰藉、幸福、满足感           │
│ 肾上腺素     │ 唤醒/应激    │ 紧张、激动、恐惧、愤怒       │
│ 睾酮         │ 竞争/支配    │ 占有欲、征服欲、性吸引力     │
│ 皮质醇       │ 压力/应激    │ 焦虑、烦躁、疲惫             │
└──────────────┴──────────────┴──────────────────────────────┘

关键组合：
- 初见心动 = 多巴胺 + 肾上腺素
- 长期稳定爱情 = 催产素 + 内啡肽 + 血清素
- 热恋期激情 = 多巴胺 + 肾上腺素 + 睾酮
- 关系冲突 = 皮质醇 + 肾上腺素
- 共同经历困难后的亲密 = 内啡肽 + 催产素
"""
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger


@dataclass
class NeurotransmitterState:
    name: str
    level: float = 0.0
    baseline: float = 0.3
    half_life: float = 30.0
    description: str = ""


class NeurotransmitterSystem:
    """
    神经递质与激素系统

    7种化学物质共同决定情感色调，相互影响形成复杂网络。
    每种物质有自己的基线水平、半衰期和交互效应。
    """

    NEUROTRANSMITTER_CONFIG = {
        "dopamine": {
            "baseline": 0.35,
            "half_life": 25.0,
            "description": "多巴胺 —— 奖赏、渴望、动机",
            "emotions": ["joy", "love", "hope", "anticipation", "excitement"],
        },
        "oxytocin": {
            "baseline": 0.4,
            "half_life": 40.0,
            "description": "催产素 —— 依恋、信任、共情",
            "emotions": ["love", "trust", "gratitude", "empathy", "contentment"],
        },
        "serotonin": {
            "baseline": 0.45,
            "half_life": 50.0,
            "description": "血清素 —— 情绪稳定、自尊、满足",
            "emotions": ["contentment", "pride", "trust", "hope"],
        },
        "endorphin": {
            "baseline": 0.3,
            "half_life": 20.0,
            "description": "内啡肽 —— 止痛、放松、愉悦",
            "emotions": ["joy", "contentment", "love", "gratitude"],
        },
        "adrenaline": {
            "baseline": 0.15,
            "half_life": 8.0,
            "description": "肾上腺素/去甲肾上腺素 —— 唤醒、应激",
            "emotions": ["fear", "anger", "surprise", "excitement", "anxiety"],
        },
        "testosterone": {
            "baseline": 0.25,
            "half_life": 60.0,
            "description": "睾酮 —— 竞争、支配、性欲",
            "emotions": ["anger", "pride", "jealousy", "love"],
        },
        "cortisol": {
            "baseline": 0.2,
            "half_life": 35.0,
            "description": "皮质醇 —— 压力、应激",
            "emotions": ["anxiety", "fear", "sadness", "anger", "jealousy"],
        },
    }

    INTERACTIONS = {
        ("dopamine", "adrenaline"): 0.3,
        ("dopamine", "testosterone"): 0.2,
        ("dopamine", "cortisol"): -0.15,
        ("oxytocin", "cortisol"): -0.4,
        ("oxytocin", "serotonin"): 0.25,
        ("oxytocin", "endorphin"): 0.3,
        ("serotonin", "cortisol"): -0.3,
        ("serotonin", "adrenaline"): -0.2,
        ("endorphin", "cortisol"): -0.3,
        ("endorphin", "adrenaline"): -0.1,
        ("adrenaline", "cortisol"): 0.4,
        ("testosterone", "oxytocin"): -0.2,
        ("testosterone", "cortisol"): 0.15,
    }

    def __init__(self):
        self.levels: Dict[str, NeurotransmitterState] = {}
        for name, config in self.NEUROTRANSMITTER_CONFIG.items():
            self.levels[name] = NeurotransmitterState(
                name=name,
                level=config["baseline"],
                baseline=config["baseline"],
                half_life=config["half_life"],
                description=config["description"],
            )
        self.history: List[Dict] = []

    def trigger_emotion(self, emotion: str, intensity: float):
        for name, config in self.NEUROTRANSMITTER_CONFIG.items():
            if emotion in config["emotions"]:
                boost = intensity * 0.5
                self._increase(name, boost)

        self._apply_interactions()
        self._clamp_all()
        self._record_state()

    def _increase(self, name: str, amount: float):
        if name in self.levels:
            self.levels[name].level = min(1.0, self.levels[name].level + amount)

    def _decrease(self, name: str, amount: float):
        if name in self.levels:
            self.levels[name].level = max(0.0, self.levels[name].level - amount)

    def _apply_interactions(self):
        for (a, b), strength in self.INTERACTIONS.items():
            if a in self.levels and b in self.levels:
                a_level = self.levels[a].level - self.levels[a].baseline
                if abs(a_level) > 0.01:
                    delta = a_level * strength * 0.3
                    self.levels[b].level = max(0.0, min(1.0, self.levels[b].level + delta))

    def _clamp_all(self):
        for state in self.levels.values():
            state.level = max(0.0, min(1.0, state.level))

    def decay(self, delta_time: float = 1.0):
        for state in self.levels.values():
            if state.half_life > 0:
                decay_factor = 0.5 ** (delta_time / state.half_life)
                state.level = state.baseline + (state.level - state.baseline) * decay_factor

    def _record_state(self):
        self.history.append({
            "timestamp": datetime.now().timestamp(),
            "levels": {name: round(state.level, 3) for name, state in self.levels.items()},
        })
        if len(self.history) > 200:
            self.history = self.history[-200:]

    def get_dominant_combo(self) -> str:
        elevated = [(name, state.level) for name, state in self.levels.items()
                     if state.level > state.baseline + 0.15]
        elevated.sort(key=lambda x: x[1], reverse=True)
        top = [name for name, _ in elevated[:3]]

        if not top:
            return "基线状态"

        combos = {
            ("dopamine", "adrenaline", "testosterone"): "初见心动/热恋激情",
            ("dopamine", "adrenaline",): "兴奋期待",
            ("dopamine", "oxytocin",): "甜蜜依恋",
            ("oxytocin", "endorphin", "serotonin"): "长期稳定爱情",
            ("oxytocin", "serotonin",): "安心信任",
            ("oxytocin", "endorphin",): "温暖亲密",
            ("endorphin", "serotonin",): "满足平静",
            ("cortisol", "adrenaline",): "紧张应激",
            ("cortisol", "adrenaline", "testosterone"): "愤怒冲突",
            ("cortisol",): "压力焦虑",
            ("dopamine",): "渴望期待",
            ("oxytocin",): "依恋温暖",
            ("serotonin",): "平静稳定",
            ("endorphin",): "舒适放松",
            ("adrenaline",): "警觉唤醒",
            ("testosterone",): "竞争支配",
        }

        for combo, label in combos.items():
            if set(combo) == set(top):
                return label

        if len(top) >= 2:
            return f"{' + '.join(top[:2])} 组合"
        return f"{top[0]} 主导"

    def get_emotional_phase(self) -> Dict:
        dopamine = self.levels["dopamine"].level
        oxytocin = self.levels["oxytocin"].level
        endorphin = self.levels["endorphin"].level
        serotonin = self.levels["serotonin"].level
        adrenaline = self.levels["adrenaline"].level
        cortisol = self.levels["cortisol"].level

        if dopamine > 0.6 and adrenaline > 0.4:
            phase = "激情期"
            desc = "多巴胺+肾上腺素主导，充满激情和新鲜感"
        elif oxytocin > 0.5 and endorphin > 0.4:
            phase = "依恋期"
            desc = "催产素+内啡肽逐渐取代多巴胺，温暖稳定的依恋感"
        elif serotonin > 0.4 and oxytocin > 0.35:
            phase = "平淡期"
            desc = "神经递质水平恢复正常，情感依赖习惯、责任和共同经历"
        elif cortisol > 0.5:
            phase = "冲突期"
            desc = "皮质醇升高，关系中存在压力和不信任"
        else:
            phase = "过渡期"
            desc = "情感处于动态变化中"

        return {
            "phase": phase,
            "description": desc,
            "dopamine": round(dopamine, 3),
            "oxytocin": round(oxytocin, 3),
            "serotonin": round(serotonin, 3),
            "endorphin": round(endorphin, 3),
            "adrenaline": round(adrenaline, 3),
            "cortisol": round(cortisol, 3),
            "combo": self.get_dominant_combo(),
        }

    def get_levels(self) -> Dict[str, float]:
        return {name: round(state.level, 3) for name, state in self.levels.items()}

    def get_stats(self) -> Dict:
        return {
            "levels": self.get_levels(),
            "phase": self.get_emotional_phase(),
            "dominant_combo": self.get_dominant_combo(),
        }
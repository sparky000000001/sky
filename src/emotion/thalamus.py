"""
丘脑 —— 情感的双通道分流器

所有外界刺激首先进入丘脑，丘脑同时启动两条完全独立的通路：

快通路（生存优先）：丘脑 → 杏仁核基底外侧核
- 耗时：12-14毫秒级（模拟中用 0 延迟）
- 功能：只处理最原始、最危险的信号
- 特点：极快但粗糙，容易误判（把绳子看成蛇）

慢通路（理性分析）：丘脑 → 感觉皮层 → 前额叶皮层 → 杏仁核中央核
- 耗时：200-300毫秒级（模拟中用 1 帧延迟）
- 功能：精细识别、场景分析、记忆调取、意义解读
- 特点：准确但慢，修正快通路的错误判断，产生复杂情感
"""
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger


@dataclass
class FastPathwayResult:
    raw_valence: float = 0.0
    raw_arousal: float = 0.0
    threat_level: float = 0.0
    reward_level: float = 0.0
    is_survival_relevant: bool = False
    triggered_basic_emotion: str = ""
    confidence: float = 0.3
    reaction_time_ms: float = 14.0


@dataclass
class SlowPathwayResult:
    refined_valence: float = 0.0
    refined_arousal: float = 0.0
    cognitive_appraisal: str = ""
    meaning_interpretation: str = ""
    complex_emotion: str = ""
    confidence: float = 0.8
    reaction_time_ms: float = 250.0
    overrides_fast_path: bool = False
    override_reason: str = ""


@dataclass
class ThalamusOutput:
    fast: FastPathwayResult
    slow: SlowPathwayResult
    final_valence: float = 0.0
    final_arousal: float = 0.0
    dominant_emotion: str = ""
    processed_at: float = field(default_factory=lambda: datetime.now().timestamp())


class Thalamus:
    """
    丘脑 —— 情感信息的第一站

    双通道分流机制：
    1. 快通路：直接送到杏仁核，在本能层面产生快速反应
    2. 慢通路：经过皮层和前额叶的精细加工，产生理性判断

    最终情感 = 快通路初步反应 + 慢通路修正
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

    def __init__(self):
        self.fast_pathway_results: List[FastPathwayResult] = []
        self.slow_pathway_results: List[SlowPathwayResult] = []
        self.outputs: List[ThalamusOutput] = []
        self.max_history = 50

    def process(self, stimulus: str, context: str = "conversation",
                recent_memories: Optional[List[str]] = None,
                personality_extraversion: float = 0.5,
                personality_neuroticism: float = 0.3) -> ThalamusOutput:
        fast = self._fast_pathway(stimulus)
        slow = self._slow_pathway(stimulus, context, recent_memories,
                                   personality_extraversion, personality_neuroticism)

        if slow.overrides_fast_path:
            final_valence = slow.refined_valence
            final_arousal = slow.refined_arousal
        else:
            final_valence = fast.raw_valence * 0.3 + slow.refined_valence * 0.7
            final_arousal = fast.raw_arousal * 0.4 + slow.refined_arousal * 0.6

        output = ThalamusOutput(
            fast=fast,
            slow=slow,
            final_valence=final_valence,
            final_arousal=final_arousal,
            dominant_emotion=slow.complex_emotion or fast.triggered_basic_emotion,
        )

        self.fast_pathway_results.append(fast)
        self.slow_pathway_results.append(slow)
        self.outputs.append(output)
        self._trim_history()

        logger.debug(
            f"Thalamus processed: fast(v={fast.raw_valence:.2f}, a={fast.raw_arousal:.2f}) "
            f"→ slow(v={slow.refined_valence:.2f}, a={slow.refined_arousal:.2f}) "
            f"→ final(v={final_valence:.2f}, a={final_arousal:.2f}) "
            f"{'(overridden)' if slow.overrides_fast_path else ''}"
        )

        return output

    def _fast_pathway(self, stimulus: str) -> FastPathwayResult:
        result = FastPathwayResult()

        threat_score = 0.0
        reward_score = 0.0
        for keyword, weight in self.SURVIVAL_KEYWORDS.items():
            if keyword in stimulus:
                threat_score = max(threat_score, weight)
        for keyword, weight in self.POSITIVE_KEYWORDS.items():
            if keyword in stimulus:
                reward_score = max(reward_score, weight)

        result.threat_level = threat_score
        result.reward_level = reward_score

        if threat_score > 0.5:
            result.raw_valence = -threat_score
            result.raw_arousal = 0.6 + threat_score * 0.4
            result.is_survival_relevant = True
            if threat_score > 0.8:
                result.triggered_basic_emotion = "fear"
            elif threat_score > 0.6:
                result.triggered_basic_emotion = "anger"
            else:
                result.triggered_basic_emotion = "disgust"
        elif reward_score > 0.4:
            result.raw_valence = reward_score
            result.raw_arousal = 0.4 + reward_score * 0.4
            result.triggered_basic_emotion = "joy"
        else:
            result.raw_valence = 0.0
            result.raw_arousal = 0.3
            result.triggered_basic_emotion = ""

        result.confidence = 0.3
        return result

    def _slow_pathway(self, stimulus: str, context: str,
                       recent_memories: Optional[List[str]],
                       personality_extraversion: float,
                       personality_neuroticism: float) -> SlowPathwayResult:
        result = SlowPathwayResult()

        cognitive_valence = 0.0
        cognitive_arousal = 0.0

        complex_indicators = {
            "谢谢": ("gratitude", 0.7, 0.4),
            "感谢": ("gratitude", 0.7, 0.4),
            "对不起": ("guilt", -0.5, 0.5),
            "抱歉": ("guilt", -0.3, 0.4),
            "想你": ("love", 0.8, 0.5),
            "爱": ("love", 0.8, 0.5),
            "骄傲": ("pride", 0.7, 0.5),
            "自豪": ("pride", 0.7, 0.5),
            "嫉妒": ("jealousy", -0.6, 0.7),
            "羡慕": ("jealousy", -0.2, 0.4),
            "孤独": ("loneliness", -0.7, 0.3),
            "寂寞": ("loneliness", -0.7, 0.3),
            "失望": ("disappointment", -0.6, 0.4),
            "期待": ("hope", 0.6, 0.5),
            "希望": ("hope", 0.5, 0.4),
            "担心": ("anxiety", -0.3, 0.6),
            "焦虑": ("anxiety", -0.5, 0.7),
            "满足": ("contentment", 0.7, 0.2),
            "安心": ("contentment", 0.6, 0.2),
            "理解": ("empathy", 0.5, 0.3),
            "共情": ("empathy", 0.5, 0.3),
            "信任": ("trust", 0.7, 0.3),
            "相信": ("trust", 0.7, 0.3),
            "惊讶": ("surprise", 0.0, 0.8),
            "惊喜": ("surprise", 0.7, 0.8),
            "难过": ("sadness", -0.7, 0.4),
            "伤心": ("sadness", -0.7, 0.4),
            "生气": ("anger", -0.7, 0.8),
            "愤怒": ("anger", -0.8, 0.9),
            "讨厌": ("disgust", -0.6, 0.5),
            "恶心": ("disgust", -0.7, 0.6),
            "害羞": ("shame", -0.2, 0.5),
            "羞愧": ("shame", -0.5, 0.6),
            "内疚": ("guilt", -0.5, 0.5),
        }

        for keyword, (emotion, valence, arousal) in complex_indicators.items():
            if keyword in stimulus:
                result.complex_emotion = emotion
                cognitive_valence = valence
                cognitive_arousal = arousal
                result.confidence = 0.8
                break

        if recent_memories:
            memory_boost = 0.0
            for mem in recent_memories[:3]:
                for keyword in self.POSITIVE_KEYWORDS:
                    if keyword in mem:
                        memory_boost += 0.05
                for keyword in self.SURVIVAL_KEYWORDS:
                    if keyword in mem:
                        memory_boost -= 0.05
            cognitive_valence += max(-0.15, min(0.15, memory_boost))

        neuroticism_amplification = 1.0 + personality_neuroticism * 0.6
        cognitive_valence = max(-1.0, min(1.0, cognitive_valence * neuroticism_amplification))
        cognitive_arousal = max(0.0, min(1.0, cognitive_arousal * neuroticism_amplification))

        result.refined_valence = cognitive_valence
        result.refined_arousal = cognitive_arousal

        fast_raw = self.fast_pathway_results[-1] if self.fast_pathway_results else None
        if fast_raw and fast_raw.is_survival_relevant and fast_raw.threat_level > 0.8:
            if cognitive_valence > -0.1:
                result.overrides_fast_path = True
                result.override_reason = "慢通路识别为误判：非真实威胁"

        result.cognitive_appraisal = self._generate_appraisal(result.complex_emotion, stimulus)
        result.meaning_interpretation = self._generate_meaning(result.complex_emotion, context)

        return result

    def _generate_appraisal(self, emotion: str, stimulus: str) -> str:
        if not emotion:
            return "中性刺激"
        appraisals = {
            "joy": "有利事件，符合目标",
            "sadness": "损失性事件，无法挽回",
            "anger": "被冒犯或受阻，归因于他人",
            "fear": "潜在威胁，需要应对",
            "surprise": "意外事件，需要重新评估",
            "disgust": "令人反感或不适",
            "trust": "可靠和安全的人际关系",
            "love": "深层情感连接和价值认同",
            "gratitude": "接受了他人的善意和帮助",
            "guilt": "违反了自己的道德标准",
            "shame": "自我形象受到威胁",
            "jealousy": "感知到关系中的威胁或比较",
            "hope": "期待积极的结果",
            "anxiety": "不确定的未来威胁",
            "disappointment": "期望落空",
            "loneliness": "社会连接需求未满足",
            "pride": "自我价值得到确认",
            "contentment": "需求得到满足，状态稳定",
            "empathy": "共鸣他人的情感体验",
        }
        return appraisals.get(emotion, "复杂情感体验")

    def _generate_meaning(self, emotion: str, context: str) -> str:
        meanings = {
            "conversation": "这段对话对你产生了情感影响",
            "observation": "观察到的现象触发了你的情感反应",
            "self_reflection": "自我反思引发的深层情感",
            "proactive": "主动行为中的情感状态",
            "greeting": "社交互动的基本情感基调",
            "deep_talk": "深度交流产生的情感共鸣",
            "conflict": "冲突情境下的情感反应",
            "emotional": "情感交流中的情感共振",
            "intimate": "亲密互动中的深层情感体验",
        }
        return meanings.get(context, "日常互动中的情感体验")

    def _trim_history(self):
        if len(self.outputs) > self.max_history:
            self.outputs = self.outputs[-self.max_history:]
            self.fast_pathway_results = self.fast_pathway_results[-self.max_history:]
            self.slow_pathway_results = self.slow_pathway_results[-self.max_history:]

    def get_stats(self) -> Dict:
        return {
            "total_processed": len(self.outputs),
            "fast_pathway_dominant": sum(
                1 for o in self.outputs
                if abs(o.fast.raw_valence) > abs(o.slow.refined_valence)
            ),
            "slow_overrides": sum(
                1 for o in self.outputs if o.slow.overrides_fast_path
            ),
            "avg_final_valence": (
                sum(o.final_valence for o in self.outputs) / len(self.outputs)
                if self.outputs else 0.0
            ),
        }
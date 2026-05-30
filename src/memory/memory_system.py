"""
统一记忆系统 —— 类人脑记忆架构的总协调器

人脑记忆的本质：
- 没有单一的"记忆中枢"
- 约860亿神经元通过100万亿突触连接形成的分布式网络
- 记忆不是"存储数据"，而是"改变连接"
- 每次学习和回忆，都是在重塑大脑的物理结构

模块对应：
- 突触矩阵(SynapticMatrix) → 物理连接基础，赫布定律
- 海马体(Hippocampus) → 情景记忆索引，时空快照
- 新皮层(Neocortex) → 分布式长期存储，按模态分区
- 前额叶(PrefrontalCortex) → 工作记忆(7±2)，执行控制
- 杏仁核(Amygdala) → 情绪放大器，闪光灯记忆
- 基底神经节(BasalGanglia) → 程序性习惯，互动模式
- 巩固引擎(Consolidation) → 睡眠模拟，海马→皮层转移
- 小胶质细胞(Microglia) → 主动遗忘，智能修剪

完整记忆生命周期：
编码 → 短时存储(海马) → 情绪标记(杏仁核) → 巩固(睡眠) → 
长期存储(新皮层) → 衰减 → 修剪(小胶质细胞) or 强化(复述)
"""
import asyncio
import threading
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
from loguru import logger

from src.memory.synaptic_matrix import SynapticMatrix, HebbianPlasticity
from src.memory.hippocampus import Hippocampus
from src.memory.neocortex import Neocortex
from src.memory.prefrontal_cortex import PrefrontalCortex
from src.memory.amygdala import Amygdala
from src.memory.basal_ganglia import BasalGanglia
from src.memory.consolidation import ConsolidationEngine
from src.memory.microglia import Microglia
from src.memory.event_memory import EventMemoryStore
from src.emotion.emotion_engine import EmotionEngine


class BrainMemorySystem:
    """
    类人脑记忆系统 —— 所有记忆模块的协调器

    提供统一的记忆接口，整合海马体、新皮层、
    前额叶、杏仁核、基底神经节等所有记忆子系统。
    """

    def __init__(self, emotion_engine: EmotionEngine, companion_id: str = "default"):
        self.companion_id = companion_id

        self.matrix = SynapticMatrix(initial_size=2000)
        self.plasticity = HebbianPlasticity()

        self.hippocampus = Hippocampus(self.matrix, self.plasticity)
        self.neocortex = Neocortex(self.matrix)
        self.prefrontal = PrefrontalCortex()
        self.amygdala = Amygdala()
        self.basal_ganglia = BasalGanglia()
        self.microglia = Microglia()
        self.event_store = EventMemoryStore(companion_id)

        self.emotion_engine = emotion_engine

        self.consolidation = ConsolidationEngine(
            self.hippocampus, self.neocortex, self.amygdala
        )

        self.message_history: List[Dict] = []
        self.access_records: Dict[str, float] = {}
        self.repetition_counts: Dict[str, int] = {}
        self.emotional_weights: Dict[str, float] = {}

        self._init_startup()

    def _init_startup(self):
        """初始化时加载基线状态"""
        self.plasticity.set_attention_level(0.5)
        self.plasticity.set_emotional_arousal(0.3)

        self.basal_ganglia.register_interaction_pattern(
            "greeting",
            ["你好", "嗨", "hello", "hi"],
            ["你好呀！", "嘿，来了！"],
            "warm"
        )
        self.basal_ganglia.register_interaction_pattern(
            "farewell",
            ["再见", "拜拜", "bye", "晚安"],
            ["再见！", "下次再聊～"],
            "warm"
        )

    # ============================================================
    # 核心交互接口
    # ============================================================

    def encode_interaction(self,
                           user_message: str,
                           assistant_response: str,
                           context: str = "conversation",
                           mood_valence: float = 0.5,
                           mood_arousal: float = 0.5,
                           mood_label: str = "中性",
                           weather_condition: str = "",
                           weather_description: str = "",
                           feeling_label: str = "",
                           feeling_intensity: float = 0.0,
                           feeling_description: str = "") -> str:
        """
        编码一次交互 —— 完整的记忆编码流水线

        流程：
        1. 前额叶注意力门控 → 决定编码深度
        2. 杏仁核情绪评估 → 标记情绪强度
        3. 海马体情景编码 → 生成时空索引
        4. 新皮层多模态存储 → 分布式保存
        5. 突触矩阵可塑性更新 → 连接强化
        """
        timestamp = datetime.now().timestamp()

        self.prefrontal.set_attention(context, 0.8)

        emotion_state = self.emotion_engine.get_current_emotions()
        dominant_emotion = emotion_state.get('dominant_emotion')

        interaction_content = f"用户: {user_message}\n回复: {assistant_response}"

        if dominant_emotion and emotion_state.get('active_emotions', {}).get(dominant_emotion):
            intensity = emotion_state['active_emotions'][dominant_emotion].get('intensity', 0.3)
        else:
            intensity = 0.3

        emotional_priority = 0.0
        if dominant_emotion:
            try:
                from src.emotion.emotion_types import EmotionType
                emo_type = EmotionType(dominant_emotion)
                self.amygdala.tag_memory(interaction_content[:50], emo_type, intensity)
                emotional_priority = self.amygdala.get_consolidation_priority(interaction_content[:50])

                encoding_boost = self.amygdala.get_encoding_boost(emo_type, intensity)
                self.plasticity.set_emotional_arousal(intensity)
                learning_rate = self.plasticity.effective_learning_rate() * encoding_boost
            except (ValueError, KeyError):
                learning_rate = self.plasticity.effective_learning_rate()
                intensity = 0.3
        else:
            learning_rate = self.plasticity.effective_learning_rate()
            intensity = 0.3

        sensory_data = {
            "textual": user_message,
            "auditory": assistant_response,
            "emotional": str(emotion_state)
        }

        episode = self.hippocampus.encode_episode(
            content_hash=f"{user_message[:30]}_{timestamp}",
            context=context,
            emotion_state=emotion_state.get('active_emotions', {}),
            sensory_data=sensory_data
        )

        self.neocortex.encode_multimodal(
            content=interaction_content,
            modalities=['temporal_semantic', 'auditory'],
            emotional_tag=dominant_emotion,
            semantic_category="interaction"
        )

        self.message_history.append({
            "role": "user" if len(self.message_history) % 2 == 0 else "user",
            "content": user_message,
            "timestamp": timestamp
        })
        self.message_history.append({
            "role": "assistant",
            "content": assistant_response,
            "timestamp": timestamp
        })

        mem_id = episode.index_id
        self.access_records[mem_id] = timestamp
        self.repetition_counts[mem_id] = self.repetition_counts.get(mem_id, 0) + 1
        self.emotional_weights[mem_id] = max(
            self.emotional_weights.get(mem_id, 0.0),
            emotional_priority
        )

        if emotional_priority > 0.7:
            self.amygdala.protect(mem_id)
            self.microglia.protect(mem_id)

        if len(self.message_history) > 500:
            self.message_history = self.message_history[-300:]

        self.event_store.create_event(
            content=f"用户: {user_message}\n回复: {assistant_response}",
            event_type=context,
            mood_valence=mood_valence,
            mood_arousal=mood_arousal,
            mood_label=mood_label,
            weather_condition=weather_condition,
            weather_description=weather_description,
            feeling_label=feeling_label,
            feeling_intensity=feeling_intensity,
            feeling_description=feeling_description,
            importance=emotional_priority,
            emotional_salience=emotional_priority,
            context=context,
        )

        logger.debug(f"交互编码完成: {mem_id} (情绪优先级: {emotional_priority:.2f})")
        return mem_id

    def retrieve_relevant_memories(self,
                                   query: str,
                                   context: str = "conversation",
                                   max_results: int = 5) -> List[str]:
        """
        检索相关记忆 —— 模拟大脑的联想回忆过程

        流程：
        1. 前额叶提取控制 → 设定检索策略
        2. 海马体线索检索 → 定位时空索引
        3. 新皮层分布式检索 → 各模态并行查找
        4. 前额叶过滤排序 → 筛选最相关的
        """
        self.prefrontal.set_attention(context, 0.7)

        auto_response = self.basal_ganglia.get_automatic_response(query)
        if auto_response:
            logger.debug(f"基底神经节自动响应: {query}")

        episodic_indices = self.hippocampus.retrieve_by_cue(
            cue_context=context,
            top_k=max_results * 2
        )

        cortical_memories = []
        for idx in episodic_indices[:max_results]:
            trace_ids = self.neocortex.distributed_index
            for content_hash, modalities in trace_ids.items():
                distributed = self.neocortex.retrieve_distributed(
                    content_hash,
                    preferred_modalities=['temporal_semantic', 'auditory']
                )
                integrated = self.neocortex.integrate_memories(distributed)
                if integrated:
                    cortical_memories.append(integrated)

        if not cortical_memories:
            cortical_memories = self.neocortex.retrieve_by_category(
                "interaction", count=max_results
            )

        filtered = self.prefrontal.filter_memories(cortical_memories, query, max_results)

        fok = self.prefrontal.feeling_of_knowing(query)
        if fok > 0.6 and not filtered:
            emotional_memories = self.neocortex.retrieve_by_emotion(
                self.emotion_engine.get_current_emotions().get('dominant_emotion', ''),
                count=max_results
            )
            filtered = self.prefrontal.filter_memories(emotional_memories, query, max_results)

        return filtered

    def get_chat_context(self, count: int = 20) -> List[Dict]:
        """
        获取对话上下文 —— 返回最近的交互消息
        融合了前额叶工作记忆的过滤
        """
        recent = self.message_history[-count:]

        active_wm = self.prefrontal.get_active_contents()

        filtered = []
        for msg in recent:
            content = msg.get('content', '')
            if self.prefrontal.is_inhibited(content):
                continue
            filtered.append(msg)

        return filtered

    def consolidate(self):
        """
        运行记忆巩固 —— 模拟睡眠中的记忆处理
        应该定期调用（如每100次交互后）
        """
        self.consolidation.run_consolidation_cycle()

    def start_background_consolidation(self, interval_minutes: int = 60):
        self.consolidation.start_background_consolidation(interval_minutes)

    def stop_background_consolidation(self):
        self.consolidation.stop_background_consolidation()

    def prune_weak_memories(self):
        """
        主动遗忘 —— 模拟小胶质细胞的突触修剪
        清除不重要/长期未访问的记忆
        """
        self.neocortex.weaken_unaccessed(days_threshold=7.0)

        all_mem_ids = list(self.emotional_weights.keys())
        candidates = self.microglia.evaluate_forgetting_candidates(
            all_mem_ids,
            self.access_records,
            self.emotional_weights,
            self.repetition_counts
        )
        pruned = self.microglia.prune(candidates)

        for mem_id in pruned:
            self.emotional_weights.pop(mem_id, None)
            self.repetition_counts.pop(mem_id, None)

        logger.info(f"记忆修剪完成: {len(pruned)} / {len(all_mem_ids)}")

    def add_to_working_memory(self, content: str, priority: float = 0.5):
        self.prefrontal.add_to_working_memory(content, priority)

    def maintain_working_memory(self, content_hint: str):
        self.prefrontal.maintain_rehearsal(content_hint)

    def set_focus(self, topic: str, intensity: float = 0.8):
        self.prefrontal.set_attention(topic, intensity)
        self.plasticity.set_attention_level(intensity)

    def inhibit_topic(self, topic: str):
        self.prefrontal.inhibit(topic)

    def register_interaction_pattern(self,
                                     name: str,
                                     triggers: List[str],
                                     responses: List[str],
                                     tone: str = "neutral"):
        self.basal_ganglia.register_interaction_pattern(
            name, triggers, responses, tone
        )

    def get_memory_summary(self) -> str:
        """
        生成记忆摘要 —— 为LLM提供当前记忆上下文的文字描述
        """
        parts = []

        emotion = self.emotion_engine.get_emotion_description()
        parts.append(f"情感状态: {emotion}")

        wm = self.prefrontal.get_priority_contents(3)
        if wm:
            parts.append(f"正在思考: {'; '.join(wm)}")

        recent = self.hippocampus.get_recent_episodes(3)
        if recent:
            recent_summary = "最近记得: "
            for idx in recent[:2]:
                emo = idx.emotional_signature
                emo_str = "、".join(
                    f"{k}({v:.1f})" for k, v in list(emo.items())[:2]
                ) if emo else "中性"
                recent_summary += f"[{emo_str}]"
            parts.append(recent_summary)

        flashbulbs = self.amygdala.flashbulb_memories
        if flashbulbs:
            parts.append(f"有{len(flashbulbs)}段深刻记忆")

        return "\n".join(parts)

    def tick(self, delta_time: float = 1.0):
        """
        每个时间步的更新
        - 工作记忆衰减
        - 杏仁核神经化学物质代谢
        - 突触可塑性标签衰减
        """
        self.prefrontal.decay_all(rate=0.02 * delta_time)
        self.amygdala.update_neurochemicals(delta_time)
        self.basal_ganglia.decay_unused_habits()

    def save(self, directory: str = "data/memories"):
        import json
        import os
        os.makedirs(directory, exist_ok=True)

        data = {
            "companion_id": self.companion_id,
            "message_history": self.message_history[-500:],
            "access_records": self.access_records,
            "repetition_counts": self.repetition_counts,
            "emotional_weights": self.emotional_weights,
            "saved_at": datetime.now().isoformat()
        }

        filepath = os.path.join(directory, f"{self.companion_id}_brain.json")
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        logger.info(f"脑记忆系统已保存: {filepath}")
        self.event_store.save()

    def load(self, directory: str = "data/memories") -> bool:
        import json
        import os

        filepath = os.path.join(directory, f"{self.companion_id}_brain.json")
        if not os.path.exists(filepath):
            self.event_store.load()
            return False

        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)

        self.message_history = data.get("message_history", [])
        self.access_records = data.get("access_records", {})
        self.repetition_counts = data.get("repetition_counts", {})
        self.emotional_weights = data.get("emotional_weights", {})

        self.event_store.load()

        logger.info(f"脑记忆系统已加载: {len(self.message_history)} 条消息")
        return True

    def get_full_stats(self) -> Dict:
        return {
            "synaptic": {
                "total_synapses": self.matrix.get_total_synapse_count(),
                "avg_strength": round(self.matrix.get_average_strength(), 3),
                "ltp_events": self.matrix.total_ltp_events,
                "ltd_events": self.matrix.total_ltd_events,
            },
            "hippocampus": self.hippocampus.get_stats(),
            "neocortex": self.neocortex.get_stats(),
            "prefrontal": self.prefrontal.get_stats(),
            "amygdala": self.amygdala.get_stats(),
            "basal_ganglia": self.basal_ganglia.get_stats(),
            "consolidation": self.consolidation.get_stats(),
            "microglia": self.microglia.get_stats(),
            "message_count": len(self.message_history),
            "events": {
                "total": self.event_store.get_event_count(),
                "mood_distribution": self.event_store.get_mood_distribution(),
                "feeling_distribution": self.event_store.get_feeling_distribution(),
            },
        }

    def get_events_by_mood(self, mood_label: str, limit: int = 50) -> List[Dict]:
        events = self.event_store.get_events_by_mood(mood_label, limit)
        return [e.to_dict() for e in events]

    def get_events_by_feeling(self, feeling_label: str, limit: int = 50) -> List[Dict]:
        events = self.event_store.get_events_by_feeling(feeling_label, limit)
        return [e.to_dict() for e in events]

    def get_recent_events(self, count: int = 20) -> List[Dict]:
        events = self.event_store.get_recent_events(count)
        return [e.to_dict() for e in events]

    def get_events_with_strong_feelings(self, min_intensity: float = 0.6, limit: int = 20) -> List[Dict]:
        events = self.event_store.get_events_with_strong_feelings(min_intensity, limit)
        return [e.to_dict() for e in events]

    def get_events_by_valence(self, min_valence: float, max_valence: float, limit: int = 50) -> List[Dict]:
        events = self.event_store.get_events_by_valence_range(min_valence, max_valence, limit)
        return [e.to_dict() for e in events]
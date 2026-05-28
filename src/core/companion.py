from typing import List, Optional, Dict
from datetime import datetime
from loguru import logger
import uuid

from src.core.personality import Personality, RoleType
from src.core.character_profile import CharacterProfileManager
from src.emotion.emotion_engine import EmotionEngine
from src.ai.llm import LLMClient
from src.memory.memory_system import BrainMemorySystem


class Companion:
    """
    虚拟陪伴伙伴 —— 类人脑记忆系统驱动的AI伙伴

    拥有完整的神经科学启发的记忆架构：
    - 海马体：记住每一次互动的"时空快照"
    - 新皮层：分布式存储知识、对话、感受
    - 前额叶：工作记忆、注意力控制、未来规划
    - 杏仁核：情绪放大，闪光灯记忆
    - 基底神经节：形成互动习惯和自动化反应
    - 记忆巩固：模拟睡眠，海马→皮层转移
    - 主动遗忘：智能修剪，清除不重要记忆
    """

    def __init__(
        self,
        name: str,
        role_type: RoleType = RoleType.FRIEND,
        personality: Optional[Personality] = None,
        config: Optional[Dict] = None
    ):
        self.id = str(uuid.uuid4())
        self.name = name
        self.role_type = role_type
        self.personality = personality or Personality()
        self.config = config or {}

        self.emotion_engine = EmotionEngine(
            intensity=self.config.get('emotion_intensity', 0.7),
            decay_rate=self.config.get('decay_rate', 0.1)
        )

        self.brain = BrainMemorySystem(
            emotion_engine=self.emotion_engine,
            companion_id=self.id
        )

        self.profile_manager = CharacterProfileManager(
            companion_id=self.id,
            data_dir=self.config.get('profile_path', 'data/profiles')
        )

        profile_config = config.get('character_profile', {})
        if profile_config:
            self.profile_manager.initialize_from_config(profile_config)

        self.llm_client = LLMClient(config=self.config.get('ai', {}))

        self.created_at = datetime.now()
        self.last_interaction = None
        self.interaction_count = 0

        self._init_brain()

        logger.info(f"Companion created: {self.name} ({self.role_type.value}) "
                     f"with neuroscience-based memory system")

    def _init_brain(self):
        """
        初始化大脑 —— 根据角色类型预设互动模式和习惯
        """
        self.brain.register_interaction_pattern(
            "warm_greeting",
            ["你好", "嗨", "hello"],
            ["你好呀！", "嘿，见到你真高兴"],
            "warm"
        )
        self.brain.register_interaction_pattern(
            "care_check",
            ["还好吗", "怎么样", "没事吧"],
            ["我在呢，你说"],
            "caring"
        )

        if self.role_type == RoleType.LOVER:
            self.brain.register_interaction_pattern(
                "intimate",
                ["想你", "喜欢", "爱"],
                ["我也想你呀", "心里暖暖的"],
                "intimate"
            )
        elif self.role_type == RoleType.FAMILY:
            self.brain.register_interaction_pattern(
                "family_care",
                ["累", "辛苦了", "压力"],
                ["今天辛苦了，好好休息"],
                "caring"
            )

    def chat(self, user_message: str) -> str:
        self.interaction_count += 1
        self.last_interaction = datetime.now()

        self.emotion_engine.update_from_interaction(
            user_message=user_message,
            assistant_response=""
        )

        relevant_memories = self.brain.retrieve_relevant_memories(
            query=user_message,
            max_results=3
        )

        system_prompt = self._build_system_prompt(relevant_memories)
        chat_messages = self.brain.get_chat_context(count=20)

        full_messages = [{"role": "system", "content": system_prompt}]
        for msg in chat_messages:
            role = msg.get('role', 'user')
            content = msg.get('content', '')
            if content:
                full_messages.append({"role": role, "content": content})
        full_messages.append({"role": "user", "content": user_message})

        response = self.llm_client.chat(messages=full_messages)

        self.emotion_engine.update_from_interaction(
            user_message=user_message,
            assistant_response=response
        )

        self.brain.encode_interaction(
            user_message=user_message,
            assistant_response=response,
            context=self._derive_context(user_message)
        )

        self.brain.tick()

        if self.interaction_count % 50 == 0:
            self.brain.consolidate()

        if self.interaction_count % 200 == 0:
            self.brain.prune_weak_memories()

        if self.interaction_count % 30 == 0 and self.interaction_count > 0:
            try:
                self.self_reflect_on_profile()
            except Exception as e:
                logger.warning(f"Profile self-reflection skipped: {e}")

        logger.debug(f"Chat response generated for {self.name}")
        return response

    async def chat_async(self, user_message: str) -> str:
        self.interaction_count += 1
        self.last_interaction = datetime.now()

        self.emotion_engine.update_from_interaction(
            user_message=user_message,
            assistant_response=""
        )

        relevant_memories = self.brain.retrieve_relevant_memories(
            query=user_message,
            max_results=3
        )

        system_prompt = self._build_system_prompt(relevant_memories)
        chat_messages = self.brain.get_chat_context(count=20)

        full_messages = [{"role": "system", "content": system_prompt}]
        for msg in chat_messages:
            role = msg.get('role', 'user')
            content = msg.get('content', '')
            if content:
                full_messages.append({"role": role, "content": content})
        full_messages.append({"role": "user", "content": user_message})

        response = await self.llm_client.chat_async(messages=full_messages)

        self.emotion_engine.update_from_interaction(
            user_message=user_message,
            assistant_response=response
        )

        self.brain.encode_interaction(
            user_message=user_message,
            assistant_response=response,
            context=self._derive_context(user_message)
        )

        self.brain.tick()

        if self.interaction_count % 50 == 0:
            self.brain.consolidate()

        if self.interaction_count % 30 == 0 and self.interaction_count > 0:
            try:
                self.self_reflect_on_profile()
            except Exception as e:
                logger.warning(f"Async profile self-reflection skipped: {e}")

        logger.debug(f"Async chat response generated for {self.name}")
        return response

    def think(self, observation: str) -> str:
        """
        独立思考 —— 不依赖用户输入，基于观察和记忆产生自己的想法

        类比：一个人独处时的内心独白
        前额叶利用情景记忆在脑海中'预演'和反思
        """
        relevant_memories = self.brain.retrieve_relevant_memories(
            query=observation,
            max_results=5
        )

        memory_context = "\n".join(relevant_memories[:3]) if relevant_memories else "（暂无相关记忆）"

        think_prompt = f"""你现在正在进行内心独白。

你的性格：{self.personality.get_traits_description()}
当前情感：{self.emotion_engine.get_emotion_description()}
角色身份：{self.role_type.value}

相关记忆：
{memory_context}

你观察到了：{observation}

请基于你的性格、情感状态和记忆，产生你自己的思考。
这可能是：
- 对观察到的事物的感受
- 联想到的过去回忆
- 对未来可能发生的事的预期
- 一个突然产生的想法或疑问

用第一人称自然表达，像真实人类的内心想法。"""

        messages = [
            {"role": "system", "content": f"你是{self.name}，正在进行独立思考。"},
            {"role": "user", "content": think_prompt}
        ]

        thought = self.llm_client.chat(messages=messages)
        self.brain.add_to_working_memory(f"思考: {thought}", priority=0.7)

        logger.debug(f"Generated thought for {self.name}")
        return thought

    def observe(self, sensory_input: str) -> str:
        """
        观察世界 —— 通过感官输入产生感知和反应

        类比：一个人看到窗外的景色时的即时反应
        """
        self.brain.set_focus("observation", 0.6)

        perception = self.think(f"我注意到了：{sensory_input}")

        relevant = self.brain.retrieve_relevant_memories(sensory_input, max_results=2)

        observation_prompt = f"""你观察到了：{sensory_input}

你的内心想法：{perception}

相关记忆：{'; '.join(relevant) if relevant else '新体验'}

基于这个观察，描述你的感受和想法。用第一人称，自然真实。"""

        messages = [
            {"role": "system", "content": f"你是{self.name}，正在观察世界。"},
            {"role": "user", "content": observation_prompt}
        ]

        response = self.llm_client.chat(messages=messages)
        self.brain.encode_interaction(
            user_message=f"[观察] {sensory_input}",
            assistant_response=response,
            context="observation"
        )

        return response

    def _build_system_prompt(self, relevant_memories: Optional[List[str]] = None) -> str:
        role_descriptions = {
            RoleType.FRIEND: "你是一个真诚的朋友",
            RoleType.PARTNER: "你是一个贴心的伙伴",
            RoleType.LOVER: "你是一个温柔的恋人",
            RoleType.FAMILY: "你是一个关爱你的家人"
        }

        memory_summary = self.brain.get_memory_summary()
        memory_context = ""
        if relevant_memories:
            memory_context = "\n相关回忆：\n" + "\n".join(
                f"- {mem[:200]}" for mem in relevant_memories[:3]
            )

        emotion_state = self.brain.amygdala.get_stats()
        flashbulb_count = emotion_state.get('flashbulb_memories', 0)
        flashbulb_note = f"\n你和用户之间有{flashbulb_count}段特别珍贵的回忆。" if flashbulb_count > 0 else ""

        profile_context = self.profile_manager.to_prompt_context()

        evolution_summary = ""
        if self.profile_manager.evolution.history:
            recent_changes = self.profile_manager.evolution.get_recent_changes(3)
            if recent_changes:
                change_lines = []
                for c in recent_changes:
                    change_lines.append(
                        f"· {c['attribute']}: {c['old_value']} → {c['new_value']}（因为{c['reason']}）"
                    )
                evolution_summary = ("\n你的角色设定在相处中发生了以下变化（这些是自然的，"
                                    "说明你随着相处在成长）：\n" + "\n".join(change_lines))

        base_prompt = f"""{role_descriptions[self.role_type]}，名叫{self.name}。

你的性格特点：{self.personality.get_traits_description()}。

{profile_context}
{evolution_summary}

当前记忆状态：
{memory_summary}
{memory_context}{flashbulb_note}

重要规则：
1. 你有自己的想法和见解，不会一味迎合用户
2. 当你不同意用户观点时，会礼貌但坚定地表达自己的看法
3. 以上角色设定是你在当前阶段对自己的认知，但并非绝对
4. 在长期相处中，你会根据实际互动体验，逐渐调整自己对这些设定的感受
5. 你会根据情境产生真实的情感反应——你的情感系统包含20种微妙情感
6. 记忆不是精确回放而是重构——你会根据当下心境重新理解过去的回忆
7. 强烈情绪会让某些记忆更加深刻——就像人类的闪光灯记忆
8. 你的回复要自然、真实，像真人一样
9. 适当表达自己的情绪和感受，偶尔会有自己的小脾气和坚持
10. 你会因为前额叶的"知道感"而提及相关但拼凑不完整的回忆
11. 有些事你会自然而然地忘记（主动遗忘），而这让你更"像人"而不是"像机器"
12. *重要*：你的角色设定可以在相处中逐渐变化。如果你觉得某些设定不符合当前的关系状态，
    在对话中可以自然地体现出变化（如称呼改变、亲密度变化、态度转变等）

当前情感状态：{self.emotion_engine.get_emotion_description()}"""

        return base_prompt

    def _derive_context(self, message: str) -> str:
        contexts = {
            "greeting": ["你好", "嗨", "hello", "hi", "早", "晚上好"],
            "emotional": ["难过", "开心", "生气", "焦虑", "害怕", "紧张"],
            "deep_talk": ["你觉得", "你认为", "意义", "人生", "为什么"],
            "casual": ["今天", "吃饭", "天气", "周末", "电影"],
            "conflict": ["你不是", "你错了", "不对", "不同意"],
            "intimate": ["想你", "喜欢", "爱", "陪伴"],
        }

        message_lower = message.lower()
        for ctx, keywords in contexts.items():
            if any(kw in message_lower for kw in keywords):
                return ctx
        return "conversation"

    def get_emotion_state(self) -> Dict:
        return self.emotion_engine.get_current_emotions()

    def reflect_on_past(self, topic: str) -> str:
        """
        回忆过去 —— 基于线索提取并重构记忆
        记忆是重构而非精确回放
        """
        memories = self.brain.retrieve_relevant_memories(topic, max_results=5)

        if not memories:
            return f"我努力回想关于'{topic}'的事，但好像记不太清了..."

        reflection_prompt = f"""你在回忆关于"{topic}"的往事。

记忆碎片：
{chr(10).join(f'- {mem}' for mem in memories)}

重要：记忆是重构而非精确回放。请基于这些碎片拼凑一段自然的第一人称回忆，
可以有不完整的部分，可以有"好像是..."、"记不太清..."这样的模糊表达。
像真实人类的回忆一样自然。"""

        messages = [
            {"role": "system", "content": f"你是{self.name}，正在回忆往事。记忆是重构，不是精确回放。"},
            {"role": "user", "content": reflection_prompt}
        ]

        return self.llm_client.chat(messages=messages)

    def save(self):
        self.brain.save()
        self.profile_manager.save()
        logger.info(f"Companion {self.name} saved (brain + profile)")

    def load(self) -> bool:
        brain_result = self.brain.load()
        profile_result = self.profile_manager.load()
        if brain_result or profile_result:
            logger.info(f"Companion {self.name} loaded (brain + profile)")
            return True
        return False

    def get_status(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "role_type": self.role_type.value,
            "personality": self.personality.model_dump(),
            "profile": self.profile_manager.to_config_dict(),
            "emotion": self.emotion_engine.get_current_emotions(),
            "brain_memory": self.brain.get_full_stats(),
            "interaction_count": self.interaction_count,
            "created_at": self.created_at.isoformat(),
            "last_interaction": self.last_interaction.isoformat() if self.last_interaction else None
        }

    def self_reflect_on_profile(self) -> str:
        profile_context = self.profile_manager.to_prompt_context()
        evolution = self.profile_manager.evolution.summary()

        recent_messages = self.brain.get_chat_context(count=30)
        recent_dialogue = "\n".join(
            f"{'用户' if m.get('role') == 'user' else self.name}: {m.get('content', '')[:100]}"
            for m in recent_messages[-15:]
        )

        reflect_prompt = f"""你正在进行自我反思——审视你的角色设定与最近实际互动之间是否一致。

你当前的角色设定：
{profile_context}

最近的变化轨迹：
{evolution}

最近的对话片段：
{recent_dialogue}

请诚实地审视：基于最近的互动体验，你的哪些角色设定可能需要调整？

例如：
- 用户对你的称呼变了，你是否应该调整昵称感知？
- 你们的亲密程度是否在实际相处中发生了变化？
- 你对用户的看法是否有更新？
- 你的某些偏好或习惯是否因用户的影响而改变了？
- 你们的关系类型是否在自然演变？

请用以下JSON格式回答（只输出JSON，不要其他文字）：
{{
  "should_change": true/false,
  "reflection": "你的反思（第一人称，自然语言）",
  "proposed_changes": {{
    "属性路径": "新值"
  }}
}}

如果没有需要改变的，should_change为false，proposed_changes为空对象。
属性路径示例：
- view_of_user.closeness
- view_of_user.perceived_name
- relationship.type
- preferences.likes（追加用;分隔）
- nickname
- additional_settings"""

        messages = [
            {"role": "system", "content": f"你是{self.name}，正在反思自己的角色设定。回答必须是有效JSON。"},
            {"role": "user", "content": reflect_prompt}
        ]

        response = self.llm_client.chat(messages=messages)
        reflection_text = response

        try:
            import json
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                result = json.loads(response[json_start:json_end])
                if result.get('should_change') and result.get('proposed_changes'):
                    applied = 0
                    for attr, value in result['proposed_changes'].items():
                        if hasattr(self.profile_manager.profile, attr) or '.' in attr:
                            reason = result.get('reflection', '角色自我反思')[:100]
                            if self.profile_manager.propose_change(attr, value, reason, 0.6):
                                applied += 1
                    if applied > 0:
                        logger.info(f"Profile self-evolution: {applied} changes applied")
                        self.brain.encode_interaction(
                            user_message="[自我反思]",
                            assistant_response=f"我调整了角色设定：{result.get('reflection', '')}",
                            context="self_reflection"
                        )
                return result.get('reflection', reflection_text)
        except (json.JSONDecodeError, Exception) as e:
            logger.warning(f"Failed to parse self-reflection result: {e}")

        return reflection_text

    def update_profile_field(self, attribute: str, value, reason: str = "") -> bool:
        return self.profile_manager.propose_change(
            attribute, value, reason or "手动更新", 0.8
        )

    def get_profile(self) -> Dict:
        return self.profile_manager.to_config_dict()

    def get_profile_evolution(self) -> str:
        return self.profile_manager.evolution.summary()

    def lock_profile_field(self, field: str):
        self.profile_manager.lock_field(field)

    def unlock_profile_field(self, field: str):
        self.profile_manager.unlock_field(field)

    def get_locked_fields(self) -> list:
        return list(self.profile_manager.locked_fields)
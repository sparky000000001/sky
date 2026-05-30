from typing import List, Optional, Dict
from datetime import datetime
from loguru import logger
import uuid
import random

from src.core.personality import Personality, RoleType
from src.core.character_profile import CharacterProfileManager
from src.emotion.emotion_engine import EmotionEngine
from src.emotion.emotion_types import AttachmentStyle
from src.emotion.mood_engine import MoodEngine
from src.ai.llm import LLMClient
from src.memory.memory_system import BrainMemorySystem
from src.services.weather_service import WeatherService, WeatherData
from src.services.tts_service import TTSService, SubtitleManager
from src.services.stt_service import STTService
from src.services.wechat_service import WeChatService, WeChatMessage, MessageType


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
            decay_rate=self.config.get('decay_rate', 0.1),
            personality_neuroticism=self.personality.neuroticism,
            personality_extraversion=self.personality.extraversion,
            attachment_style=AttachmentStyle(
                self.config.get('attachment_style', 'secure')
            ),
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

        self.mood_engine = MoodEngine(
            personality_extraversion=self.personality.extraversion
        )
        self.weather_service = WeatherService(
            cache_ttl=self.config.get('weather_cache_ttl', 600)
        )
        self._weather_data: Optional[WeatherData] = None

        self.tts_service = TTSService(config=self.config)
        self.stt_service = STTService(config=self.config)
        self.wechat_service = WeChatService(config=self.config)
        self.wechat_service.attach_companion(self)
        self.wechat_service.attach_tts(self.tts_service)
        self.wechat_service.attach_stt(self.stt_service)

        self._init_character_voice()
        self._init_subtitle_from_config()

        self.created_at = datetime.now()
        self.last_interaction = None
        self.last_proactive_at = None
        self.proactive_cooldown = self._calc_proactive_cooldown()
        self.interaction_count = 0

        self._init_brain()

        try:
            self._fetch_weather_and_location()
        except Exception as e:
            logger.debug(f"Initial weather fetch skipped: {e}")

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

    def _calc_proactive_cooldown(self) -> int:
        extraversion = self.personality.extraversion
        if extraversion >= 0.8:
            base = random.randint(3, 8)
        elif extraversion >= 0.6:
            base = random.randint(6, 15)
        elif extraversion >= 0.4:
            base = random.randint(12, 25)
        elif extraversion >= 0.2:
            base = random.randint(20, 40)
        else:
            base = random.randint(30, 60)
        return base

    def _should_proactive_speak(self) -> bool:
        if self.last_proactive_at is None:
            return True
        elapsed = (datetime.now() - self.last_proactive_at).total_seconds() / 60
        if elapsed < self.proactive_cooldown:
            return False
        probability = self.mood_engine.willingness_to_speak
        weather_boost = 0.0
        if self._weather_data and self._weather_data.success:
            cond = self._weather_data.condition
            if any(w in cond for w in ['晴', 'sunny', 'clear']):
                weather_boost = 0.1
            elif any(w in cond for w in ['雨', 'rain', '阴', 'overcast']):
                weather_boost = -0.1
        return random.random() < (probability + weather_boost)

    def _fetch_weather_and_location(self):
        weather = self.weather_service.fetch()
        self._weather_data = weather
        if weather.success:
            self.mood_engine.set_weather(
                description=weather.description,
                condition=weather.condition,
                temperature=weather.temperature
            )
            self.mood_engine.set_location(weather.city, weather.region)
            logger.debug(f"Weather synced: {weather.description}")

    def _get_mood_encoding_kwargs(self) -> Dict:
        mood_stats = self.mood_engine.get_stats()
        emotion_state = self.emotion_engine.get_current_emotions()
        dominant = emotion_state.get('dominant_emotion', '')
        active = emotion_state.get('active_emotions', {})

        feeling_label = dominant
        feeling_intensity = 0.0
        feeling_description = ""
        if dominant and active.get(dominant):
            feeling_intensity = active[dominant].get('intensity', 0.0)
            feeling_description = active[dominant].get('description', '')

        return {
            'mood_valence': mood_stats.get('valence', 0.5),
            'mood_arousal': mood_stats.get('arousal', 0.5),
            'mood_label': mood_stats.get('label', '中性'),
            'weather_condition': self._weather_data.condition if self._weather_data else '',
            'weather_description': self._weather_data.description if self._weather_data else '',
            'feeling_label': feeling_label,
            'feeling_intensity': feeling_intensity,
            'feeling_description': feeling_description,
        }

    def chat(self, user_message: str) -> str:
        self.interaction_count += 1
        self.last_interaction = datetime.now()

        try:
            self._fetch_weather_and_location()
        except Exception:
            pass

        self.emotion_engine.update_from_interaction(
            user_message=user_message,
            assistant_response=""
        )

        self.mood_engine.update_from_interaction(
            user_message=user_message,
            emotion_state=self.emotion_engine.get_current_emotions()
        )

        relevant_memories = self.brain.retrieve_relevant_memories(
            query=user_message,
            max_results=3
        )

        emotion_tags = self._extract_memory_emotion_tags(relevant_memories)
        if emotion_tags:
            self.mood_engine.update_from_memory(emotion_tags)

        self.mood_engine.tick()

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

        kwargs = self._get_mood_encoding_kwargs()
        self.brain.encode_interaction(
            user_message=user_message,
            assistant_response=response,
            context=self._derive_context(user_message),
            **kwargs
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

        try:
            self._fetch_weather_and_location()
        except Exception:
            pass

        self.emotion_engine.update_from_interaction(
            user_message=user_message,
            assistant_response=""
        )

        self.mood_engine.update_from_interaction(
            user_message=user_message,
            emotion_state=self.emotion_engine.get_current_emotions()
        )

        relevant_memories = self.brain.retrieve_relevant_memories(
            query=user_message,
            max_results=3
        )

        emotion_tags = self._extract_memory_emotion_tags(relevant_memories)
        if emotion_tags:
            self.mood_engine.update_from_memory(emotion_tags)

        self.mood_engine.tick()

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

        kwargs = self._get_mood_encoding_kwargs()
        self.brain.encode_interaction(
            user_message=user_message,
            assistant_response=response,
            context=self._derive_context(user_message),
            **kwargs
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
        kwargs = self._get_mood_encoding_kwargs()
        self.brain.encode_interaction(
            user_message=f"[观察] {sensory_input}",
            assistant_response=response,
            context="observation",
            **kwargs
        )

        return response

    def _extract_memory_emotion_tags(self, memories: List[str]) -> List[str]:
        emotion_keywords = {
            "开心": "joy", "高兴": "joy", "快乐": "joy", "幸福": "joy",
            "悲伤": "sadness", "难过": "sadness", "伤心": "sadness", "哭": "sadness",
            "愤怒": "anger", "生气": "anger", "怒": "anger",
            "害怕": "fear", "担心": "anxiety", "焦虑": "anxiety", "紧张": "anxiety",
            "感动": "gratitude", "感谢": "gratitude",
            "爱": "love", "喜欢": "affection",
            "惊喜": "surprise", "惊讶": "surprise",
            "失落": "disappointment", "失望": "disappointment",
            "怀念": "nostalgia", "回忆": "nostalgia",
        }
        tags = []
        for mem in memories:
            for keyword, tag in emotion_keywords.items():
                if keyword in mem and tag not in tags:
                    tags.append(tag)
        return tags[:5]

    def proactive_speak(self) -> Optional[str]:
        if not self._should_proactive_speak():
            return None

        self.last_proactive_at = datetime.now()
        self.proactive_cooldown = self._calc_proactive_cooldown()

        mood_context = self.mood_engine.get_stats()
        weather_context = ""
        if self._weather_data and self._weather_data.success:
            weather_context = f"\n当前天气：{self._weather_data.description}"
            weather_context += f"\n所在城市：{self._weather_data.city}"

        recent_chat = self.brain.get_chat_context(count=10)
        recent_summary = "\n".join(
            f"{'用户' if m.get('role') == 'user' else self.name}: {m.get('content', '')[:80]}"
            for m in recent_chat[-6:]
        ) if recent_chat else "（还没有过对话）"

        prompt = f"""你现在正在查看你与用户的最近对话，想要主动发起话题。

你的性格：{self.personality.get_traits_description()}
你当前的心情：{mood_context['label']}（愉悦度: {mood_context['valence']:.2f}, 唤醒度: {mood_context['arousal']:.2f}）
{weather_context}

最近的对话：
{recent_summary}

你会选择一个自然的话题主动开启对话。话题可以是：
- 关心用户最近的状况
- 分享你突然想到的事
- 提及你们之间的某个回忆
- 对最近发生的事情的好奇
- 一个有趣的想法

注意：你的心情会影响你的开场方式。
- 心情好的时候更热情、更主动
- 心情一般的时候说话比较正常
- 心情低落的时候会比较简短，可能会带一点小情绪

用第一人称，自然真实地说出一句话（不要太长，不超过100字）。只输出你要说的话，不要加任何前缀。"""

        messages = [
            {"role": "system", "content": f"你是{self.name}，想主动和用户说点话。你的外向度为{self.personality.extraversion:.1f}/1.0。"},
            {"role": "user", "content": prompt}
        ]

        try:
            message = self.llm_client.chat(messages=messages)
            kwargs = self._get_mood_encoding_kwargs()
            self.brain.encode_interaction(
                user_message="[主动发言]",
                assistant_response=message,
                context="proactive",
                **kwargs
            )
            logger.info(f"Proactive speak: {self.name} initiated conversation")
            return message
        except Exception as e:
            logger.warning(f"Proactive speak failed: {e}")
            return None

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

        mood_stats = self.mood_engine.get_stats()
        style_mod = self.mood_engine.conversation_style_modifier
        mood_section = f"""

当前心情状态：
- 愉悦度：{mood_stats['valence']:.2f}/1.0（{mood_stats['label']}）
- 唤醒度：{mood_stats['arousal']:.2f}/1.0
- 说话意愿：{mood_stats['willingness_to_speak']:.2f}/1.0

心情对对话的影响：
{style_mod if style_mod else '当前心情平稳，对话风格不变'}

注意：你的心情会影响你的对话风格——
- 愉悦度低时，你可能更沉默、更易感、更有距离感
- 唤醒度高时，你精力充沛，思维活跃，话可能更多
- 唤醒度低时，你容易犯困、慵懒，回复更简短
- 说话意愿低时，你不太想说话，可能会比较敷衍或简短
- 说话意愿高时，你会主动分享、更热情、更容易开启新话题"""

        if self._weather_data and self._weather_data.success:
            w = self._weather_data
            mood_section += f"""

当前环境信息：
- 所在城市：{w.city}（{w.region}）
- 天气：{w.condition}，{w.temperature}°C
- 注意：你所处的环境会影响你的心情和对话。比如雨天你可能更容易感慨，晴天你可能更有活力。"""

        return base_prompt + mood_section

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
                            if attr.startswith('relationship'):
                                success = self.profile_manager.autonomous_update_relationship(
                                    attr, value, reason
                                )
                            else:
                                success = self.profile_manager.propose_change(attr, value, reason, 0.6)
                            if success:
                                applied += 1
                    if applied > 0:
                        logger.info(f"Profile self-evolution: {applied} changes applied")
                        kwargs = self._get_mood_encoding_kwargs()
                        self.brain.encode_interaction(
                            user_message="[自我反思]",
                            assistant_response=f"我调整了角色设定：{result.get('reflection', '')}",
                            context="self_reflection",
                            **kwargs
                        )
                return result.get('reflection', reflection_text)
        except (json.JSONDecodeError, Exception) as e:
            logger.warning(f"Failed to parse self-reflection result: {e}")

        return reflection_text

    def update_profile_field(self, attribute: str, value, reason: str = "") -> bool:
        if attribute.startswith('relationship') and self.profile_manager.relationship_locked_for_user:
            logger.warning("Relationship fields are locked: only the character can autonomously evolve them")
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

    def get_mood_status(self) -> Dict:
        return self.mood_engine.get_stats()

    def get_weather_info(self) -> Dict:
        if not self._weather_data or not self._weather_data.success:
            return {"available": False, "message": "天气信息不可用"}
        return {
            "available": True,
            "city": self._weather_data.city,
            "region": self._weather_data.region,
            "condition": self._weather_data.condition,
            "description": self._weather_data.description,
            "temperature": self._weather_data.temperature,
            "feels_like": self._weather_data.feels_like,
            "humidity": self._weather_data.humidity,
        }

    def set_weather(self, condition: str, temperature: float, description: str = ""):
        self._weather_data = WeatherData(
            condition=condition,
            description=description or f"{condition} {temperature}°C",
            temperature=temperature,
            city="手动设置",
            success=True,
        )
        self.mood_engine.set_weather(
            description=self._weather_data.description,
            condition=condition,
            temperature=temperature
        )

    def set_mood_directly(self, valence: float, arousal: float):
        self.mood_engine.set_direct(valence, arousal)

    def get_personality_driven_speak_frequency(self) -> Dict:
        return {
            "extraversion": self.personality.extraversion,
            "cooldown_minutes": self.proactive_cooldown,
            "willingness_to_speak": self.mood_engine.willingness_to_speak,
            "label": (
                "非常主动" if self.personality.extraversion >= 0.8
                else "比较主动" if self.personality.extraversion >= 0.6
                else "中等频率" if self.personality.extraversion >= 0.4
                else "比较沉默" if self.personality.extraversion >= 0.2
                else "非常沉默，很少主动"
            ),
        }

    def _init_character_voice(self):
        profile = self.profile_manager.profile
        voice = profile.voice if profile else None
        if voice:
            self.tts_service.set_character_voice(
                gender=profile.gender,
                timbre=voice.timbre if hasattr(voice, 'timbre') else "",
                speed=voice.speed if hasattr(voice, 'speed') else "",
            )

    def _init_subtitle_from_config(self):
        subtitle_enabled = self.config.get('voice', {}).get('subtitle_enabled', False)
        self.tts_service.subtitle.set_enabled(subtitle_enabled)

    def toggle_subtitle(self) -> bool:
        return self.tts_service.subtitle.toggle()

    def set_subtitle_enabled(self, enabled: bool):
        self.tts_service.subtitle.set_enabled(enabled)

    def get_subtitle_lines(self, count: int = 10) -> List:
        return [
            {
                "text": line.text,
                "start_time": line.start_time,
                "end_time": line.end_time,
                "speaker": line.speaker,
                "emotion": line.emotion,
            }
            for line in self.tts_service.subtitle.get_recent(count)
        ]

    async def speak(self, text: str, emotion: str = "") -> Optional[bytes]:
        dominant = self.emotion_engine.get_current_emotions().get("dominant_emotion", "")
        use_emotion = emotion or dominant
        return await self.tts_service.speak(
            text=text,
            emotion=use_emotion,
            speaker_name=self.name,
        )

    def speak_sync(self, text: str, emotion: str = "") -> Optional[bytes]:
        import asyncio
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(asyncio.run, self.speak(text, emotion))
                    return future.result()
        except RuntimeError:
            pass
        return asyncio.run(self.speak(text, emotion))

    async def listen(self, timeout: Optional[float] = None) -> str:
        return await self.stt_service.transcribe_microphone(timeout=timeout)

    def listen_sync(self, timeout: Optional[float] = None) -> str:
        import asyncio
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(asyncio.run, self.listen(timeout))
                    return future.result()
        except RuntimeError:
            pass
        return asyncio.run(self.listen(timeout))

    async def voice_chat(self, timeout: Optional[float] = None) -> Dict:
        user_text = await self.listen(timeout=timeout)
        if not user_text.strip():
            return {"user_text": "", "response": "", "audio": None}

        response = await self.chat_async(user_text)

        emotion_state = self.emotion_engine.get_current_emotions()
        dominant = emotion_state.get("dominant_emotion", "")

        audio = await self.tts_service.speak(
            text=response,
            emotion=dominant,
            speaker_name=self.name,
        )

        return {
            "user_text": user_text,
            "response": response,
            "audio": audio,
            "emotion": dominant,
            "subtitle_lines": self.get_subtitle_lines(3) if self.tts_service.subtitle.enabled else [],
        }

    def voice_chat_sync(self, timeout: Optional[float] = None) -> Dict:
        import asyncio
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(asyncio.run, self.voice_chat(timeout))
                    return future.result()
        except RuntimeError:
            pass
        return asyncio.run(self.voice_chat(timeout))

    async def wechat_chat(self, msg: WeChatMessage) -> Optional[str]:
        return await self.wechat_service.process_message(msg)

    def wechat_chat_sync(self, msg: WeChatMessage) -> Optional[str]:
        import asyncio
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(asyncio.run, self.wechat_chat(msg))
                    return future.result()
        except RuntimeError:
            pass
        return asyncio.run(self.wechat_chat(msg))

    async def start_wechat(self):
        await self.wechat_service.start_wechaty()

    async def stop_wechat(self):
        await self.wechat_service.stop_wechaty()

    def get_voice_status(self) -> Dict:
        return {
            "tts_backend": self.tts_service.config.backend.value,
            "tts_voice": self.tts_service.config.voice,
            "stt_backend": self.stt_service.config.backend.value,
            "stt_model": self.stt_service.config.model_size,
            "subtitle_enabled": self.tts_service.subtitle.enabled,
            "subtitle_line_count": len(self.tts_service.subtitle.lines),
        }

    def get_wechat_status(self) -> Dict:
        return self.wechat_service.get_status()

    def get_status(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "role_type": self.role_type.value,
            "personality": self.personality.model_dump(),
            "profile": self.profile_manager.to_config_dict(),
            "emotion": self.emotion_engine.get_current_emotions(),
            "mood": self.mood_engine.get_stats(),
            "weather": {
                "condition": self._weather_data.condition if self._weather_data else "",
                "description": self._weather_data.description if self._weather_data else "",
                "temperature": self._weather_data.temperature if self._weather_data else 0,
                "city": self._weather_data.city if self._weather_data else "",
            },
            "brain_memory": self.brain.get_full_stats(),
            "interaction_count": self.interaction_count,
            "created_at": self.created_at.isoformat(),
            "last_interaction": self.last_interaction.isoformat() if self.last_interaction else None,
            "voice": self.get_voice_status(),
            "wechat": self.get_wechat_status(),
        }
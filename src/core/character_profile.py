from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass, field
import json
import os
from loguru import logger


class TraitSnapshot(BaseModel):
    value: Any
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    description: str = ""
    updated_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    reason: str = ""


class CharacterVoice(BaseModel):
    timbre: str = Field(default="", description="音色描述：温柔、低沉、清脆等")
    speed: str = Field(default="", description="语速：快、适中、慢")
    style: str = Field(default="", description="说话风格：简洁、啰嗦、幽默、文艺等")
    catchphrases: List[str] = Field(default_factory=list, description="口头禅")


class CharacterPreferences(BaseModel):
    likes: List[str] = Field(default_factory=list, description="喜欢的事物")
    dislikes: List[str] = Field(default_factory=list, description="不喜欢的事物")
    hobbies: List[str] = Field(default_factory=list, description="兴趣爱好")
    quirks: List[str] = Field(default_factory=list, description="小癖好、小习惯")


class ViewOfUser(BaseModel):
    perceived_name: str = Field(default="", description="角色认为用户的名字")
    role_label: str = Field(default="", description="角色眼中用户的身份：朋友、主人、恋人等")
    description: str = Field(default="", description="对用户的整体看法")
    closeness: float = Field(default=0.5, ge=0.0, le=1.0, description="亲密度")
    trust: float = Field(default=0.5, ge=0.0, le=1.0, description="信任度")
    respect: float = Field(default=0.5, ge=0.0, le=1.0, description="尊重度")


class Relationship(BaseModel):
    type: str = Field(default="", description="关系类型：朋友、恋人、家人、伙伴等")
    duration: str = Field(default="", description="认识时间：刚认识、几个月、几年")
    intimacy_level: float = Field(default=0.3, ge=0.0, le=1.0, description="亲密程度")
    dynamics: str = Field(default="", description="相处模式：互相调侃、温馨照顾、师生关系等")
    boundaries: str = Field(default="", description="关系边界")
    shared_experiences: List[str] = Field(default_factory=list, description="共同经历摘要")
    history_note: str = Field(default="", description="关系发展历程简述")


class CharacterProfile(BaseModel):
    """角色画像 —— 所有可配置的角色属性，且会随对话演化"""

    nickname: str = Field(default="", description="角色昵称，可不同于name")
    gender: str = Field(default="", description="性别：男/女/其他")
    age_perception: str = Field(default="", description="年龄感知：年轻/成熟等")

    voice: CharacterVoice = Field(default_factory=CharacterVoice)
    preferences: CharacterPreferences = Field(default_factory=CharacterPreferences)
    view_of_user: ViewOfUser = Field(default_factory=ViewOfUser)
    relationship: Optional[Relationship] = Field(default=None)

    additional_settings: str = Field(default="", description="人物形象其余具体详细设定的补充")
    self_description: str = Field(default="", description="角色的自我认知描述")

    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    last_evolved_at: str = Field(default_factory=lambda: datetime.now().isoformat())


class ProfileEvolution:
    """角色画像演化追踪器 —— 记录每一次变化的原因和轨迹"""

    def __init__(self):
        self.history: List[Dict[str, Any]] = []

    def record_change(self, attribute: str, old_value: Any, new_value: Any, reason: str, confidence: float):
        self.history.append({
            "attribute": attribute,
            "old_value": str(old_value),
            "new_value": str(new_value),
            "reason": reason,
            "confidence": confidence,
            "timestamp": datetime.now().isoformat()
        })

    def get_recent_changes(self, count: int = 10) -> List[Dict[str, Any]]:
        return self.history[-count:]

    def get_attribute_history(self, attribute: str) -> List[Dict[str, Any]]:
        return [h for h in self.history if h["attribute"] == attribute]

    def summary(self) -> str:
        if not self.history:
            return "角色画像尚未发生变化。"
        recent = self.history[-5:]
        lines = []
        for h in recent:
            lines.append(
                f"[{h['timestamp'][:10]}] {h['attribute']}: "
                f"{h['old_value']} → {h['new_value']} "
                f"({h['reason']})"
            )
        return "\n".join(lines)


class CharacterProfileManager:
    """角色画像管理器 —— 管理画像的初始化、演化、持久化"""

    def __init__(self, companion_id: str, data_dir: str = "data/profiles"):
        self.companion_id = companion_id
        self.data_dir = data_dir
        self.profile = CharacterProfile()
        self.evolution = ProfileEvolution()
        self.locked_fields: set = set()
        self.relationship_initialized = False
        self.relationship_locked_for_user = False
        os.makedirs(data_dir, exist_ok=True)

    def initialize_from_config(self, config: Dict[str, Any]):
        p = self.profile
        p.nickname = config.get('nickname', '')
        p.gender = config.get('gender', '')
        p.age_perception = config.get('age_perception', '')

        voice_cfg = config.get('voice', {})
        if voice_cfg:
            p.voice = CharacterVoice(**voice_cfg)

        pref_cfg = config.get('preferences', {})
        if pref_cfg:
            p.preferences = CharacterPreferences(**pref_cfg)

        user_view_cfg = config.get('view_of_user', {})
        if user_view_cfg:
            p.view_of_user = ViewOfUser(**user_view_cfg)

        rel_cfg = config.get('relationship')
        if rel_cfg:
            p.relationship = Relationship(**rel_cfg)
            self.relationship_initialized = True
            self.relationship_locked_for_user = True

        p.additional_settings = config.get('additional_settings', '')
        p.self_description = config.get('self_description', '')
        logger.info(f"Character profile initialized for {self.companion_id}")

    def lock_field(self, field: str):
        self.locked_fields.add(field)

    def unlock_field(self, field: str):
        self.locked_fields.discard(field)

    def is_locked(self, field: str) -> bool:
        return field in self.locked_fields

    def propose_change(self, attribute: str, new_value: Any, reason: str,
                       confidence: float = 0.5, is_autonomous: bool = False) -> bool:
        if self.is_locked(attribute):
            logger.debug(f"Evolution blocked: '{attribute}' is locked")
            return False

        if attribute.startswith('relationship') and self.relationship_locked_for_user and not is_autonomous:
            logger.debug(f"Relationship change blocked: user cannot modify, autonomous only")
            return False

        old_value = self._get_attr_value(attribute)
        if old_value is None:
            return False

        self.evolution.record_change(attribute, old_value, new_value, reason, confidence)
        self._set_attr_value(attribute, new_value)
        self.profile.last_evolved_at = datetime.now().isoformat()
        logger.info(f"Profile evolved: {attribute}: {old_value} → {new_value} "
                    f"(confidence: {confidence:.2f}, reason: {reason})")
        return True

    def user_set_relationship(self, rel_cfg: Dict[str, Any]) -> bool:
        if self.relationship_initialized:
            logger.warning("Relationship already initialized, user cannot set again")
            return False
        self.profile.relationship = Relationship(**rel_cfg)
        self.relationship_initialized = True
        self.relationship_locked_for_user = True
        logger.info("Relationship set by user (one-time only)")
        return True

    def autonomous_update_relationship(self, attribute: str, value: Any, reason: str) -> bool:
        if not self.relationship_initialized:
            return False
        return self.propose_change(attribute, value, reason, 0.6, is_autonomous=True)

    def _get_attr_value(self, attribute: str) -> Any:
        parts = attribute.split('.')
        obj = self.profile
        for part in parts:
            if hasattr(obj, part):
                obj = getattr(obj, part)
            elif isinstance(obj, dict) and part in obj:
                obj = obj[part]
            else:
                return None
        return obj

    def _set_attr_value(self, attribute: str, value: Any):
        parts = attribute.split('.')
        obj = self.profile
        for part in parts[:-1]:
            if hasattr(obj, part):
                obj = getattr(obj, part)
            else:
                return
        last = parts[-1]
        if hasattr(obj, last):
            setattr(obj, last, value)

    def to_prompt_context(self) -> str:
        """生成用于系统 Prompt 的角色画像上下文"""
        p = self.profile
        vu = p.view_of_user
        rel = p.relationship

        parts = []

        identity = []
        if p.nickname:
            identity.append(f"你的昵称是「{p.nickname}」")
        if p.gender:
            identity.append(f"性别：{p.gender}")
        if p.age_perception:
            identity.append(f"年龄感：{p.age_perception}")
        if identity:
            parts.append("【身份定位】\n" + "，".join(identity))

        voice = []
        if p.voice.timbre:
            voice.append(f"音色：{p.voice.timbre}")
        if p.voice.speed:
            voice.append(f"语速：{p.voice.speed}")
        if p.voice.style:
            voice.append(f"说话风格：{p.voice.style}")
        if p.voice.catchphrases:
            voice.append(f"口头禅：{'、'.join(p.voice.catchphrases)}")
        if voice:
            parts.append("【说话方式】\n" + "；".join(voice))

        pref_parts = []
        if p.preferences.likes:
            pref_parts.append(f"喜欢：{'、'.join(p.preferences.likes)}")
        if p.preferences.dislikes:
            pref_parts.append(f"不喜欢：{'、'.join(p.preferences.dislikes)}")
        if p.preferences.hobbies:
            pref_parts.append(f"爱好：{'、'.join(p.preferences.hobbies)}")
        if p.preferences.quirks:
            pref_parts.append(f"小习惯：{'、'.join(p.preferences.quirks)}")
        if pref_parts:
            parts.append("【偏好习惯】\n" + "；".join(pref_parts))

        user_view = []
        if vu.perceived_name:
            user_view.append(f"你叫他/她「{vu.perceived_name}」")
        if vu.role_label:
            user_view.append(f"在你眼里，他/她是你的{vvu.role_label}")
        if vu.description:
            user_view.append(f"你对TA的看法：{vu.description}")
        if vu.closeness > 0:
            user_view.append(f"亲密度：{vu.closeness:.1f}/1.0")
        if vu.trust > 0:
            user_view.append(f"信任度：{vu.trust:.1f}/1.0")
        if vu.respect > 0:
            user_view.append(f"尊重度：{vu.respect:.1f}/1.0")
        if user_view:
            parts.append("【对'我'的看法】\n" + "\n".join(user_view))

        if rel:
            rel_parts = []
            if rel.type:
                rel_parts.append(f"关系类型：{rel.type}")
            if rel.duration:
                rel_parts.append(f"认识时间：{rel.duration}")
            if rel.dynamics:
                rel_parts.append(f"相处模式：{rel.dynamics}")
            if rel.boundaries:
                rel_parts.append(f"关系边界：{rel.boundaries}")
            if rel.intimacy_level > 0:
                rel_parts.append(f"亲密程度：{rel.intimacy_level:.1f}/1.0")
            if rel.shared_experiences:
                rel_parts.append(f"共同经历：{'；'.join(rel.shared_experiences)}")
            if rel.history_note:
                rel_parts.append(f"关系历程：{rel.history_note}")
            if rel_parts:
                parts.append("【相互关系】\n" + "\n".join(rel_parts))

        if p.additional_settings:
            parts.append("【补充设定】\n" + p.additional_settings)

        if p.self_description:
            parts.append("【自我认知】\n" + p.self_description)

        return "\n\n".join(parts) if parts else ""

    def to_config_dict(self) -> Dict[str, Any]:
        """导出为可序列化的配置字典"""
        p = self.profile
        rel_dict = None
        if p.relationship:
            rel_dict = p.relationship.model_dump()
        return {
            'nickname': p.nickname,
            'gender': p.gender,
            'age_perception': p.age_perception,
            'voice': p.voice.model_dump(),
            'preferences': p.preferences.model_dump(),
            'view_of_user': p.view_of_user.model_dump(),
            'relationship': rel_dict,
            'additional_settings': p.additional_settings,
            'self_description': p.self_description,
            'created_at': p.created_at,
            'last_evolved_at': p.last_evolved_at,
            'evolution_history_length': len(self.evolution.history),
            'locked_fields': list(self.locked_fields),
        }

    def save(self, path: Optional[str] = None):
        save_path = path or os.path.join(self.data_dir, f"{self.companion_id}_profile.json")
        data = {
            'profile': self.profile.model_dump(),
            'evolution_history': self.evolution.history,
            'locked_fields': list(self.locked_fields),
            'relationship_initialized': self.relationship_initialized,
            'relationship_locked_for_user': self.relationship_locked_for_user,
        }
        with open(save_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info(f"Profile saved to {save_path}")

    def load(self, path: Optional[str] = None) -> bool:
        load_path = path or os.path.join(self.data_dir, f"{self.companion_id}_profile.json")
        if not os.path.exists(load_path):
            logger.warning(f"Profile file not found: {load_path}")
            return False
        with open(load_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        self.profile = CharacterProfile(**data.get('profile', {}))
        self.evolution = ProfileEvolution()
        self.evolution.history = data.get('evolution_history', [])
        self.locked_fields = set(data.get('locked_fields', []))
        self.relationship_initialized = data.get('relationship_initialized', False)
        self.relationship_locked_for_user = data.get('relationship_locked_for_user', False)
        logger.info(f"Profile loaded from {load_path}")
        return True

    def merge_from_conversation(self, proposed_changes: Dict[str, Any],
                                 confidence: float = 0.4):
        """根据对话中的线索自动合并角色变化（低置信度，渐进演化）"""
        applied = []
        for attr, value in proposed_changes.items():
            if self.propose_change(attr, value, "从对话中学习", confidence):
                applied.append(attr)
        return applied
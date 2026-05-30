"""
事件记忆系统 —— 记忆分为独立事件，附带心情标记和感受分离存储

设计理念：
- 每个互动作为一个"事件"存储
- 事件附带"心情标记"（当时的心境）
- 当时的具体"感受"与事件主体分开存储
- 心境作为事件的"背景滤镜"影响后续回忆

类比：
事件 = 照片（画面内容）
心情标记 = 照片的色彩滤镜（暖色调/冷色调）
感受 = 照片背后的注释（"那天我很难过"）
"""
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger
import json
import os


@dataclass
class EventFeeling:
    feeling_label: str = ""
    intensity: float = 0.0
    description: str = ""
    trigger_cause: str = ""
    body_sensation: str = ""
    timestamp: float = field(default_factory=lambda: datetime.now().timestamp())

    def to_dict(self) -> Dict:
        return {
            'feeling_label': self.feeling_label,
            'intensity': self.intensity,
            'description': self.description,
            'trigger_cause': self.trigger_cause,
            'body_sensation': self.body_sensation,
            'timestamp': self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'EventFeeling':
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class MoodTag:
    valence: float = 0.5
    arousal: float = 0.5
    mood_label: str = "中性"
    weather_condition: str = ""
    weather_description: str = ""
    timestamp: float = field(default_factory=lambda: datetime.now().timestamp())

    @property
    def is_positive(self) -> bool:
        return self.valence > 0.55

    @property
    def is_negative(self) -> bool:
        return self.valence < 0.45

    @property
    def is_energetic(self) -> bool:
        return self.arousal > 0.6

    def to_dict(self) -> Dict:
        return {
            'valence': self.valence,
            'arousal': self.arousal,
            'mood_label': self.mood_label,
            'weather_condition': self.weather_condition,
            'weather_description': self.weather_description,
            'timestamp': self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'MoodTag':
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class EventMemory:
    event_id: str
    event_type: str = "conversation"
    content: str = ""
    summary: str = ""
    participants: List[str] = field(default_factory=list)
    mood_tag: Optional[MoodTag] = None
    feeling: Optional[EventFeeling] = None
    importance: float = 0.5
    emotional_salience: float = 0.0
    context: str = ""
    timestamp: float = field(default_factory=lambda: datetime.now().timestamp())
    last_recalled: float = 0.0
    recall_count: int = 0
    tags: List[str] = field(default_factory=list)
    related_event_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict:
        return {
            'event_id': self.event_id,
            'event_type': self.event_type,
            'content': self.content,
            'summary': self.summary,
            'participants': self.participants,
            'mood_tag': self.mood_tag.to_dict() if self.mood_tag else None,
            'feeling': self.feeling.to_dict() if self.feeling else None,
            'importance': self.importance,
            'emotional_salience': self.emotional_salience,
            'context': self.context,
            'timestamp': self.timestamp,
            'last_recalled': self.last_recalled,
            'recall_count': self.recall_count,
            'tags': self.tags,
            'related_event_ids': self.related_event_ids,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'EventMemory':
        fields = {
            'event_id': data['event_id'],
            'event_type': data.get('event_type', 'conversation'),
            'content': data.get('content', ''),
            'summary': data.get('summary', ''),
            'participants': data.get('participants', []),
            'mood_tag': MoodTag.from_dict(data['mood_tag']) if data.get('mood_tag') else None,
            'feeling': EventFeeling.from_dict(data['feeling']) if data.get('feeling') else None,
            'importance': data.get('importance', 0.5),
            'emotional_salience': data.get('emotional_salience', 0.0),
            'context': data.get('context', ''),
            'timestamp': data.get('timestamp', 0.0),
            'last_recalled': data.get('last_recalled', 0.0),
            'recall_count': data.get('recall_count', 0),
            'tags': data.get('tags', []),
            'related_event_ids': data.get('related_event_ids', []),
        }
        return cls(**fields)


class EventMemoryStore:
    """
    事件记忆存储 —— 以事件为单位的记忆管理

    核心功能：
    - 存储独立事件（每次对话是一个事件）
    - 为事件附加心情标记（mood tag）
    - 分离存储当时感受（feeling）
    - 按心情状态检索事件（搜索"我开心的回忆"）
    - 按感受检索事件（搜索"让我感动的瞬间"）
    """

    def __init__(self, companion_id: str, data_dir: str = "data/events"):
        self.companion_id = companion_id
        self.data_dir = data_dir
        self.events: Dict[str, EventMemory] = {}
        self.mood_index: Dict[str, List[str]] = {}
        self.feeling_index: Dict[str, List[str]] = {}
        self._next_id = 0
        os.makedirs(data_dir, exist_ok=True)

    def create_event(
        self,
        content: str,
        event_type: str = "conversation",
        mood_valence: float = 0.5,
        mood_arousal: float = 0.5,
        mood_label: str = "中性",
        weather_condition: str = "",
        weather_description: str = "",
        feeling_label: str = "",
        feeling_intensity: float = 0.0,
        feeling_description: str = "",
        feeling_trigger: str = "",
        feeling_body: str = "",
        importance: float = 0.5,
        emotional_salience: float = 0.0,
        context: str = "",
        summary: str = "",
        tags: Optional[List[str]] = None,
    ) -> str:
        self._next_id += 1
        event_id = f"evt_{self.companion_id}_{self._next_id:06d}"

        mood_tag = MoodTag(
            valence=mood_valence,
            arousal=mood_arousal,
            mood_label=mood_label,
            weather_condition=weather_condition,
            weather_description=weather_description,
        )

        feeling = None
        if feeling_label or feeling_intensity > 0:
            feeling = EventFeeling(
                feeling_label=feeling_label,
                intensity=feeling_intensity,
                description=feeling_description,
                trigger_cause=feeling_trigger,
                body_sensation=feeling_body,
            )

        event = EventMemory(
            event_id=event_id,
            event_type=event_type,
            content=content,
            summary=summary or content[:100],
            mood_tag=mood_tag,
            feeling=feeling,
            importance=importance,
            emotional_salience=emotional_salience,
            context=context,
            tags=tags or [],
        )

        self.events[event_id] = event

        if mood_label not in self.mood_index:
            self.mood_index[mood_label] = []
        self.mood_index[mood_label].append(event_id)

        if feeling_label:
            if feeling_label not in self.feeling_index:
                self.feeling_index[feeling_label] = []
            self.feeling_index[feeling_label].append(event_id)

        logger.debug(f"Event created: {event_id} | mood={mood_label} | feeling={feeling_label}")
        return event_id

    def get_event(self, event_id: str) -> Optional[EventMemory]:
        return self.events.get(event_id)

    def get_events_by_mood(self, mood_label: str, limit: int = 50) -> List[EventMemory]:
        event_ids = self.mood_index.get(mood_label, [])
        return [self.events[eid] for eid in event_ids[-limit:] if eid in self.events]

    def get_events_by_feeling(self, feeling_label: str, limit: int = 50) -> List[EventMemory]:
        event_ids = self.feeling_index.get(feeling_label, [])
        return [self.events[eid] for eid in event_ids[-limit:] if eid in self.events]

    def get_events_by_valence_range(self, min_valence: float, max_valence: float, limit: int = 50) -> List[EventMemory]:
        results = []
        for event in sorted(self.events.values(), key=lambda e: e.timestamp, reverse=True):
            if event.mood_tag and min_valence <= event.mood_tag.valence <= max_valence:
                results.append(event)
                if len(results) >= limit:
                    break
        return results

    def get_events_with_strong_feelings(self, min_intensity: float = 0.6, limit: int = 20) -> List[EventMemory]:
        results = []
        for event in sorted(self.events.values(), key=lambda e: e.timestamp, reverse=True):
            if event.feeling and event.feeling.intensity >= min_intensity:
                results.append(event)
                if len(results) >= limit:
                    break
        return results

    def get_recent_events(self, count: int = 20) -> List[EventMemory]:
        sorted_events = sorted(self.events.values(), key=lambda e: e.timestamp, reverse=True)
        return sorted_events[:count]

    def recall_event(self, event_id: str) -> Optional[EventMemory]:
        event = self.events.get(event_id)
        if event:
            event.last_recalled = datetime.now().timestamp()
            event.recall_count += 1
        return event

    def search_events(self, keyword: str, limit: int = 20) -> List[EventMemory]:
        results = []
        keyword_lower = keyword.lower()
        for event in sorted(self.events.values(), key=lambda e: e.timestamp, reverse=True):
            if keyword_lower in event.content.lower() or keyword_lower in (event.summary or '').lower():
                results.append(event)
                if len(results) >= limit:
                    break
            elif event.tags and any(keyword_lower in tag.lower() for tag in event.tags):
                results.append(event)
                if len(results) >= limit:
                    break
        return results

    def get_mood_distribution(self) -> Dict[str, int]:
        return {label: len(ids) for label, ids in self.mood_index.items()}

    def get_feeling_distribution(self) -> Dict[str, int]:
        return {label: len(ids) for label, ids in self.feeling_index.items()}

    def get_event_count(self) -> int:
        return len(self.events)

    def save(self, path: Optional[str] = None):
        save_path = path or os.path.join(self.data_dir, f"{self.companion_id}_events.json")
        data = {
            'companion_id': self.companion_id,
            'next_id': self._next_id,
            'events': {eid: e.to_dict() for eid, e in self.events.items()},
            'mood_index': self.mood_index,
            'feeling_index': self.feeling_index,
        }
        with open(save_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info(f"Event memory saved: {len(self.events)} events -> {save_path}")

    def load(self, path: Optional[str] = None) -> bool:
        load_path = path or os.path.join(self.data_dir, f"{self.companion_id}_events.json")
        if not os.path.exists(load_path):
            logger.warning(f"Event memory file not found: {load_path}")
            return False
        with open(load_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        self.companion_id = data.get('companion_id', self.companion_id)
        self._next_id = data.get('next_id', 0)
        self.events = {
            eid: EventMemory.from_dict(ed) for eid, ed in data.get('events', {}).items()
        }
        self.mood_index = data.get('mood_index', {})
        self.feeling_index = data.get('feeling_index', {})
        logger.info(f"Event memory loaded: {len(self.events)} events")
        return True
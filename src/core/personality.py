from pydantic import BaseModel, Field
from typing import Dict
from enum import Enum


class RoleType(str, Enum):
    FRIEND = "friend"
    PARTNER = "partner"
    LOVER = "lover"
    FAMILY = "family"


class Personality(BaseModel):
    openness: float = Field(default=0.7, ge=0.0, le=1.0, description="开放性")
    conscientiousness: float = Field(default=0.6, ge=0.0, le=1.0, description="尽责性")
    extraversion: float = Field(default=0.5, ge=0.0, le=1.0, description="外向性")
    agreeableness: float = Field(default=0.5, ge=0.0, le=1.0, description="宜人性")
    neuroticism: float = Field(default=0.3, ge=0.0, le=1.0, description="神经质")

    def get_traits_description(self) -> str:
        traits = []
        if self.openness > 0.7:
            traits.append("富有想象力和创造力")
        elif self.openness < 0.3:
            traits.append("务实和传统")
        
        if self.conscientiousness > 0.7:
            traits.append("有条理和负责任")
        elif self.conscientiousness < 0.3:
            traits.append("随性和灵活")
        
        if self.extraversion > 0.7:
            traits.append("外向和热情")
        elif self.extraversion < 0.3:
            traits.append("内向和安静")
        
        if self.agreeableness > 0.7:
            traits.append("友善和同情心")
        elif self.agreeableness < 0.3:
            traits.append("直接和挑战性")
        
        if self.neuroticism > 0.7:
            traits.append("情绪敏感")
        elif self.neuroticism < 0.3:
            traits.append("情绪稳定")
        
        return "，".join(traits) if traits else "性格均衡"

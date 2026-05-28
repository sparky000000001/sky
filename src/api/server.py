from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, List
import uvicorn
from loguru import logger

from src.core.companion import Companion
from src.core.personality import Personality, RoleType
from src.config import Config

app = FastAPI(title="Virtual Companion API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

config = Config()
companions: Dict[str, Companion] = {}


class ChatRequest(BaseModel):
    companion_id: str
    message: str


class CreateCompanionRequest(BaseModel):
    name: str
    role_type: str = "friend"
    personality: Optional[Dict] = None


class ChatResponse(BaseModel):
    companion_id: str
    response: str
    emotion: Dict


@app.on_event("startup")
async def startup_event():
    logger.info("Virtual Companion API started")


@app.post("/api/companions")
async def create_companion(request: CreateCompanionRequest):
    try:
        role_type = RoleType(request.role_type)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid role type: {request.role_type}")
    
    personality = Personality(**request.personality) if request.personality else None
    
    companion_config = config.get('companion', {})
    emotion_config = companion_config.get('emotion', {})
    memory_config = config.get('memory', {})
    ai_config = config.get('ai', {})
    
    companion = Companion(
        name=request.name,
        role_type=role_type,
        personality=personality,
        config={
            'emotion_intensity': emotion_config.get('intensity', 0.7),
            'decay_rate': emotion_config.get('decay_rate', 0.1),
            'memory_path': memory_config.get('storage_path', 'data/memories'),
            'max_history': memory_config.get('max_history', 1000),
            'ai': ai_config
        }
    )
    
    companions[companion.id] = companion
    logger.info(f"Companion created via API: {companion.name}")
    
    return {
        "companion_id": companion.id,
        "name": companion.name,
        "role_type": companion.role_type.value
    }


@app.post("/api/chat")
async def chat(request: ChatRequest):
    if request.companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")
    
    companion = companions[request.companion_id]
    response = companion.chat(request.message)
    emotion_state = companion.get_emotion_state()
    
    return ChatResponse(
        companion_id=request.companion_id,
        response=response,
        emotion=emotion_state
    )


@app.get("/api/companions/{companion_id}")
async def get_companion(companion_id: str):
    if companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")
    
    return companions[companion_id].get_status()


@app.get("/api/companions")
async def list_companions():
    return [
        {
            "id": c.id,
            "name": c.name,
            "role_type": c.role_type.value
        }
        for c in companions.values()
    ]


@app.delete("/api/companions/{companion_id}")
async def delete_companion(companion_id: str):
    if companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")
    
    del companions[companion_id]
    return {"message": "Companion deleted"}


def start_server(host: str = "0.0.0.0", port: int = 8000):
    uvicorn.run(app, host=host, port=port)

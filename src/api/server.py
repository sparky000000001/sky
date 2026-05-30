from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel
from typing import Optional, Dict, List, Any
import uvicorn
import os
from loguru import logger

from src.core.companion import Companion
from src.core.personality import Personality, RoleType
from src.config import Config

app = FastAPI(title="Virtual Companion API", version="0.2.0")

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


class VoiceSpeakRequest(BaseModel):
    companion_id: str
    text: str
    emotion: str = ""


class ProfileUpdateRequest(BaseModel):
    companion_id: str
    attribute: str
    value: Any
    reason: str = ""


class ProfileLockRequest(BaseModel):
    companion_id: str
    field: str


@app.on_event("startup")
async def startup_event():
    logger.info("Virtual Companion API started")


@app.get("/", response_class=HTMLResponse)
async def root():
    ui_path = os.path.join(os.path.dirname(__file__), "..", "..", "ui", "index.html")
    if os.path.exists(ui_path):
        with open(ui_path, "r", encoding="utf-8") as f:
            return f.read()
    return HTMLResponse("<h1>Virtual Companion API</h1><p>UI not found. API is running.</p>")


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
    profile_config = companion_config.get('character_profile', {})

    companion = Companion(
        name=request.name,
        role_type=role_type,
        personality=personality,
        config={
            'emotion_intensity': emotion_config.get('intensity', 0.7),
            'decay_rate': emotion_config.get('decay_rate', 0.1),
            'memory_path': memory_config.get('storage_path', 'data/memories'),
            'max_history': memory_config.get('max_history', 1000),
            'profile_path': memory_config.get('storage_path', 'data/profiles'),
            'character_profile': profile_config,
            'ai': ai_config,
            'attachment_style': companion_config.get('attachment_style', 'secure'),
            'tts': config.get('tts', {}),
            'stt': config.get('stt', {}),
            'wechat': config.get('wechat', {}),
            'voice': config.get('voice', {}),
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


@app.post("/api/chat/async")
async def chat_async(request: ChatRequest):
    if request.companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[request.companion_id]
    response = await companion.chat_async(request.message)
    emotion_state = companion.get_emotion_state()

    return ChatResponse(
        companion_id=request.companion_id,
        response=response,
        emotion=emotion_state
    )


@app.post("/api/voice/speak")
async def voice_speak(request: VoiceSpeakRequest):
    if request.companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[request.companion_id]
    audio = await companion.speak(request.text, emotion=request.emotion)

    return {
        "companion_id": request.companion_id,
        "text": request.text,
        "emotion": request.emotion,
        "audio_size": len(audio) if audio else 0,
        "subtitle_enabled": companion.tts_service.subtitle.enabled,
    }


@app.get("/api/voice/subtitle/{companion_id}")
async def get_subtitle(companion_id: str, count: int = 10):
    if companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[companion_id]
    lines = companion.get_subtitle_lines(count)
    return {
        "companion_id": companion_id,
        "enabled": companion.tts_service.subtitle.enabled,
        "lines": lines,
    }


@app.post("/api/voice/subtitle/{companion_id}/toggle")
async def toggle_subtitle(companion_id: str):
    if companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[companion_id]
    enabled = companion.toggle_subtitle()
    return {"companion_id": companion_id, "subtitle_enabled": enabled}


@app.get("/api/voice/listen/{companion_id}")
async def voice_listen(companion_id: str, timeout: float = 5.0):
    if companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[companion_id]
    text = await companion.listen(timeout=timeout)
    return {"companion_id": companion_id, "text": text}


@app.post("/api/voice/chat")
async def voice_chat(request: ChatRequest):
    if request.companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[request.companion_id]
    response = await companion.chat_async(request.message)
    emotion_state = companion.get_emotion_state()
    dominant = emotion_state.get("dominant_emotion", "")

    audio = await companion.tts_service.speak(
        text=response,
        emotion=dominant,
        speaker_name=companion.name,
    )

    subtitle_lines = (
        companion.get_subtitle_lines(3)
        if companion.tts_service.subtitle.enabled
        else []
    )

    return {
        "companion_id": request.companion_id,
        "response": response,
        "emotion": dominant,
        "audio_size": len(audio) if audio else 0,
        "subtitle_lines": subtitle_lines,
    }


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


@app.get("/api/emotion/{companion_id}")
async def get_emotion(companion_id: str):
    if companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[companion_id]
    return {
        "companion_id": companion_id,
        "emotion": companion.get_emotion_state(),
        "description": companion.emotion_engine.get_emotion_description(),
    }


@app.get("/api/mood/{companion_id}")
async def get_mood(companion_id: str):
    if companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[companion_id]
    return {
        "companion_id": companion_id,
        "mood": companion.get_mood_status(),
        "style_modifier": companion.mood_engine.conversation_style_modifier,
    }


@app.get("/api/weather/{companion_id}")
async def get_weather(companion_id: str):
    if companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[companion_id]
    return companion.get_weather_info()


@app.get("/api/memory/{companion_id}")
async def get_memory(companion_id: str):
    if companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[companion_id]
    return {
        "companion_id": companion_id,
        "memory": companion.brain.get_full_stats(),
    }


@app.get("/api/events/{companion_id}")
async def get_events(companion_id: str, count: int = 20):
    if companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[companion_id]
    events = companion.brain.get_recent_events(count)
    return {
        "companion_id": companion_id,
        "events": events,
        "count": len(events),
    }


@app.get("/api/profile/{companion_id}")
async def get_profile(companion_id: str):
    if companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[companion_id]
    return {
        "companion_id": companion_id,
        "profile": companion.get_profile(),
        "evolution": companion.get_profile_evolution(),
    }


@app.post("/api/profile/update")
async def update_profile(request: ProfileUpdateRequest):
    if request.companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[request.companion_id]
    success = companion.update_profile_field(
        request.attribute, request.value, request.reason
    )
    return {"companion_id": request.companion_id, "success": success}


@app.post("/api/profile/lock")
async def lock_profile(request: ProfileLockRequest):
    if request.companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[request.companion_id]
    companion.lock_profile_field(request.field)
    return {"companion_id": request.companion_id, "locked": request.field}


@app.post("/api/profile/unlock")
async def unlock_profile(request: ProfileLockRequest):
    if request.companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[request.companion_id]
    companion.unlock_profile_field(request.field)
    return {"companion_id": request.companion_id, "unlocked": request.field}


@app.post("/api/profile/reflect/{companion_id}")
async def reflect_profile(companion_id: str):
    if companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[companion_id]
    reflection = companion.self_reflect_on_profile()
    return {"companion_id": companion_id, "reflection": reflection}


@app.post("/api/think")
async def think(request: ChatRequest):
    if request.companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[request.companion_id]
    thought = companion.think(request.message)
    return {"companion_id": request.companion_id, "thought": thought}


@app.get("/api/voice/status/{companion_id}")
async def voice_status(companion_id: str):
    if companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[companion_id]
    return companion.get_voice_status()


@app.get("/api/wechat/status/{companion_id}")
async def wechat_status(companion_id: str):
    if companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[companion_id]
    return companion.get_wechat_status()


@app.post("/api/save/{companion_id}")
async def save_companion(companion_id: str):
    if companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[companion_id]
    companion.save()
    return {"companion_id": companion_id, "saved": True}


@app.post("/api/memory/consolidate/{companion_id}")
async def consolidate_memory(companion_id: str):
    if companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[companion_id]
    companion.brain.consolidate()
    return {"companion_id": companion_id, "consolidated": True}


@app.post("/api/memory/forget/{companion_id}")
async def forget_memory(companion_id: str):
    if companion_id not in companions:
        raise HTTPException(status_code=404, detail="Companion not found")

    companion = companions[companion_id]
    companion.brain.prune_weak_memories()
    return {"companion_id": companion_id, "pruned": True}


def start_server(host: str = "0.0.0.0", port: int = 8000):
    uvicorn.run(app, host=host, port=port)
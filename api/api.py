"""
FastAPI Server - REST API for MathBuddy
Demonstrates: Agent deployment, API design
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import asyncio
import os
from google import genai

from agents.coordinator import CoordinatorAgent
from agents.progress_monitor import ProgressMonitorAgent
from memory.session_manager import SessionManager
from memory.memory_bank import MemoryBank
from observability.logging_config import configure_logging
from observability.metrics import questions_answered_total, active_sessions_gauge
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response

import structlog

# Configure logging
configure_logging()
logger = structlog.get_logger()

# Initialize FastAPI
app = FastAPI(
    title="MathBuddy AI API",
    description="Adaptive Math Learning System for Children",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
session_manager = SessionManager()
memory_bank = MemoryBank()
client = genai.Client(api_key=os.getenv('GOOGLE_API_KEY', 'your-api-key-here'))
coordinator = CoordinatorAgent(session_manager, memory_bank)
progress_monitor = ProgressMonitorAgent(session_manager, memory_bank)

# Request/Response Models
class StartSessionRequest(BaseModel):
    student_name: str
    grade: int

class AnswerRequest(BaseModel):
    session_id: str
    answer: str

# Startup event
@app.on_event("startup")
async def startup_event():
    logger.info("mathbuddy_api_starting")
    
    # Start progress monitoring loop
    asyncio.create_task(progress_monitor.start_monitoring())
    
    logger.info("mathbuddy_api_started")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("mathbuddy_api_shutting_down")
    progress_monitor.stop_monitoring()

# Health check
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "mathbuddy-ai",
        "version": "1.0.0"
    }

# Metrics endpoint
@app.get("/metrics")
async def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

# Start learning session
@app.post("/api/session/start")
async def start_session(request: StartSessionRequest):
    """Start a new learning session"""
    try:
        result = await coordinator.start_learning_session(
            student_name=request.student_name,
            grade=request.grade
        )
        
        # Update metrics
        active_sessions = await session_manager.get_active_sessions()
        active_sessions_gauge.set(len(active_sessions))
        
        return result
    
    except Exception as e:
        logger.error("start_session_error", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))

# Submit answer
@app.post("/api/session/answer")
async def submit_answer(request: AnswerRequest):
    """Submit an answer to a question"""
    try:
        result = await coordinator.process_answer(
            session_id=request.session_id,
            answer=request.answer
        )
        
        # Update metrics
        questions_answered_total.labels(
            correct=str(result["is_correct"])
        ).inc()
        
        return result
    
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error("submit_answer_error", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))

# Get session status
@app.get("/api/session/{session_id}")
async def get_session_status(session_id: str):
    """Get current session status"""
    session = await session_manager.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return {
        "session_id": session.session_id,
        "student_name": session.student_name,
        "level": session.level,
        "score": session.score,
        "streak": session.streak,
        "total_questions": session.total_questions,
        "correct_answers": session.correct_answers,
        "accuracy": session.accuracy,
        "current_question": session.current_question
    }

# Get student profile
@app.get("/api/student/{student_name}")
async def get_student_profile(student_name: str):
    """Get student learning profile"""
    summary = await memory_bank.get_learning_summary(student_name)
    return summary

# End session
@app.post("/api/session/{session_id}/end")
async def end_session(session_id: str):
    """End a learning session"""
    await session_manager.end_session(session_id)
    
    # Update metrics
    active_sessions = await session_manager.get_active_sessions()
    active_sessions_gauge.set(len(active_sessions))
    
    return {"message": "Session ended successfully"}

# WebSocket for real-time updates
@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket connection for real-time session updates"""
    await websocket.accept()
    
    try:
        while True:
            # Send session updates
            session = await session_manager.get_session(session_id)
            
            if session:
                await websocket.send_json({
                    "type": "session_update",
                    "data": {
                        "level": session.level,
                        "score": session.score,
                        "streak": session.streak,
                        "notifications": session.notifications[-1] if session.notifications else None
                    }
                })
            
            await asyncio.sleep(2)  # Update every 2 seconds
            
    except WebSocketDisconnect:
        logger.info("websocket_disconnected", session_id=session_id)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
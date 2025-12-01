from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid
import structlog

logger = structlog.get_logger()


@dataclass
class LearningSession:
    """Represents an active learning session"""
    session_id: str
    student_name: str
    grade: int
    start_time: datetime
    level: int
    score: int = 0
    streak: int = 0
    current_question: Optional[Dict[str, Any]] = None
    answer_history: List[Dict[str, Any]] = field(default_factory=list)
    notifications: List[Dict[str, Any]] = field(default_factory=list)
    is_active: bool = True
    
    @property
    def total_questions(self) -> int:
        return len(self.answer_history)
    
    @property
    def correct_answers(self) -> int:
        return sum(1 for ans in self.answer_history if ans['is_correct'])
    
    @property
    def accuracy(self) -> float:
        if self.total_questions == 0:
            return 0.0
        return self.correct_answers / self.total_questions
    
    @property
    def avg_time_per_question(self) -> float:
        if not self.answer_history:
            return 0.0
        times = [ans.get('time_taken', 0) for ans in self.answer_history]
        return sum(times) / len(times) if times else 0.0


class SessionManager:
    """Manages learning sessions (in-memory implementation)"""
    
    def __init__(self):
        self.sessions: Dict[str, LearningSession] = {}
        logger.info("session_manager_initialized")
    
    async def create_session(
        self,
        student_name: str,
        grade: int,
        starting_level: int = 1,
        session_id: str = None
    ) -> LearningSession:
        """Create a new learning session"""
        
        if session_id is None:
            session_id = str(uuid.uuid4())
        
        session = LearningSession(
            session_id=session_id,
            student_name=student_name,
            grade=grade,
            start_time=datetime.now(),
            level=starting_level
        )
        
        self.sessions[session_id] = session
        
        logger.info(
            "session_created",
            session_id=session_id,
            student=student_name,
            level=starting_level
        )
        
        return session
    
    async def get_session(self, session_id: str) -> Optional[LearningSession]:
        """Retrieve a session by ID"""
        return self.sessions.get(session_id)
    
    async def update_session(
        self,
        session_id: str,
        **updates
    ) -> LearningSession:
        """Update session attributes"""
        
        session = self.sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        for key, value in updates.items():
            if hasattr(session, key):
                setattr(session, key, value)
        
        logger.info("session_updated", session_id=session_id, updates=list(updates.keys()))
        
        return session
    
    async def record_answer(
        self,
        session_id: str,
        question: Dict[str, Any],
        answer: Any,
        is_correct: bool,
        time_taken: float = 0
    ) -> LearningSession:
        """Record a student's answer"""
        
        session = self.sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        answer_record = {
            "question": question,
            "student_answer": answer,
            "is_correct": is_correct,
            "timestamp": datetime.now(),
            "time_taken": time_taken,
            "level": session.level
        }
        
        session.answer_history.append(answer_record)
        
        # Update score and streak
        if is_correct:
            session.score += 10
            session.streak += 1
        else:
            session.streak = 0
        
        logger.info(
            "answer_recorded",
            session_id=session_id,
            is_correct=is_correct,
            new_score=session.score,
            streak=session.streak
        )
        
        return session
    
    async def add_notification(
        self,
        session_id: str,
        message: str,
        type: str = "info"
    ):
        """Add a notification to the session"""
        
        session = self.sessions.get(session_id)
        if session:
            session.notifications.append({
                "message": message,
                "type": type,
                "timestamp": datetime.now()
            })
    
    async def get_active_sessions(self) -> List[LearningSession]:
        """Get all active sessions"""
        return [s for s in self.sessions.values() if s.is_active]
    
    async def end_session(self, session_id: str):
        """Mark a session as ended"""
        session = self.sessions.get(session_id)
        if session:
            session.is_active = False
            logger.info("session_ended", session_id=session_id)
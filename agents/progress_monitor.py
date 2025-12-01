"""
Progress Monitor Agent - Continuously monitors learning progress
Demonstrates: Loop agent, Long-term memory, Proactive interventions
"""

import asyncio
from typing import Dict, Any, List
from datetime import datetime, timedelta
import structlog

from memory.session_manager import SessionManager
from memory.memory_bank import MemoryBank
from observability.metrics import track_agent_call, gauge_metric

logger = structlog.get_logger()


class ProgressMonitorAgent:
    """
    Loop agent that continuously monitors all active sessions.
    Provides proactive interventions and updates long-term memory.
    """
    
    def __init__(
        self,
        session_manager: SessionManager,
        memory_bank: MemoryBank,
        check_interval: int = 60  # Check every 60 seconds
    ):
        self.session_manager = session_manager
        self.memory_bank = memory_bank
        self.check_interval = check_interval
        self.is_running = False
    
    async def start_monitoring(self):
        """Start the monitoring loop"""
        self.is_running = True
        logger.info("progress_monitor_started", interval=self.check_interval)
        
        while self.is_running:
            try:
                await self._monitor_cycle()
            except Exception as e:
                logger.error("monitoring_error", error=str(e))
            
            await asyncio.sleep(self.check_interval)
    
    def stop_monitoring(self):
        """Stop the monitoring loop"""
        self.is_running = False
        logger.info("progress_monitor_stopped")
    
    @track_agent_call("progress_monitor")
    async def _monitor_cycle(self):
        """Single monitoring cycle"""
        
        active_sessions = await self.session_manager.get_active_sessions()
        
        logger.info(
            "monitoring_cycle",
            active_sessions=len(active_sessions)
        )
        
        # Update metric
        gauge_metric("active_sessions", len(active_sessions))
        
        for session in active_sessions:
            await self._check_session_health(session)
    
    async def _check_session_health(self, session):
        """Check individual session and take action if needed"""
        
        session_id = session.session_id
        
        # Check 1: Session too long (>30 minutes)
        session_duration = (datetime.now() - session.start_time).total_seconds() / 60
        
        if session_duration > 30:
            logger.warning(
                "long_session_detected",
                session_id=session_id,
                duration_minutes=session_duration
            )
            await self._suggest_break(session)
        
        # Check 2: Struggling (multiple wrong answers)
        if len(session.answer_history) >= 5:
            recent_five = session.answer_history[-5:]
            incorrect_count = sum(1 for ans in recent_five if not ans['is_correct'])
            
            if incorrect_count >= 4:
                logger.warning(
                    "student_struggling",
                    session_id=session_id,
                    incorrect_count=incorrect_count
                )
                await self._provide_help(session)
        
        # Check 3: Excellent performance (update memory bank)
        if session.streak >= 10:
            logger.info(
                "high_performance_detected",
                session_id=session_id,
                streak=session.streak
            )
            await self._record_achievement(session)
        
        # Check 4: Update long-term memory every 10 questions
        if len(session.answer_history) % 10 == 0 and len(session.answer_history) > 0:
            await self._update_long_term_memory(session)
    
    async def _suggest_break(self, session):
        """Suggest taking a break"""
        # In production, this would send a notification to the UI
        logger.info(
            "break_suggested",
            session_id=session.session_id,
            student=session.student_name
        )
        
        # Store suggestion in session
        await self.session_manager.add_notification(
            session.session_id,
            "Take a break! You've been learning for a while."
        )
    
    async def _provide_help(self, session):
        """Provide additional help for struggling students"""
        logger.info(
            "help_provided",
            session_id=session.session_id,
            student=session.student_name
        )
        
        # Suggest dropping difficulty or providing hints
        await self.session_manager.add_notification(
            session.session_id,
            message="You're trying hard! Remember, it's okay to take your time and think through each step. 💭",
            type="help_message"
        )

    async def _record_achievement(self, session):
        """Record achievement in memory bank"""
        await self.memory_bank.record_achievement(
            student_name=session.student_name,
            achievement_type="high_streak",
            value=session.streak,
            timestamp=datetime.now()
        )
        
        logger.info(
            "achievement_recorded",
            student=session.student_name,
            achievement="high_streak",
            value=session.streak
        )

    async def _update_long_term_memory(self, session):
        """Update long-term learning patterns"""
        
        # Calculate session statistics
        total_questions = len(session.answer_history)
        correct_answers = sum(1 for ans in session.answer_history if ans['is_correct'])
        accuracy = correct_answers / total_questions if total_questions > 0 else 0
        
        # Store in memory bank
        await self.memory_bank.update_learning_pattern(
            student_name=session.student_name,
            pattern={
                "date": datetime.now().isoformat(),
                "level": session.level,
                "accuracy": accuracy,
                "questions_answered": total_questions,
                "avg_time_per_question": session.avg_time_per_question
            }
        )
        
        logger.info(
            "memory_updated",
            student=session.student_name,
            accuracy=accuracy,
            level=session.level
        )
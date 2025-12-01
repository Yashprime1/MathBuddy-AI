"""
Difficulty Adapter Agent - Dynamically adjusts question difficulty
Demonstrates: Adaptive algorithms, Session state management
"""

from typing import Dict, Any
import structlog

from memory.session_manager import SessionManager
from observability.metrics import track_agent_call

logger = structlog.get_logger()


class DifficultyAdapter:
    """
    Adjusts difficulty based on student performance.
    Implements adaptive learning algorithm.
    """
    
    def __init__(self, session_manager: SessionManager):
        self.session_manager = session_manager
    
    @track_agent_call("difficulty_adapter")
    async def adjust_difficulty(
        self,
        session_id: str,
        is_correct: bool,
        current_level: int
    ) -> int:
        """
        Adjust difficulty level based on performance.
        
        Algorithm:
        - 3 correct in a row → level up
        - 3 incorrect in a row → level down
        - Otherwise → maintain level
        """
        
        session = await self.session_manager.get_session(session_id)
        
        # Get recent performance (last 5 answers)
        recent_answers = session.answer_history[-5:]
        
        if len(recent_answers) < 3:
            logger.info("not_enough_data", level=current_level)
            return current_level
        
        # Check last 3 answers
        last_three = recent_answers[-3:]
        all_correct = all(ans['is_correct'] for ans in last_three)
        all_incorrect = all(not ans['is_correct'] for ans in last_three)
        
        new_level = current_level
        
        if all_correct and current_level < 10:
            new_level = current_level + 1
            logger.info(
                "level_up",
                old_level=current_level,
                new_level=new_level,
                reason="3_correct_in_row"
            )
        elif all_incorrect and current_level > 1:
            new_level = current_level - 1
            logger.info(
                "level_down",
                old_level=current_level,
                new_level=new_level,
                reason="3_incorrect_in_row"
            )
        else:
            logger.info("level_maintained", level=current_level)
        
        # Calculate success rate for observability
        if recent_answers:
            success_rate = sum(1 for a in recent_answers if a['is_correct']) / len(recent_answers)
            logger.info("performance_metrics", success_rate=success_rate, level=new_level)
        
        return new_level
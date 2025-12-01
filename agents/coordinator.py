"""
Main Coordinator Agent - Orchestrates the learning session
Demonstrates: Sequential agents, A2A Protocol, Session management
"""

import os
from typing import Dict, Any, List
from datetime import datetime
import structlog
from google import genai
from google.genai import types

from memory.session_manager import SessionManager
from memory.memory_bank import MemoryBank
from observability.metrics import track_agent_call
from observability.tracing import trace_span

logger = structlog.get_logger()


class CoordinatorAgent:
    """
    Main orchestrator that coordinates all other agents.
    Implements sequential agent pattern and A2A communication.
    """
    
    def __init__(self, session_manager: SessionManager, memory_bank: MemoryBank):
        self.client = genai.Client(api_key=os.getenv('GOOGLE_API_KEY'))
        self.session_manager = session_manager
        self.memory_bank = memory_bank
        self.model_name = "gemini-2.0-flash-exp"
        
        logger.info("coordinator_initialized", model=self.model_name)
    
    @trace_span("coordinator.start_session")
    @track_agent_call("coordinator")
    async def start_learning_session(
        self, 
        student_name: str, 
        grade: int,
        session_id: str = None
    ) -> Dict[str, Any]:
        """
        Starts a new learning session for a student.
        
        Sequential flow:
        1. Load student profile from memory bank
        2. Get recommended starting level
        3. Initialize session
        4. Generate first question
        """
        
        logger.info(
            "session_start_requested",
            student=student_name,
            grade=grade
        )
        
        # Step 1: Load student history from Memory Bank
        student_profile = await self.memory_bank.get_student_profile(student_name)
        
        if student_profile:
            logger.info("returning_student", profile=student_profile)
            starting_level = student_profile.get('last_level', 1)
            learning_style = student_profile.get('learning_style', 'balanced')
        else:
            logger.info("new_student", student=student_name)
            starting_level = 1
            learning_style = 'balanced'
        
        # Step 2: Create session
        session = await self.session_manager.create_session(
            student_name=student_name,
            grade=grade,
            starting_level=starting_level,
            session_id=session_id
        )
        
        # Step 3: Send A2A message to Question Generator
        first_question = await self._request_question_from_agent(
            level=starting_level,
            student_profile=student_profile or {},
            session_id=session.session_id
        )
        
        # Step 4: Update session with first question
        await self.session_manager.update_session(
            session.session_id,
            current_question=first_question
        )
        
        logger.info(
            "session_started",
            session_id=session.session_id,
            starting_level=starting_level
        )
        
        return {
            "session_id": session.session_id,
            "student_name": student_name,
            "level": starting_level,
            "question": first_question,
            "message": f"Welcome back, {student_name}!" if student_profile else f"Hi {student_name}! Let's learn math together! 🎉"
        }
    
    @trace_span("coordinator.process_answer")
    @track_agent_call("coordinator")
    async def process_answer(
        self,
        session_id: str,
        answer: str
    ) -> Dict[str, Any]:
        """
        Process student's answer through the agent pipeline.
        
        Sequential + Parallel flow:
        1. Get current session state
        2. Send to Evaluator Agent (check correctness)
        3. Parallel: Send to Encouragement Coach + Difficulty Adapter
        4. Generate next question
        5. Update session and memory
        """
        
        logger.info("answer_submitted", session_id=session_id, answer=answer)
        
        # Step 1: Get session
        session = await self.session_manager.get_session(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        # Check if current question exists
        if not session.current_question:
            raise ValueError(f"Session {session_id} has no current question. Please start a new session.")
        
        # Step 2: A2A call to Evaluator Agent
        evaluation = await self._request_evaluation(
            question=session.current_question,
            student_answer=answer,
            session_id=session_id
        )
        
        # Ensure evaluation is not None
        if not evaluation:
            raise ValueError("Evaluation failed - evaluator returned None")
        
        # Step 3: Parallel A2A calls
        import asyncio
        
        encouragement_task = asyncio.create_task(
            self._request_encouragement(
                is_correct=evaluation['is_correct'],
                streak=session.streak,
                student_name=session.student_name
            )
        )
        
        difficulty_task = asyncio.create_task(
            self._request_difficulty_adjustment(
                session_id=session_id,
                is_correct=evaluation['is_correct'],
                current_level=session.level
            )
        )
        
        # Wait for parallel agents
        encouragement, new_level = await asyncio.gather(
            encouragement_task,
            difficulty_task
        )
        
        # Step 4: Update session stats
        await self.session_manager.record_answer(
            session_id=session_id,
            question=session.current_question,
            answer=answer,
            is_correct=evaluation['is_correct'],
            time_taken=evaluation.get('time_taken', 0)
        )
        
        # Step 5: Generate next question
        student_profile = await self.memory_bank.get_student_profile(session.student_name)
        # Ensure student_profile is not None
        if student_profile is None:
            student_profile = {}
        
        next_question = await self._request_question_from_agent(
            level=new_level,
            student_profile=student_profile,
            session_id=session_id
        )
        
        # Step 6: Update session with new question and level
        await self.session_manager.update_session(
            session_id,
            current_question=next_question,
            level=new_level
        )
        
        logger.info(
            "answer_processed",
            session_id=session_id,
            correct=evaluation['is_correct'],
            new_level=new_level
        )
        
        return {
            "is_correct": evaluation['is_correct'],
            "correct_answer": evaluation['correct_answer'],
            "explanation": evaluation['explanation'],
            "encouragement": encouragement,
            "next_question": next_question,
            "level": new_level,
            "score": session.score + (10 if evaluation['is_correct'] else 0),
            "streak": session.streak + 1 if evaluation['is_correct'] else 0
        }
    
    # A2A Protocol Methods
    async def _request_question_from_agent(
        self,
        level: int,
        student_profile: Dict,
        session_id: str
    ) -> Dict[str, Any]:
        """A2A: Request question from Question Generator Agent"""
        from agents.question_generator import QuestionGeneratorAgent
        
        generator = QuestionGeneratorAgent(self.client)
        return await generator.generate_question(
            level=level,
            student_profile=student_profile
        )
    
    async def _request_evaluation(
        self,
        question: Dict,
        student_answer: str,
        session_id: str
    ) -> Dict[str, Any]:
        """A2A: Request evaluation from Evaluator Agent"""
        from agents.evaluator import EvaluatorAgent
        
        evaluator = EvaluatorAgent(self.client)
        return await evaluator.evaluate_answer(
            question=question,
            student_answer=student_answer
        )
    
    async def _request_encouragement(
        self,
        is_correct: bool,
        streak: int,
        student_name: str
    ) -> str:
        """A2A: Request encouragement from Coach Agent"""
        from agents.encouragement_coach import EncouragementCoach
        
        try:
            coach = EncouragementCoach(self.client)
            return await coach.generate_encouragement(
                is_correct=is_correct,
                streak=streak,
                student_name=student_name
            )
        except Exception as e:
            # Fallback encouragement if coach fails
            logger.warning("encouragement_coach_failed", error=str(e))
            if is_correct:
                return "Great job! Keep it up! 🌟"
            else:
                return "That's okay! Keep practicing! 💪"
    
    async def _request_difficulty_adjustment(
        self,
        session_id: str,
        is_correct: bool,
        current_level: int
    ) -> int:
        """A2A: Request difficulty adjustment from Adapter Agent"""
        from agents.difficulty_adapter import DifficultyAdapter
        
        adapter = DifficultyAdapter(self.session_manager)
        return await adapter.adjust_difficulty(
            session_id=session_id,
            is_correct=is_correct,
            current_level=current_level
        )
import pytest
from typing import Dict, Any, List
import statistics
import structlog

from agents.coordinator import CoordinatorAgent
from agents.question_generator import QuestionGeneratorAgent
from agents.evaluator import EvaluatorAgent
from memory.session_manager import SessionManager
from memory.memory_bank import MemoryBank

logger = structlog.get_logger()


class AgentEvaluator:
    """Evaluates agent performance and quality"""
    
    def __init__(self):
        self.test_results: List[Dict[str, Any]] = []
    
    async def evaluate_question_quality(
        self,
        generator: QuestionGeneratorAgent,
        num_questions: int = 20
    ) -> Dict[str, Any]:
        """
        Evaluate quality of generated questions.
        
        Metrics:
        - Difficulty progression
        - Answer correctness
        - Variety of operations
        """
        
        logger.info("evaluating_question_quality", num_questions=num_questions)
        
        questions = []
        for level in range(1, 11):
            for _ in range(2):
                question = await generator.generate_question(
                    level=level,
                    student_profile={}
                )
                questions.append(question)
        
        # Check difficulty progression
        difficulties = []
        for i, q in enumerate(questions):
            if i > 0:
                # Difficulty should generally increase or stay same
                prev_level = questions[i-1]['level']
                curr_level = q['level']
                difficulties.append(curr_level >= prev_level)
        
        progression_score = sum(difficulties) / len(difficulties) if difficulties else 0
        
        # Check operation variety
        operations = [q['operation'] for q in questions]
        unique_operations = len(set(operations))
        variety_score = unique_operations / 4  # 4 operations possible
        
        results = {
            "total_questions": len(questions),
            "progression_score": progression_score,
            "variety_score": variety_score,
            "overall_quality": (progression_score + variety_score) / 2
        }
        
        logger.info("question_quality_results", **results)
        
        return results
    
    async def evaluate_evaluator_accuracy(
        self,
        evaluator: EvaluatorAgent
    ) -> Dict[str, Any]:
        """
        Test if evaluator correctly identifies right/wrong answers.
        """
        
        logger.info("evaluating_evaluator_accuracy")
        
        test_cases = [
            {"question": {"question": "5 + 3?", "answer": 8}, "answer": "8", "expected": True},
            {"question": {"question": "5 + 3?", "answer": 8}, "answer": "7", "expected": False},
            {"question": {"question": "10 - 4?", "answer": 6}, "answer": "6", "expected": True},
            {"question": {"question": "10 - 4?", "answer": 6}, "answer": "5", "expected": False},
            {"question": {"question": "3 × 4?", "answer": 12}, "answer": "12", "expected": True},
        ]
        
        correct = 0
        for test in test_cases:
            result = await evaluator.evaluate_answer(
                question=test["question"],
                student_answer=test["answer"]
            )
            if result["is_correct"] == test["expected"]:
                correct += 1
        
        accuracy = correct / len(test_cases)
        
        results = {
            "test_cases": len(test_cases),
            "correct_evaluations": correct,
            "accuracy": accuracy
        }
        
        logger.info("evaluator_accuracy_results", **results)
        
        return results
    
    async def benchmark_agent_performance(
        self,
        coordinator: CoordinatorAgent,
        num_sessions: int = 10
    ) -> Dict[str, Any]:
        """
        Benchmark overall system performance.
        
        Metrics:
        - Average response time
        - Success rate
        - Session completion rate
        """
        
        logger.info("benchmarking_performance", num_sessions=num_sessions)
        
        import time
        import asyncio
        
        response_times = []
        successes = 0
        
        for i in range(num_sessions):
            start = time.time()
            
            try:
                # Start session
                session_result = await coordinator.start_learning_session(
                    student_name=f"test_student_{i}",
                    grade=3
                )
                
                # Answer a few questions
                for _ in range(5):
                    answer_result = await coordinator.process_answer(
                        session_id=session_result["session_id"],
                        answer=str(session_result["question"]["answer"])  # Correct answer
                    )
                
                duration = time.time() - start
                response_times.append(duration)
                successes += 1
                
            except Exception as e:
                logger.error("benchmark_error", error=str(e))
        
        results = {
            "total_sessions": num_sessions,
            "successful_sessions": successes,
            "success_rate": successes / num_sessions,
            "avg_response_time": statistics.mean(response_times) if response_times else 0,
            "median_response_time": statistics.median(response_times) if response_times else 0
        }

        logger.info("benchmark_results", **results)
        return results
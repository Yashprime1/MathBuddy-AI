"""
Evaluator Agent - Evaluates student answers with helpful feedback
Demonstrates: LLM reasoning, Custom tools for validation
"""

from typing import Dict, Any
import structlog
from google import genai
from google.genai import types
from google.genai.errors import ClientError

from observability.metrics import track_agent_call

logger = structlog.get_logger()


class EvaluatorAgent:
    """
    Evaluates student answers and provides constructive feedback.
    Uses LLM for generating child-friendly explanations.
    """
    
    def __init__(self, client: genai.Client):
        self.client = client
        self.model_name = "gemini-2.0-flash-exp"
    
    @track_agent_call("evaluator")
    async def evaluate_answer(
        self,
        question: Dict[str, Any],
        student_answer: str
    ) -> Dict[str, Any]:
        """
        Evaluate the student's answer and provide feedback.
        """
        
        # Validate question is not None
        if not question:
            logger.error("evaluator_received_none_question")
            return {
                "is_correct": False,
                "correct_answer": None,
                "explanation": "Sorry, there was an error with the question. Please try again!",
                "student_answer": student_answer
            }
        
        logger.info(
            "evaluating_answer",
            question=question.get('question', 'Unknown'),
            student_answer=student_answer
        )
        
        # Parse student answer
        try:
            student_numeric = float(student_answer.strip())
        except ValueError:
            return {
                "is_correct": False,
                "correct_answer": question['answer'],
                "explanation": "Please enter a number! 🔢",
                "student_answer": student_answer
            }
        
        correct_answer = question['answer']
        is_correct = abs(student_numeric - correct_answer) < 0.01
        
        # Generate explanation using LLM
        explanation = await self._generate_explanation(
            question=question,
            student_answer=student_numeric,
            correct_answer=correct_answer,
            is_correct=is_correct
        )
        
        logger.info(
            "evaluation_complete",
            is_correct=is_correct,
            correct_answer=correct_answer
        )
        
        return {
            "is_correct": is_correct,
            "correct_answer": correct_answer,
            "explanation": explanation,
            "student_answer": student_numeric
        }
    
    async def _generate_explanation(
        self,
        question: Dict[str, Any],
        student_answer: float,
        correct_answer: float,
        is_correct: bool
    ) -> str:
        """Generate child-friendly explanation using LLM"""
        
        if is_correct:
            explanations = [
                f"Perfect! {question['question']} = {correct_answer} ✨",
                f"You got it! The answer is {correct_answer}! 🎉",
                f"Awesome! {correct_answer} is correct! 🌟"
            ]
            import random
            return random.choice(explanations)
        
        # For incorrect answers, generate helpful explanation
        prompt = f"""
        You are a friendly math tutor for children. A student answered a math question incorrectly.
        
        Question: {question['question']}
        Student's answer: {student_answer}
        Correct answer: {correct_answer}
        
        Provide a kind, encouraging explanation that:
        1. Gently shows the correct answer
        2. Explains WHY that's the answer (show the work)
        3. Encourages them to try again
        
        Keep it simple, friendly, and use emojis. Max 2 sentences.
        """
        
        try:
            response = await self.client.aio.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.7
                )
            )
            
            return response.text.strip()
        except ClientError as e:
            # Handle rate limit and other API errors with fallback explanation
            error_str = str(e)
            if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str or "quota" in error_str.lower():
                logger.warning("api_rate_limit_exceeded", error=str(e), using_fallback=True)
            else:
                logger.error("api_error", error=str(e), using_fallback=True)
            
            # Generate fallback explanation based on question type
            operation = question.get('operation', 'calculation')
            if operation == 'addition':
                return f"The correct answer is {correct_answer}. Try adding the numbers step by step! 💡"
            elif operation == 'subtraction':
                return f"The correct answer is {correct_answer}. Remember to subtract carefully! 💡"
            elif operation == 'multiplication':
                return f"The correct answer is {correct_answer}. Try multiplying the numbers! 💡"
            elif operation == 'division':
                return f"The correct answer is {correct_answer}. Try dividing the numbers! 💡"
            else:
                return f"The correct answer is {correct_answer}. Keep practicing and you'll get it! 💪"
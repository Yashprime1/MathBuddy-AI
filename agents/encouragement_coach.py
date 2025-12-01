"""
Encouragement Coach Agent - Provides motivational feedback
Demonstrates: LLM for personalization, Emotional intelligence
"""

from typing import Dict, Any
import structlog
from google import genai
from google.genai import types
from google.genai.errors import ClientError

from observability.metrics import track_agent_call

logger = structlog.get_logger()


class EncouragementCoach:
    """
    Provides personalized encouragement and motivation.
    Uses LLM to generate age-appropriate, uplifting messages.
    """
    
    def __init__(self, client: genai.Client):
        self.client = client
        self.model_name = "gemini-2.0-flash-exp"
    
    @track_agent_call("encouragement_coach")
    async def generate_encouragement(
        self,
        is_correct: bool,
        streak: int,
        student_name: str
    ) -> str:
        """Generate personalized encouragement"""
        
        logger.info(
            "generating_encouragement",
            is_correct=is_correct,
            streak=streak,
            student=student_name
        )
        
        # For correct answers
        if is_correct:
            if streak >= 5:
                context = f"{student_name} is on a {streak} question streak!"
            else:
                context = f"{student_name} got the answer correct!"
                
            prompt = f"""
            Generate an enthusiastic, encouraging message for a child who just got a math question correct.
            
            Context: {context}
            
            Requirements:
            - Keep it short (1 sentence)
            - Use appropriate emojis
            - Be enthusiastic but not over the top
            - Encourage continued effort
            
            Examples:
            - "Amazing work! You're on fire! 🔥"
            - "Perfect! Keep up the great work! ⭐"
            - "Brilliant! You're getting really good at this! 🌟"
            """
        else:
            # For incorrect answers
            prompt = f"""
            Generate a kind, supportive message for a child who got a math question wrong.
            
            Requirements:
            - Keep it short (1 sentence)
            - Be gentle and encouraging
            - Focus on learning, not failure
            - Use supportive emojis
            
            Examples:
            - "That's okay! Learning takes practice! 💪"
            - "Nice try! You'll get the next one! 🌈"
            - "Don't worry, mistakes help us learn! 📚"
            """
        
        try:
            response = await self.client.aio.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.9,  # Higher temperature for variety
                    max_output_tokens=50
                )
            )
            
            message = response.text.strip()
            
            logger.info("encouragement_generated", message=message)
            
            return message
        except ClientError as e:
            # Handle rate limit and other API errors with fallback messages
            error_str = str(e)
            if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str or "quota" in error_str.lower():
                logger.warning("api_rate_limit_exceeded", error=str(e), using_fallback=True)
                # Fallback encouragement messages
                if is_correct:
                    fallback_messages = [
                        "Great job! Keep it up! 🌟",
                        "Excellent work! You're doing amazing! ⭐",
                        "Perfect! You're on a roll! 🔥"
                    ]
                else:
                    fallback_messages = [
                        "That's okay! Keep practicing! 💪",
                        "Nice try! You'll get it next time! 🌈",
                        "Don't worry, mistakes help us learn! 📚"
                    ]
                import random
                return random.choice(fallback_messages)
            else:
                # For other API errors, log and use fallback
                logger.error("api_error", error=str(e), using_fallback=True)
                if is_correct:
                    return "Great job! Keep it up! 🌟"
                else:
                    return "That's okay! Keep practicing! 💪"
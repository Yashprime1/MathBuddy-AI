"""
Question Generator Agent - Creates adaptive math problems
Demonstrates: LLM-powered agent, Custom tools
"""

import random
import json
from typing import Dict, Any, Optional
import structlog
from google import genai
from google.genai import types
from google.genai.errors import ClientError

from tools.math_tools import MathTools
from observability.metrics import track_agent_call

logger = structlog.get_logger()


class QuestionGeneratorAgent:
    """
    Generates math questions adapted to student's level.
    Uses LLM for creative problem generation and custom tools for validation.
    """
    
    def __init__(self, client: genai.Client):
        self.client = client
        self.math_tools = MathTools()
        self.model_name = "gemini-2.0-flash-exp"
    
    @track_agent_call("question_generator")
    async def generate_question(
        self,
        level: int,
        student_profile: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Generate a math question appropriate for the level.
        
        Levels:
        1-2: Single digit addition/subtraction
        3-4: Double digit addition/subtraction
        5-6: Simple multiplication
        7-8: Division
        9-10: Mixed operations with word problems
        """
        
        # Handle None student_profile
        if student_profile is None:
            student_profile = {}
        
        logger.info("generating_question", level=level)
        
        # Determine operation and difficulty
        operation, num_range = self._get_level_parameters(level)
        
        # For levels 1-8: Generate arithmetic questions
        if level <= 8:
            question_data = self._generate_arithmetic_question(
                operation=operation,
                num_range=num_range,
                level=level
            )
        else:
            # For advanced levels: Use LLM to create word problems
            question_data = await self._generate_word_problem(
                level=level,
                student_profile=student_profile
            )
        
        # Ensure question_data is not None
        if question_data is None:
            logger.error("question_generation_returned_none", level=level)
            # Fallback to a simple arithmetic question
            question_data = self._generate_arithmetic_question(
                operation="addition",
                num_range=(1, 10),
                level=1
            )
        
        logger.info(
            "question_generated",
            level=level,
            operation=question_data.get('operation', 'unknown'),
            difficulty=question_data.get('difficulty', 'standard')
        )
        
        return question_data
    
    def _get_level_parameters(self, level: int) -> tuple:
        """Map level to operation type and number range"""
        
        if level <= 2:
            return "addition", (1, 10)
        elif level <= 4:
            operations = ["addition", "subtraction"]
            return random.choice(operations), (10, 50)
        elif level <= 6:
            operations = ["addition", "subtraction", "multiplication"]
            return random.choice(operations), (5, 12)
        elif level <= 8:
            operations = ["addition", "subtraction", "multiplication", "division"]
            return random.choice(operations), (2, 15)
        else:
            operations = ["addition", "subtraction", "multiplication", "division"]
            return random.choice(operations), (10, 100)
    
    def _generate_arithmetic_question(
        self,
        operation: str,
        num_range: tuple,
        level: int
    ) -> Dict[str, Any]:
        """Generate a basic arithmetic question"""
        
        min_val, max_val = num_range
        
        if operation == "addition":
            num1 = random.randint(min_val, max_val)
            num2 = random.randint(min_val, max_val)
            answer = num1 + num2
            question_text = f"What is {num1} + {num2}?"
            
        elif operation == "subtraction":
            num1 = random.randint(min_val, max_val)
            num2 = random.randint(min_val, num1)  # Ensure positive result
            answer = num1 - num2
            question_text = f"What is {num1} - {num2}?"
            
        elif operation == "multiplication":
            num1 = random.randint(min_val, min(max_val, 12))
            num2 = random.randint(min_val, min(max_val, 12))
            answer = num1 * num2
            question_text = f"What is {num1} × {num2}?"
            
        elif operation == "division":
            num2 = random.randint(max(2, min_val), min(max_val, 12))
            answer = random.randint(min_val, 10)
            num1 = num2 * answer  # Ensure clean division
            question_text = f"What is {num1} ÷ {num2}?"
        else:
            # Default to addition if operation is unknown
            logger.warning("unknown_operation", operation=operation, defaulting_to_addition=True)
            num1 = random.randint(min_val, max_val)
            num2 = random.randint(min_val, max_val)
            answer = num1 + num2
            question_text = f"What is {num1} + {num2}?"
            operation = "addition"
        
        return {
            "question": question_text,
            "answer": answer,
            "operation": operation,
            "level": level,
            "type": "arithmetic",
            "numbers": [num1, num2]
        }
    
    async def _generate_word_problem(
        self,
        level: int,
        student_profile: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Use LLM to generate engaging word problems"""
        
        # Handle None student_profile
        if not student_profile:
            student_profile = {}
        
        interests = student_profile.get('interests', ['animals', 'sports', 'toys'])
        
        prompt = f"""
        Create a fun math word problem for a child at level {level}.
        
        Requirements:
        - Use topics the child likes: {', '.join(interests)}
        - Make it age-appropriate and engaging
        - Include clear question
        - Problem should involve {random.choice(['addition', 'subtraction', 'multiplication'])}
        - Numbers should be between 10 and 50
        
        Format your response as JSON:
        {{
            "story": "The word problem story",
            "question": "The specific question to answer",
            "answer": numeric_answer,
            "operation": "operation_type"
        }}
        """
        
        try:
            response = await self.client.aio.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.8,
                    response_mime_type="application/json"
                )
            )
            
            problem_data = json.loads(response.text)
            
            return {
                "question": f"{problem_data['story']} {problem_data['question']}",
                "answer": problem_data['answer'],
                "operation": problem_data['operation'],
                "level": level,
                "type": "word_problem"
            }
        except ClientError as e:
            # Handle rate limit and other API errors - fallback to arithmetic question
            error_str = str(e)
            if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str or "quota" in error_str.lower():
                logger.warning("api_rate_limit_exceeded", error=str(e), using_fallback=True)
            else:
                logger.error("api_error", error=str(e), using_fallback=True)
            
            # Fallback to arithmetic question generation
            logger.info("falling_back_to_arithmetic", level=level)
            operation, num_range = self._get_level_parameters(level)
            return self._generate_arithmetic_question(
                operation=operation,
                num_range=num_range,
                level=level
            )
        except (json.JSONDecodeError, KeyError) as e:
            # If JSON parsing fails, fallback to arithmetic
            logger.warning("json_parse_error", error=str(e), using_fallback=True)
            operation, num_range = self._get_level_parameters(level)
            return self._generate_arithmetic_question(
                operation=operation,
                num_range=num_range,
                level=level
            )
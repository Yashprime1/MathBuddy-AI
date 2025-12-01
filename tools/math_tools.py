import random
from typing import List, Tuple, Dict, Any
import structlog

logger = structlog.get_logger()


class MathTools:
    """Custom tools for math operations and validation"""
    
    @staticmethod
    def generate_addition_problem(min_val: int, max_val: int) -> Tuple[int, int, int]:
        """Generate an addition problem"""
        num1 = random.randint(min_val, max_val)
        num2 = random.randint(min_val, max_val)
        answer = num1 + num2
        return num1, num2, answer
    
    @staticmethod
    def generate_subtraction_problem(min_val: int, max_val: int) -> Tuple[int, int, int]:
        """Generate a subtraction problem (ensures positive result)"""
        num1 = random.randint(min_val, max_val)
        num2 = random.randint(min_val, num1)
        answer = num1 - num2
        return num1, num2, answer
    
    @staticmethod
    def generate_multiplication_problem(min_val: int, max_val: int) -> Tuple[int, int, int]:
        """Generate a multiplication problem"""
        num1 = random.randint(min_val, min(max_val, 12))
        num2 = random.randint(min_val, min(max_val, 12))
        answer = num1 * num2
        return num1, num2, answer
    
    @staticmethod
    def generate_division_problem(min_val: int, max_val: int) -> Tuple[int, int, int]:
        """Generate a division problem (ensures whole number result)"""
        num2 = random.randint(max(2, min_val), min(max_val, 12))
        answer = random.randint(min_val, 10)
        num1 = num2 * answer
        return num1, num2, answer
    
    @staticmethod
    def validate_answer(correct: float, student: float, tolerance: float = 0.01) -> bool:
        """Validate if student answer is close enough to correct answer"""
        return abs(correct - student) <= tolerance
    
    @staticmethod
    def calculate_difficulty_score(operation: str, num_range: Tuple[int, int]) -> float:
        """Calculate difficulty score for a problem"""
        min_val, max_val = num_range
        
        base_scores = {
            "addition": 1.0,
            "subtraction": 1.2,
            "multiplication": 1.5,
            "division": 2.0
        }
        
        range_multiplier = (max_val - min_val) / 10
        
        return base_scores.get(operation, 1.0) * (1 + range_multiplier * 0.1)
    
    @staticmethod
    def generate_practice_set(
        operation: str,
        level: int,
        count: int = 5
    ) -> List[Dict[str, Any]]:
        """Generate a set of practice problems"""
        problems = []
        
        for _ in range(count):
            if operation == "addition":
                num1, num2, answer = MathTools.generate_addition_problem(
                    level * 5, level * 10
                )
                problem = {
                    "question": f"What is {num1} + {num2}?",
                    "answer": answer,
                    "operation": "addition"
                }
            elif operation == "subtraction":
                num1, num2, answer = MathTools.generate_subtraction_problem(
                    level * 5, level * 10
                )
                problem = {
                    "question": f"What is {num1} - {num2}?",
                    "answer": answer,
                    "operation": "subtraction"
                }
            elif operation == "multiplication":
                num1, num2, answer = MathTools.generate_multiplication_problem(
                    2, min(level + 5, 12)
                )
                problem = {
                    "question": f"What is {num1} × {num2}?",
                    "answer": answer,
                    "operation": "multiplication"
                }
            elif operation == "division":
                num1, num2, answer = MathTools.generate_division_problem(
                    2, min(level + 5, 12)
                )
                problem = {
                    "question": f"What is {num1} ÷ {num2}?",
                    "answer": answer,
                    "operation": "division"
                }
            
            problems.append(problem)
        
        return problems
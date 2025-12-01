from typing import Dict, Any, List, Optional
from datetime import datetime
import json
import structlog

logger = structlog.get_logger()


class MemoryBank:
    """
    Stores long-term learning patterns and student profiles.
    In production, this would use a database.
    """
    
    def __init__(self):
        # In-memory storage (use Redis/PostgreSQL in production)
        self.student_profiles: Dict[str, Dict[str, Any]] = {}
        self.learning_patterns: Dict[str, List[Dict[str, Any]]] = {}
        self.achievements: Dict[str, List[Dict[str, Any]]] = {}
        
        logger.info("memory_bank_initialized")
    
    async def get_student_profile(self, student_name: str) -> Optional[Dict[str, Any]]:
        """Retrieve student profile with learning history"""
        
        profile = self.student_profiles.get(student_name)
        
        if profile:
            logger.info("profile_retrieved", student=student_name, last_level=profile.get('last_level'))
        else:
            logger.info("new_student_profile", student=student_name)
        
        return profile
    
    async def update_student_profile(
        self,
        student_name: str,
        updates: Dict[str, Any]
    ):
        """Update or create student profile"""
        
        if student_name not in self.student_profiles:
            self.student_profiles[student_name] = {
                "name": student_name,
                "created_at": datetime.now().isoformat(),
                "total_sessions": 0,
                "last_level": 1,
                "learning_style": "balanced",
                "interests": []
            }
        
        self.student_profiles[student_name].update(updates)
        self.student_profiles[student_name]["last_updated"] = datetime.now().isoformat()
        
        logger.info("profile_updated", student=student_name, updates=list(updates.keys()))
    
    async def update_learning_pattern(
        self,
        student_name: str,
        pattern: Dict[str, Any]
    ):
        """Store a learning pattern observation"""
        
        if student_name not in self.learning_patterns:
            self.learning_patterns[student_name] = []
        
        self.learning_patterns[student_name].append({
            **pattern,
            "recorded_at": datetime.now().isoformat()
        })
        
        # Keep only last 50 patterns
        self.learning_patterns[student_name] = self.learning_patterns[student_name][-50:]
        
        logger.info("learning_pattern_stored", student=student_name)
        
        # Update profile with insights
        await self._analyze_and_update_profile(student_name)
    
    async def _analyze_and_update_profile(self, student_name: str):
        """Analyze patterns and update student profile with insights"""
        
        patterns = self.learning_patterns.get(student_name, [])
        
        if len(patterns) < 5:
            return
        
        # Calculate average accuracy
        recent_patterns = patterns[-10:]
        avg_accuracy = sum(p.get('accuracy', 0) for p in recent_patterns) / len(recent_patterns)
        
        # Determine learning style
        if avg_accuracy > 0.8:
            learning_style = "fast_learner"
        elif avg_accuracy > 0.6:
            learning_style = "steady_progress"
        else:
            learning_style = "needs_support"
        
        # Get highest level reached
        max_level = max(p.get('level', 1) for p in patterns)
        
        await self.update_student_profile(student_name, {
            "last_level": max_level,
            "avg_accuracy": avg_accuracy,
            "learning_style": learning_style,
            "total_questions_answered": sum(p.get('questions_answered', 0) for p in patterns)
        })
    
    async def record_achievement(
        self,
        student_name: str,
        achievement_type: str,
        value: Any,
        timestamp: datetime
    ):
        """Record a student achievement"""
        
        if student_name not in self.achievements:
            self.achievements[student_name] = []
        
        achievement = {
            "type": achievement_type,
            "value": value,
            "timestamp": timestamp.isoformat()
        }
        
        self.achievements[student_name].append(achievement)
        
        logger.info(
            "achievement_recorded",
            student=student_name,
            type=achievement_type,
            value=value
        )
    
    async def get_achievements(self, student_name: str) -> List[Dict[str, Any]]:
        """Get all achievements for a student"""
        return self.achievements.get(student_name, [])
    
    async def get_learning_summary(self, student_name: str) -> Dict[str, Any]:
        """Generate a comprehensive learning summary"""
        
        profile = await self.get_student_profile(student_name)
        patterns = self.learning_patterns.get(student_name, [])
        achievements = await self.get_achievements(student_name)
        
        if not profile:
            return {"status": "no_data"}
        
        return {
            "student_name": student_name,
            "profile": profile,
            "recent_patterns": patterns[-5:],
            "total_achievements": len(achievements),
            "achievements": achievements,
            "summary": {
                "total_sessions": profile.get('total_sessions', 0),
                "current_level": profile.get('last_level', 1),
                "avg_accuracy": profile.get('avg_accuracy', 0),
                "learning_style": profile.get('learning_style', 'unknown')
            }
        }
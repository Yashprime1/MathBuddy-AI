from prometheus_client import Counter, Histogram, Gauge, Summary
import time
from functools import wraps
import structlog

logger = structlog.get_logger()

# Define metrics
agent_calls_total = Counter(
    'agent_calls_total',
    'Total number of agent calls',
    ['agent_name']
)

agent_duration_seconds = Histogram(
    'agent_duration_seconds',
    'Agent execution duration in seconds',
    ['agent_name']
)

active_sessions_gauge = Gauge(
    'active_sessions',
    'Number of currently active learning sessions'
)

questions_answered_total = Counter(
    'questions_answered_total',
    'Total questions answered',
    ['correct']
)

student_level_gauge = Gauge(
    'student_current_level',
    'Current level of student',
    ['student_name']
)


def track_agent_call(agent_name: str):
    """Decorator to track agent calls"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            agent_calls_total.labels(agent_name=agent_name).inc()
            
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                agent_duration_seconds.labels(agent_name=agent_name).observe(duration)
                
                logger.info(
                    "agent_call_completed",
                    agent=agent_name,
                    duration=duration
                )
                
                return result
            except Exception as e:
                logger.error(
                    "agent_call_failed",
                    agent=agent_name,
                    error=str(e)
                )
                raise
        
        return wrapper
    return decorator


def gauge_metric(metric_name: str, value: float, labels: dict = None):
    """Update a gauge metric"""
    if metric_name == "active_sessions":
        active_sessions_gauge.set(value)
    elif metric_name == "student_level" and labels:
        student_level_gauge.labels(**labels).set(value)
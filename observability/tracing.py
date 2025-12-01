from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
from functools import wraps
import structlog
import os
import sys

logger = structlog.get_logger()

# Set up tracing
trace.set_tracer_provider(TracerProvider())
tracer = trace.get_tracer(__name__)

# Add console exporter only if ENABLE_TRACING_CONSOLE is set
# This prevents tracing output from interfering with interactive demos
# By default, console export is disabled to avoid cluttering stdout
if os.getenv("ENABLE_TRACING_CONSOLE", "false").lower() == "true":
    # Use stderr for console export to avoid interfering with stdout (user input)
    span_processor = BatchSpanProcessor(ConsoleSpanExporter(out=sys.stderr))
    trace.get_tracer_provider().add_span_processor(span_processor)
    logger.info("console_tracing_enabled")


def trace_span(span_name: str):
    """Decorator to add tracing to functions"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            with tracer.start_as_current_span(span_name) as span:
                # Add attributes
                span.set_attribute("function", func.__name__)
                
                try:
                    result = await func(*args, **kwargs)
                    span.set_attribute("status", "success")
                    return result
                except Exception as e:
                    span.set_attribute("status", "error")
                    span.set_attribute("error.message", str(e))
                    raise
        
        return wrapper
    return decorator
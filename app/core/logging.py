"""
Structured logging module for request correlation and audit trails.
"""

import logging
import uuid
import json
from typing import Any, Dict, Optional
from contextvars import ContextVar
from datetime import datetime

# Context variable for storing request ID across async calls
request_id_contextvar: ContextVar[str] = ContextVar('request_id', default='')


class CorrelatedFormatter(logging.Formatter):
    """Formatter that includes request ID in all log records."""

    def format(self, record: logging.LogRecord) -> str:
        request_id = request_id_contextvar.get()
        
        log_data = {
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'request_id': request_id or 'no-request',
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)
        
        # Add extra fields
        if hasattr(record, 'extra_fields'):
            log_data.update(record.extra_fields)
        
        return json.dumps(log_data)


def setup_structured_logging(level=logging.INFO) -> None:
    """Configure structured logging for the application."""
    
    # Remove existing handlers
    root_logger = logging.getLogger()
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Create console handler with formatted output
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    
    formatter = CorrelatedFormatter()
    console_handler.setFormatter(formatter)
    
    # Configure root logger
    root_logger.setLevel(level)
    root_logger.addHandler(console_handler)
    
    # Suppress overly verbose third-party loggers
    logging.getLogger('uvicorn.access').setLevel(logging.WARNING)
    logging.getLogger('sqlalchemy.engine').setLevel(logging.WARNING)


def generate_request_id() -> str:
    """Generate a unique request ID."""
    return str(uuid.uuid4())[:8]


def set_request_id(request_id: Optional[str] = None) -> str:
    """Set the request ID for the current context."""
    if request_id is None:
        request_id = generate_request_id()
    request_id_contextvar.set(request_id)
    return request_id


def get_request_id() -> str:
    """Get the current request ID."""
    return request_id_contextvar.get()


def get_request_logger(name: str) -> logging.LoggerAdapter:
    """Get a logger adapter with request ID context."""
    logger = logging.getLogger(name)
    return logger

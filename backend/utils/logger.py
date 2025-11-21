import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from backend.config import settings


def setup_logging():
    """Configure application logging"""
    
    # Create logs directory
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.log_level))
    
    # Remove existing handlers
    root_logger.handlers = []
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, settings.log_level))
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)
    
    # File handler for all logs
    file_handler = RotatingFileHandler(
        log_dir / "app.log",
        maxBytes=10485760,  # 10MB
        backupCount=5
    )
    file_handler.setLevel(logging.INFO)
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s - [%(filename)s:%(lineno)d]',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(file_formatter)
    root_logger.addHandler(file_handler)
    
    # Error handler for errors only
    error_handler = RotatingFileHandler(
        log_dir / "error.log",
        maxBytes=10485760,
        backupCount=5
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(file_formatter)
    root_logger.addHandler(error_handler)
    
    # Agent logs
    agent_handler = RotatingFileHandler(
        log_dir / "agents.log",
        maxBytes=10485760,
        backupCount=5
    )
    agent_handler.setLevel(logging.INFO)
    agent_handler.setFormatter(file_formatter)
    
    # Add agent handler to agent loggers
    for agent_name in ['IndexingAgent', 'RouterAgent', 'RetrievalAgent', 'SynthesisAgent']:
        agent_logger = logging.getLogger(f'backend.agents.{agent_name.lower()}')
        agent_logger.addHandler(agent_handler)
    
    logging.info("Logging configured successfully")
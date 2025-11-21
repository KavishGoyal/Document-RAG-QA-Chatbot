"""
FastAPI routes and schemas
"""

from .routes import router
from . import schemas

__all__ = [
    'router',
    'schemas'
]
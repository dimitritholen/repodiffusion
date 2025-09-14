"""
State management and persistence for Repo Diffusion.

This module provides local-first state persistence for tracking
project generation progress, session management, and configuration.
"""

from .exceptions import StateError, StateNotFoundError
from .manager import StateManager
from .models import GenerationSession, ProjectState

__all__ = [
    "GenerationSession",
    "ProjectState",
    "StateError",
    "StateManager",
    "StateNotFoundError",
]


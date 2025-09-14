"""
Application type registry system.

This module provides centralized management of application types,
including registration, validation, and metadata retrieval.
"""

from .registry import ApplicationTypeRegistry, ApplicationTypeInfo, ApplicationStatus, get_registry
from .exceptions import (
    ApplicationTypeNotFoundError,
    InvalidApplicationTypeError,
    ApplicationTypeAlreadyRegisteredError,
    RegistryError,
)

__all__ = [
    "ApplicationTypeRegistry",
    "ApplicationTypeInfo",
    "ApplicationStatus",
    "get_registry",
    "ApplicationTypeNotFoundError",
    "InvalidApplicationTypeError",
    "ApplicationTypeAlreadyRegisteredError",
    "RegistryError",
]
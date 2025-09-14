"""
Application type registry system.

This module provides centralized management of application types,
including registration, validation, and metadata retrieval.
"""

from .exceptions import (
    ApplicationTypeAlreadyRegisteredError,
    ApplicationTypeNotFoundError,
    InvalidApplicationTypeError,
    RegistryError,
)
from .registry import (
    ApplicationStatus,
    ApplicationTypeInfo,
    ApplicationTypeRegistry,
    get_registry,
)

__all__ = [
    "ApplicationStatus",
    "ApplicationTypeAlreadyRegisteredError",
    "ApplicationTypeInfo",
    "ApplicationTypeNotFoundError",
    "ApplicationTypeRegistry",
    "InvalidApplicationTypeError",
    "RegistryError",
    "get_registry",
]

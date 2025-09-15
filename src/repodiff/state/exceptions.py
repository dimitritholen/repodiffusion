"""
Exceptions for state management operations.
"""


class StateError(Exception):
    """Base exception for state management errors."""

    pass


class StateNotFoundError(StateError):
    """Raised when requested state data is not found."""

    pass


class StateValidationError(StateError):
    """Raised when state data fails validation."""

    pass


class StatePersistenceError(StateError):
    """Raised when state persistence operations fail."""

    pass

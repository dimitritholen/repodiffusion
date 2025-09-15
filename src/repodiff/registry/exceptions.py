"""
Registry system exceptions.
"""


class RegistryError(Exception):
    """Base exception for registry-related errors."""

    pass


class ApplicationTypeNotFoundError(RegistryError):
    """Raised when an application type is not found in the registry."""

    pass


class InvalidApplicationTypeError(RegistryError):
    """Raised when an application type is invalid or malformed."""

    pass


class ApplicationTypeAlreadyRegisteredError(RegistryError):
    """Raised when attempting to register an application type that already exists."""

    pass

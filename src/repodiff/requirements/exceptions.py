"""
Custom exceptions for requirements parsing and analysis.
"""


class RequirementsParsingError(Exception):
    """Raised when requirements text cannot be parsed."""

    pass


class ApplicationTypeDetectionError(Exception):
    """Raised when application type cannot be determined."""

    pass


class InvalidRequirementsError(Exception):
    """Raised when requirements are malformed or invalid."""

    pass

"""
Exception hierarchy for LLM integration.

This module defines a comprehensive set of exceptions for handling
various error conditions in LLM operations, following clean architecture
and single responsibility principles.
"""

from typing import Any, Dict, Optional


class LLMException(Exception):
    """
    Base exception for all LLM-related errors.

    Provides a foundation for all LLM exceptions with optional
    error code and additional context information.
    """

    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> None:
        """Initialize LLM exception with message, code, and context."""
        super().__init__(message)
        self.error_code = error_code
        self.context = context or {}

    def __str__(self) -> str:
        """String representation with optional error code."""
        if self.error_code:
            return f"[{self.error_code}] {super().__str__()}"
        return super().__str__()


class OllamaConnectionError(LLMException):
    """
    Exception raised when connection to Ollama server fails.

    This includes network connectivity issues, server unavailability,
    and authentication problems.
    """

    def __init__(
        self,
        message: str = "Failed to connect to Ollama server",
        base_url: Optional[str] = None,
        timeout: Optional[int] = None,
        original_error: Optional[Exception] = None
    ) -> None:
        """Initialize connection error with connection details."""
        context = {
            "base_url": base_url,
            "timeout": timeout,
            "original_error": str(original_error) if original_error else None
        }
        super().__init__(message, "OLLAMA_CONNECTION_ERROR", context)
        self.base_url = base_url
        self.timeout = timeout
        self.original_error = original_error


class OllamaModelNotFoundError(LLMException):
    """
    Exception raised when requested model is not available.

    This occurs when attempting to use a model that hasn't been
    pulled or doesn't exist in the Ollama registry.
    """

    def __init__(
        self,
        model_name: str,
        available_models: Optional[list[str]] = None
    ) -> None:
        """Initialize model not found error with model information."""
        message = f"Model '{model_name}' not found"
        if available_models:
            message += f". Available models: {', '.join(available_models)}"

        context = {
            "requested_model": model_name,
            "available_models": available_models or []
        }
        super().__init__(message, "OLLAMA_MODEL_NOT_FOUND", context)
        self.model_name = model_name
        self.available_models = available_models or []


class OllamaResponseError(LLMException):
    """
    Exception raised when Ollama API returns an error response.

    This includes HTTP errors, malformed responses, and
    server-side processing errors.
    """

    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        response_body: Optional[str] = None,
        request_id: Optional[str] = None
    ) -> None:
        """Initialize response error with HTTP details."""
        context = {
            "status_code": status_code,
            "response_body": response_body,
            "request_id": request_id
        }
        super().__init__(message, "OLLAMA_RESPONSE_ERROR", context)
        self.status_code = status_code
        self.response_body = response_body
        self.request_id = request_id


class OllamaTimeoutError(LLMException):
    """
    Exception raised when Ollama request times out.

    This occurs when operations exceed the configured timeout
    duration, typically for long-running generation tasks.
    """

    def __init__(
        self,
        timeout_seconds: int,
        operation: Optional[str] = None
    ) -> None:
        """Initialize timeout error with timing information."""
        message = f"Operation timed out after {timeout_seconds} seconds"
        if operation:
            message = f"{operation} timed out after {timeout_seconds} seconds"

        context = {
            "timeout_seconds": timeout_seconds,
            "operation": operation
        }
        super().__init__(message, "OLLAMA_TIMEOUT_ERROR", context)
        self.timeout_seconds = timeout_seconds
        self.operation = operation


class OllamaConfigurationError(LLMException):
    """
    Exception raised when LLM configuration is invalid.

    This includes invalid URLs, malformed settings, and
    incompatible configuration combinations.
    """

    def __init__(
        self,
        message: str,
        config_key: Optional[str] = None,
        config_value: Optional[Any] = None
    ) -> None:
        """Initialize configuration error with config details."""
        context = {
            "config_key": config_key,
            "config_value": str(config_value) if config_value is not None else None
        }
        super().__init__(message, "OLLAMA_CONFIG_ERROR", context)
        self.config_key = config_key
        self.config_value = config_value


class OllamaModelBusyError(LLMException):
    """
    Exception raised when requested model is busy processing other requests.

    This can occur when Ollama has limited resources and cannot
    handle concurrent requests for the same model.
    """

    def __init__(
        self,
        model_name: str,
        estimated_wait_seconds: Optional[int] = None
    ) -> None:
        """Initialize model busy error with wait information."""
        message = f"Model '{model_name}' is currently busy"
        if estimated_wait_seconds:
            message += f". Estimated wait time: {estimated_wait_seconds} seconds"

        context = {
            "model_name": model_name,
            "estimated_wait_seconds": estimated_wait_seconds
        }
        super().__init__(message, "OLLAMA_MODEL_BUSY", context)
        self.model_name = model_name
        self.estimated_wait_seconds = estimated_wait_seconds


class OllamaInvalidResponseError(LLMException):
    """
    Exception raised when Ollama response cannot be parsed or is malformed.

    This occurs when the API returns unexpected data structures
    or invalid JSON responses.
    """

    def __init__(
        self,
        message: str = "Invalid response format from Ollama API",
        response_data: Optional[Any] = None,
        expected_format: Optional[str] = None
    ) -> None:
        """Initialize invalid response error with response details."""
        context = {
            "response_data": str(response_data) if response_data is not None else None,
            "expected_format": expected_format
        }
        super().__init__(message, "OLLAMA_INVALID_RESPONSE", context)
        self.response_data = response_data
        self.expected_format = expected_format


class LLMServiceError(LLMException):
    """
    Exception raised for high-level LLM service operation failures.

    This covers business logic errors in the LLM service layer,
    such as prompt engineering failures or generation quality issues.
    """

    def __init__(
        self,
        message: str,
        operation: Optional[str] = None,
        service_context: Optional[Dict[str, Any]] = None
    ) -> None:
        """Initialize service error with operation details."""
        context = service_context or {}
        if operation:
            context["operation"] = operation

        super().__init__(message, "LLM_SERVICE_ERROR", context)
        self.operation = operation
        self.service_context = service_context or {}

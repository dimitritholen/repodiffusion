"""
Unit tests for LLM exception hierarchy.

Tests exception creation, inheritance, context handling,
and string representations.
"""


from repodiff.llm.exceptions import (
    LLMException,
    LLMServiceError,
    OllamaConfigurationError,
    OllamaConnectionError,
    OllamaInvalidResponseError,
    OllamaModelBusyError,
    OllamaModelNotFoundError,
    OllamaResponseError,
    OllamaTimeoutError,
)


class TestLLMException:
    """Test base LLMException functionality."""

    def test_basic_exception(self) -> None:
        """Test basic exception creation."""
        exc = LLMException("Test message")

        assert str(exc) == "Test message"
        assert exc.error_code is None
        assert exc.context == {}

    def test_exception_with_code(self) -> None:
        """Test exception with error code."""
        exc = LLMException("Test message", error_code="TEST_ERROR")

        assert str(exc) == "[TEST_ERROR] Test message"
        assert exc.error_code == "TEST_ERROR"
        assert exc.context == {}

    def test_exception_with_context(self) -> None:
        """Test exception with context information."""
        context = {"key": "value", "number": 42}
        exc = LLMException("Test message", context=context)

        assert str(exc) == "Test message"
        assert exc.error_code is None
        assert exc.context == context

    def test_exception_with_code_and_context(self) -> None:
        """Test exception with both error code and context."""
        context = {"operation": "test"}
        exc = LLMException("Test message", "TEST_CODE", context)

        assert str(exc) == "[TEST_CODE] Test message"
        assert exc.error_code == "TEST_CODE"
        assert exc.context == context

    def test_inheritance_from_exception(self) -> None:
        """Test that LLMException inherits from Exception."""
        exc = LLMException("Test")
        assert isinstance(exc, Exception)


class TestOllamaConnectionError:
    """Test OllamaConnectionError specific functionality."""

    def test_basic_connection_error(self) -> None:
        """Test basic connection error creation."""
        exc = OllamaConnectionError()

        assert "Failed to connect to Ollama server" in str(exc)
        assert exc.error_code == "OLLAMA_CONNECTION_ERROR"
        assert isinstance(exc, LLMException)

    def test_custom_message(self) -> None:
        """Test connection error with custom message."""
        exc = OllamaConnectionError("Custom connection error")

        assert "Custom connection error" in str(exc)
        assert exc.error_code == "OLLAMA_CONNECTION_ERROR"

    def test_with_connection_details(self) -> None:
        """Test connection error with connection details."""
        original_error = ConnectionRefusedError("Connection refused")
        exc = OllamaConnectionError(
            "Failed to connect",
            base_url="http://localhost:11434",
            timeout=60,
            original_error=original_error,
        )

        assert exc.base_url == "http://localhost:11434"
        assert exc.timeout == 60
        assert exc.original_error == original_error
        assert exc.context["base_url"] == "http://localhost:11434"
        assert exc.context["timeout"] == 60
        assert "Connection refused" in exc.context["original_error"]

    def test_context_preservation(self) -> None:
        """Test that context is properly set."""
        exc = OllamaConnectionError(
            base_url="http://test:8080",
            timeout=30,
        )

        assert exc.context["base_url"] == "http://test:8080"
        assert exc.context["timeout"] == 30
        assert exc.context["original_error"] is None


class TestOllamaModelNotFoundError:
    """Test OllamaModelNotFoundError functionality."""

    def test_model_not_found_basic(self) -> None:
        """Test basic model not found error."""
        exc = OllamaModelNotFoundError("nonexistent-model")

        assert "Model 'nonexistent-model' not found" in str(exc)
        assert exc.error_code == "OLLAMA_MODEL_NOT_FOUND"
        assert exc.model_name == "nonexistent-model"
        assert exc.available_models == []

    def test_model_not_found_with_available_models(self) -> None:
        """Test model not found with available models list."""
        available = ["model1", "model2", "model3"]
        exc = OllamaModelNotFoundError("missing-model", available)

        error_str = str(exc)
        assert "Model 'missing-model' not found" in error_str
        assert "model1, model2, model3" in error_str
        assert exc.model_name == "missing-model"
        assert exc.available_models == available

    def test_context_includes_model_info(self) -> None:
        """Test that context includes model information."""
        available = ["model1", "model2"]
        exc = OllamaModelNotFoundError("missing", available)

        assert exc.context["requested_model"] == "missing"
        assert exc.context["available_models"] == available


class TestOllamaResponseError:
    """Test OllamaResponseError functionality."""

    def test_basic_response_error(self) -> None:
        """Test basic response error creation."""
        exc = OllamaResponseError("API error occurred")

        assert "API error occurred" in str(exc)
        assert exc.error_code == "OLLAMA_RESPONSE_ERROR"
        assert exc.status_code is None
        assert exc.response_body is None

    def test_response_error_with_http_details(self) -> None:
        """Test response error with HTTP details."""
        exc = OllamaResponseError(
            "HTTP error",
            status_code=404,
            response_body='{"error": "Not found"}',
            request_id="req-123",
        )

        assert exc.status_code == 404
        assert exc.response_body == '{"error": "Not found"}'
        assert exc.request_id == "req-123"
        assert exc.context["status_code"] == 404
        assert exc.context["response_body"] == '{"error": "Not found"}'
        assert exc.context["request_id"] == "req-123"


class TestOllamaTimeoutError:
    """Test OllamaTimeoutError functionality."""

    def test_basic_timeout_error(self) -> None:
        """Test basic timeout error creation."""
        exc = OllamaTimeoutError(60)

        assert "Operation timed out after 60 seconds" in str(exc)
        assert exc.error_code == "OLLAMA_TIMEOUT_ERROR"
        assert exc.timeout_seconds == 60
        assert exc.operation is None

    def test_timeout_error_with_operation(self) -> None:
        """Test timeout error with operation name."""
        exc = OllamaTimeoutError(30, "generate")

        assert "generate timed out after 30 seconds" in str(exc)
        assert exc.timeout_seconds == 30
        assert exc.operation == "generate"
        assert exc.context["timeout_seconds"] == 30
        assert exc.context["operation"] == "generate"


class TestOllamaConfigurationError:
    """Test OllamaConfigurationError functionality."""

    def test_basic_config_error(self) -> None:
        """Test basic configuration error."""
        exc = OllamaConfigurationError("Invalid configuration")

        assert "Invalid configuration" in str(exc)
        assert exc.error_code == "OLLAMA_CONFIG_ERROR"
        assert exc.config_key is None
        assert exc.config_value is None

    def test_config_error_with_details(self) -> None:
        """Test configuration error with config details."""
        exc = OllamaConfigurationError(
            "Invalid timeout value",
            config_key="timeout",
            config_value=-1,
        )

        assert exc.config_key == "timeout"
        assert exc.config_value == -1
        assert exc.context["config_key"] == "timeout"
        assert exc.context["config_value"] == "-1"  # Converted to string


class TestOllamaModelBusyError:
    """Test OllamaModelBusyError functionality."""

    def test_basic_model_busy_error(self) -> None:
        """Test basic model busy error."""
        exc = OllamaModelBusyError("test-model")

        assert "Model 'test-model' is currently busy" in str(exc)
        assert exc.error_code == "OLLAMA_MODEL_BUSY"
        assert exc.model_name == "test-model"
        assert exc.estimated_wait_seconds is None

    def test_model_busy_error_with_wait_time(self) -> None:
        """Test model busy error with estimated wait time."""
        exc = OllamaModelBusyError("test-model", 30)

        error_str = str(exc)
        assert "Model 'test-model' is currently busy" in error_str
        assert "Estimated wait time: 30 seconds" in error_str
        assert exc.model_name == "test-model"
        assert exc.estimated_wait_seconds == 30
        assert exc.context["estimated_wait_seconds"] == 30


class TestOllamaInvalidResponseError:
    """Test OllamaInvalidResponseError functionality."""

    def test_basic_invalid_response_error(self) -> None:
        """Test basic invalid response error."""
        exc = OllamaInvalidResponseError()

        assert "Invalid response format from Ollama API" in str(exc)
        assert exc.error_code == "OLLAMA_INVALID_RESPONSE"
        assert exc.response_data is None
        assert exc.expected_format is None

    def test_invalid_response_error_with_details(self) -> None:
        """Test invalid response error with response details."""
        response_data = {"malformed": "data"}
        exc = OllamaInvalidResponseError(
            "Malformed JSON response",
            response_data=response_data,
            expected_format="valid JSON",
        )

        assert "Malformed JSON response" in str(exc)
        assert exc.response_data == response_data
        assert exc.expected_format == "valid JSON"
        assert exc.context["response_data"] == str(response_data)
        assert exc.context["expected_format"] == "valid JSON"


class TestLLMServiceError:
    """Test LLMServiceError functionality."""

    def test_basic_service_error(self) -> None:
        """Test basic service error creation."""
        exc = LLMServiceError("Service operation failed")

        assert "Service operation failed" in str(exc)
        assert exc.error_code == "LLM_SERVICE_ERROR"
        assert exc.operation is None
        assert exc.service_context == {}

    def test_service_error_with_operation(self) -> None:
        """Test service error with operation details."""
        service_context = {"model": "test-model", "prompt_length": 100}
        exc = LLMServiceError(
            "Generation failed",
            operation="generate_code",
            service_context=service_context,
        )

        assert exc.operation == "generate_code"
        assert exc.service_context == service_context
        assert exc.context["operation"] == "generate_code"
        assert "model" in exc.context
        assert "prompt_length" in exc.context

    def test_service_error_context_merging(self) -> None:
        """Test that service context is merged into main context."""
        service_context = {"key1": "value1", "key2": "value2"}
        exc = LLMServiceError(
            "Test error",
            operation="test_op",
            service_context=service_context,
        )

        assert exc.context["operation"] == "test_op"
        assert exc.context["key1"] == "value1"
        assert exc.context["key2"] == "value2"


class TestExceptionInheritance:
    """Test exception inheritance hierarchy."""

    def test_all_exceptions_inherit_from_llm_exception(self) -> None:
        """Test that all LLM exceptions inherit from LLMException."""
        exceptions_to_test = [
            OllamaConnectionError("test"),
            OllamaModelNotFoundError("test"),
            OllamaResponseError("test"),
            OllamaTimeoutError(60),
            OllamaConfigurationError("test"),
            OllamaModelBusyError("test"),
            OllamaInvalidResponseError("test"),
            LLMServiceError("test"),
        ]

        for exc in exceptions_to_test:
            assert isinstance(exc, LLMException)
            assert isinstance(exc, Exception)

    def test_all_exceptions_have_error_codes(self) -> None:
        """Test that all LLM exceptions have proper error codes."""
        expected_codes = {
            OllamaConnectionError: "OLLAMA_CONNECTION_ERROR",
            OllamaModelNotFoundError: "OLLAMA_MODEL_NOT_FOUND",
            OllamaResponseError: "OLLAMA_RESPONSE_ERROR",
            OllamaTimeoutError: "OLLAMA_TIMEOUT_ERROR",
            OllamaConfigurationError: "OLLAMA_CONFIG_ERROR",
            OllamaModelBusyError: "OLLAMA_MODEL_BUSY",
            OllamaInvalidResponseError: "OLLAMA_INVALID_RESPONSE",
            LLMServiceError: "LLM_SERVICE_ERROR",
        }

        for exc_class, expected_code in expected_codes.items():
            if exc_class == OllamaTimeoutError:
                exc = exc_class(60)
            elif exc_class == OllamaModelNotFoundError:
                exc = exc_class("test")
            else:
                exc = exc_class("test message")

            assert exc.error_code == expected_code

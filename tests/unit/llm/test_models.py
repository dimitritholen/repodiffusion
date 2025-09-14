"""
Unit tests for LLM data models.

Tests validate Pydantic model behavior, validation rules,
and data transformation logic.
"""

from datetime import datetime

import pytest
from pydantic import ValidationError

from repodiff.llm.models import (
    GenerationRequest,
    GenerationResponse,
    HealthCheckResponse,
    LLMConfig,
    OllamaModel,
    OllamaModelsResponse,
    OllamaRequest,
    OllamaResponse,
)


class TestLLMConfig:
    """Test LLMConfig model validation and defaults."""

    def test_default_values(self) -> None:
        """Test default configuration values."""
        config = LLMConfig()

        assert config.base_url == "http://localhost:11434"
        assert config.timeout == 60
        assert config.default_model == "codellama"
        assert config.max_retries == 3

    def test_custom_values(self) -> None:
        """Test configuration with custom values."""
        config = LLMConfig(
            base_url="http://custom-host:8080",
            timeout=120,
            default_model="custom-model",
            max_retries=5,
        )

        assert config.base_url == "http://custom-host:8080"
        assert config.timeout == 120
        assert config.default_model == "custom-model"
        assert config.max_retries == 5

    def test_base_url_validation(self) -> None:
        """Test base_url trailing slash removal."""
        config = LLMConfig(base_url="http://localhost:11434/")
        assert config.base_url == "http://localhost:11434"

        config = LLMConfig(base_url="http://localhost:11434//")
        assert config.base_url == "http://localhost:11434"

    def test_timeout_validation(self) -> None:
        """Test timeout value constraints."""
        # Valid values
        LLMConfig(timeout=1)
        LLMConfig(timeout=300)

        # Invalid values
        with pytest.raises(ValidationError):
            LLMConfig(timeout=0)

        with pytest.raises(ValidationError):
            LLMConfig(timeout=301)

    def test_max_retries_validation(self) -> None:
        """Test max_retries value constraints."""
        # Valid values
        LLMConfig(max_retries=0)
        LLMConfig(max_retries=10)

        # Invalid values
        with pytest.raises(ValidationError):
            LLMConfig(max_retries=-1)

        with pytest.raises(ValidationError):
            LLMConfig(max_retries=11)


class TestOllamaRequest:
    """Test OllamaRequest model validation."""

    def test_minimal_request(self) -> None:
        """Test request with minimal required fields."""
        request = OllamaRequest(model="test-model", prompt="test prompt")

        assert request.model == "test-model"
        assert request.prompt == "test prompt"
        assert request.stream is False
        assert request.format is None
        assert request.options == {}
        assert request.system is None
        assert request.template is None
        assert request.context is None
        assert request.raw is False

    def test_full_request(self) -> None:
        """Test request with all fields populated."""
        request = OllamaRequest(
            model="test-model",
            prompt="test prompt",
            stream=True,
            format="json",
            options={"temperature": 0.7, "top_k": 40},
            system="System prompt",
            template="Custom template",
            context=[1, 2, 3],
            raw=True,
        )

        assert request.model == "test-model"
        assert request.prompt == "test prompt"
        assert request.stream is True
        assert request.format == "json"
        assert request.options == {"temperature": 0.7, "top_k": 40}
        assert request.system == "System prompt"
        assert request.template == "Custom template"
        assert request.context == [1, 2, 3]
        assert request.raw is True

    def test_prompt_validation(self) -> None:
        """Test prompt validation rules."""
        # Valid prompts
        OllamaRequest(model="test", prompt="valid prompt")
        OllamaRequest(model="test", prompt="  spaced prompt  ")

        # Invalid prompts
        with pytest.raises(ValidationError):
            OllamaRequest(model="test", prompt="")

        with pytest.raises(ValidationError):
            OllamaRequest(model="test", prompt="   ")

    def test_prompt_whitespace_trimming(self) -> None:
        """Test prompt whitespace trimming."""
        request = OllamaRequest(model="test", prompt="  spaced prompt  ")
        assert request.prompt == "spaced prompt"


class TestOllamaResponse:
    """Test OllamaResponse model parsing."""

    def test_minimal_response(self) -> None:
        """Test response with minimal required fields."""
        now = datetime.now()
        response = OllamaResponse(
            model="test-model",
            created_at=now,
            response="Generated text",
            done=True,
        )

        assert response.model == "test-model"
        assert response.created_at == now
        assert response.response == "Generated text"
        assert response.done is True
        assert response.context is None
        assert response.total_duration is None

    def test_full_response(self) -> None:
        """Test response with all fields populated."""
        now = datetime.now()
        response = OllamaResponse(
            model="test-model",
            created_at=now,
            response="Generated text",
            done=True,
            context=[1, 2, 3],
            total_duration=1000000000,  # 1 second in nanoseconds
            load_duration=500000000,
            prompt_eval_count=10,
            prompt_eval_duration=100000000,
            eval_count=20,
            eval_duration=400000000,
        )

        assert response.model == "test-model"
        assert response.created_at == now
        assert response.response == "Generated text"
        assert response.done is True
        assert response.context == [1, 2, 3]
        assert response.total_duration == 1000000000
        assert response.load_duration == 500000000
        assert response.prompt_eval_count == 10
        assert response.prompt_eval_duration == 100000000
        assert response.eval_count == 20
        assert response.eval_duration == 400000000


class TestOllamaModel:
    """Test OllamaModel model."""

    def test_model_creation(self) -> None:
        """Test model information parsing."""
        now = datetime.now()
        model = OllamaModel(
            name="test-model",
            modified_at=now,
            size=1234567890,
            digest="sha256:abcdef123456",
            details={"family": "llama", "parameter_size": "7B"},
        )

        assert model.name == "test-model"
        assert model.modified_at == now
        assert model.size == 1234567890
        assert model.digest == "sha256:abcdef123456"
        assert model.details == {"family": "llama", "parameter_size": "7B"}


class TestOllamaModelsResponse:
    """Test OllamaModelsResponse model."""

    def test_models_response(self) -> None:
        """Test models list parsing."""
        now = datetime.now()
        models_data = [
            OllamaModel(
                name="model1",
                modified_at=now,
                size=1000000,
                digest="digest1",
            ),
            OllamaModel(
                name="model2",
                modified_at=now,
                size=2000000,
                digest="digest2",
            ),
        ]

        response = OllamaModelsResponse(models=models_data)

        assert len(response.models) == 2
        assert response.models[0].name == "model1"
        assert response.models[1].name == "model2"

    def test_empty_models_response(self) -> None:
        """Test empty models list."""
        response = OllamaModelsResponse(models=[])
        assert len(response.models) == 0


class TestGenerationRequest:
    """Test GenerationRequest model."""

    def test_minimal_generation_request(self) -> None:
        """Test generation request with minimal fields."""
        request = GenerationRequest(prompt="Generate code")

        assert request.prompt == "Generate code"
        assert request.context == {}
        assert request.model is None
        assert request.system_prompt is None
        assert request.max_tokens is None
        assert request.temperature is None

    def test_full_generation_request(self) -> None:
        """Test generation request with all fields."""
        request = GenerationRequest(
            prompt="Generate code",
            context={"language": "python", "framework": "fastapi"},
            model="codellama",
            system_prompt="You are a code generator",
            max_tokens=1000,
            temperature=0.7,
        )

        assert request.prompt == "Generate code"
        assert request.context == {"language": "python", "framework": "fastapi"}
        assert request.model == "codellama"
        assert request.system_prompt == "You are a code generator"
        assert request.max_tokens == 1000
        assert request.temperature == 0.7

    def test_generation_request_validation(self) -> None:
        """Test validation of generation request fields."""
        # Valid values
        GenerationRequest(prompt="test", max_tokens=1)
        GenerationRequest(prompt="test", temperature=0.0)
        GenerationRequest(prompt="test", temperature=2.0)

        # Invalid values
        with pytest.raises(ValidationError):
            GenerationRequest(prompt="test", max_tokens=0)

        with pytest.raises(ValidationError):
            GenerationRequest(prompt="test", temperature=-0.1)

        with pytest.raises(ValidationError):
            GenerationRequest(prompt="test", temperature=2.1)


class TestGenerationResponse:
    """Test GenerationResponse model."""

    def test_generation_response(self) -> None:
        """Test generation response with all fields."""
        response = GenerationResponse(
            generated_text="Generated code here",
            model_used="codellama",
            prompt_tokens=10,
            completion_tokens=50,
            total_duration_ms=1500.5,
            context_used={"language": "python"},
        )

        assert response.generated_text == "Generated code here"
        assert response.model_used == "codellama"
        assert response.prompt_tokens == 10
        assert response.completion_tokens == 50
        assert response.total_duration_ms == 1500.5
        assert response.context_used == {"language": "python"}


class TestHealthCheckResponse:
    """Test HealthCheckResponse model."""

    def test_healthy_response(self) -> None:
        """Test healthy health check response."""
        response = HealthCheckResponse(
            status="healthy",
            ollama_available=True,
            models_available=["codellama", "llama2"],
            default_model_ready=True,
            response_time_ms=50.5,
        )

        assert response.status == "healthy"
        assert response.ollama_available is True
        assert response.models_available == ["codellama", "llama2"]
        assert response.default_model_ready is True
        assert response.response_time_ms == 50.5
        assert response.error_message is None

    def test_unhealthy_response(self) -> None:
        """Test unhealthy health check response."""
        response = HealthCheckResponse(
            status="unhealthy",
            ollama_available=False,
            models_available=[],
            default_model_ready=False,
            error_message="Connection refused",
        )

        assert response.status == "unhealthy"
        assert response.ollama_available is False
        assert response.models_available == []
        assert response.default_model_ready is False
        assert response.error_message == "Connection refused"

"""
Unit tests for LLM service interfaces and implementations.

Tests high-level service operations, business logic,
prompt engineering, and integration with the OllamaClient.
"""

import json
from unittest.mock import AsyncMock, patch

import pytest

from repodiff.llm.exceptions import (
    LLMServiceError,
    OllamaConnectionError,
    OllamaModelNotFoundError,
)
from repodiff.llm.models import (
    GenerationResponse,
    HealthCheckResponse,
    LLMConfig,
    OllamaModel,
    OllamaRequest,
    OllamaResponse,
)
from repodiff.llm.service import LLMService, OllamaLLMService


@pytest.fixture
def config() -> LLMConfig:
    """Create test configuration."""
    return LLMConfig(
        base_url="http://test-ollama:11434",
        timeout=30,
        default_model="test-model",
        max_retries=2,
    )


@pytest.fixture
def service(config: LLMConfig) -> OllamaLLMService:
    """Create test service."""
    return OllamaLLMService(config)


class TestLLMServiceInterface:
    """Test abstract LLMService interface."""

    def test_abstract_methods_not_implemented(self) -> None:
        """Test that abstract methods raise NotImplementedError."""
        # Cannot instantiate abstract class directly
        with pytest.raises(TypeError):
            LLMService()  # type: ignore[abstract]


class TestOllamaLLMServiceInitialization:
    """Test OllamaLLMService initialization."""

    def test_service_initialization(self, config: LLMConfig) -> None:
        """Test service initialization with config."""
        service = OllamaLLMService(config)

        assert service.config == config
        assert service.client is not None
        assert isinstance(service._prompts, dict)
        assert "code_generation" in service._prompts
        assert "requirements_analysis" in service._prompts
        assert "code_improvement" in service._prompts

    def test_prompt_initialization(self, service: OllamaLLMService) -> None:
        """Test that system prompts are properly initialized."""
        prompts = service._prompts

        assert len(prompts) == 3
        assert "clean, maintainable code" in prompts["code_generation"]
        assert "business analyst" in prompts["requirements_analysis"]
        assert "code reviewer" in prompts["code_improvement"]


class TestOllamaLLMServiceCodeGeneration:
    """Test code generation functionality."""

    @pytest.mark.asyncio
    async def test_generate_code_success(self, service: OllamaLLMService) -> None:
        """Test successful code generation."""
        mock_ollama_response = OllamaResponse(
            model="test-model",
            created_at="2023-01-01T00:00:00Z",
            response="def hello_world():\n    print('Hello, World!')",
            done=True,
            prompt_eval_count=10,
            eval_count=25,
            total_duration=1500000000,  # 1.5 seconds in nanoseconds
        )

        with patch.object(
            service.client, "generate", new_callable=AsyncMock
        ) as mock_generate, patch.object(
            service.client, "__aenter__", return_value=service.client
        ), patch.object(
            service.client, "__aexit__", return_value=None
        ):

            mock_generate.return_value = mock_ollama_response

            response = await service.generate_code(
                "Generate a hello world function in Python"
            )

            assert isinstance(response, GenerationResponse)
            assert (
                response.generated_text
                == "def hello_world():\n    print('Hello, World!')"
            )
            assert response.model_used == "test-model"
            assert response.prompt_tokens == 10
            assert response.completion_tokens == 25
            assert response.total_duration_ms == 1500.0

            # Verify the request was made with proper system prompt
            mock_generate.assert_called_once()
            call_args = mock_generate.call_args[0][0]
            assert isinstance(call_args, OllamaRequest)
            assert call_args.model == "test-model"
            assert "Generate a hello world function in Python" in call_args.prompt
            assert "clean, maintainable code" in call_args.system

    @pytest.mark.asyncio
    async def test_generate_code_with_context(self, service: OllamaLLMService) -> None:
        """Test code generation with additional context."""
        context = {
            "language": "python",
            "framework": "fastapi",
            "requirements": "REST API endpoint",
        }

        mock_ollama_response = OllamaResponse(
            model="test-model",
            created_at="2023-01-01T00:00:00Z",
            response="FastAPI code here",
            done=True,
        )

        with patch.object(
            service.client, "generate", new_callable=AsyncMock
        ) as mock_generate, patch.object(
            service.client, "__aenter__", return_value=service.client
        ), patch.object(
            service.client, "__aexit__", return_value=None
        ):

            mock_generate.return_value = mock_ollama_response

            response = await service.generate_code(
                "Create API endpoint", context=context
            )

            assert response.context_used == context

            # Check that context was incorporated into prompt
            call_args = mock_generate.call_args[0][0]
            prompt = call_args.prompt
            assert "python" in prompt
            assert "fastapi" in prompt
            assert "REST API endpoint" in prompt

    @pytest.mark.asyncio
    async def test_generate_code_with_custom_model(
        self, service: OllamaLLMService
    ) -> None:
        """Test code generation with custom model override."""
        mock_ollama_response = OllamaResponse(
            model="custom-model",
            created_at="2023-01-01T00:00:00Z",
            response="Generated code",
            done=True,
        )

        with patch.object(
            service.client, "generate", new_callable=AsyncMock
        ) as mock_generate, patch.object(
            service.client, "__aenter__", return_value=service.client
        ), patch.object(
            service.client, "__aexit__", return_value=None
        ):

            mock_generate.return_value = mock_ollama_response

            await service.generate_code("Test prompt", model="custom-model")

            call_args = mock_generate.call_args[0][0]
            assert call_args.model == "custom-model"

    @pytest.mark.asyncio
    async def test_generate_code_ollama_error(self, service: OllamaLLMService) -> None:
        """Test code generation with Ollama connection error."""
        with patch.object(
            service.client, "__aenter__", return_value=service.client
        ), patch.object(service.client, "__aexit__", return_value=None), patch.object(
            service.client,
            "generate",
            side_effect=OllamaConnectionError("Connection failed"),
        ):

            with pytest.raises(LLMServiceError) as exc_info:
                await service.generate_code("Test prompt")

            assert "Code generation failed" in str(exc_info.value)
            assert exc_info.value.operation == "generate_code"

    @pytest.mark.asyncio
    async def test_generate_code_model_not_found(
        self, service: OllamaLLMService
    ) -> None:
        """Test code generation with model not found error."""
        with patch.object(
            service.client, "__aenter__", return_value=service.client
        ), patch.object(service.client, "__aexit__", return_value=None), patch.object(
            service.client,
            "generate",
            side_effect=OllamaModelNotFoundError("missing-model"),
        ):

            with pytest.raises(LLMServiceError) as exc_info:
                await service.generate_code("Test prompt")

            assert "Code generation failed" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_generate_code_unexpected_error(
        self, service: OllamaLLMService
    ) -> None:
        """Test code generation with unexpected error."""
        with patch.object(
            service.client, "__aenter__", return_value=service.client
        ), patch.object(service.client, "__aexit__", return_value=None), patch.object(
            service.client, "generate", side_effect=ValueError("Unexpected error")
        ):

            with pytest.raises(LLMServiceError) as exc_info:
                await service.generate_code("Test prompt")

            assert "Unexpected error in code generation" in str(exc_info.value)


class TestOllamaLLMServiceRequirementsAnalysis:
    """Test requirements analysis functionality."""

    @pytest.mark.asyncio
    async def test_analyze_requirements_json_response(
        self, service: OllamaLLMService
    ) -> None:
        """Test requirements analysis with structured JSON response."""
        analysis_json = {
            "functional_requirements": ["Feature 1", "Feature 2"],
            "non_functional_requirements": ["Performance", "Security"],
            "application_type": "web_application",
            "technology_recommendations": ["React", "FastAPI"],
        }

        mock_ollama_response = OllamaResponse(
            model="test-model",
            created_at="2023-01-01T00:00:00Z",
            response=json.dumps(analysis_json),
            done=True,
        )

        with patch.object(
            service.client, "generate", new_callable=AsyncMock
        ) as mock_generate, patch.object(
            service.client, "__aenter__", return_value=service.client
        ), patch.object(
            service.client, "__aexit__", return_value=None
        ):

            mock_generate.return_value = mock_ollama_response

            result = await service.analyze_requirements(
                "Build a web application with user authentication"
            )

            assert result == analysis_json

            # Verify proper request formation
            call_args = mock_generate.call_args[0][0]
            assert call_args.format == "json"
            assert "business analyst" in call_args.system
            assert "web application" in call_args.prompt

    @pytest.mark.asyncio
    async def test_analyze_requirements_text_response(
        self, service: OllamaLLMService
    ) -> None:
        """Test requirements analysis with fallback to text response."""
        mock_ollama_response = OllamaResponse(
            model="test-model",
            created_at="2023-01-01T00:00:00Z",
            response="This is a text analysis that is not valid JSON",
            done=True,
        )

        with patch.object(
            service.client, "generate", new_callable=AsyncMock
        ) as mock_generate, patch.object(
            service.client, "__aenter__", return_value=service.client
        ), patch.object(
            service.client, "__aexit__", return_value=None
        ):

            mock_generate.return_value = mock_ollama_response

            result = await service.analyze_requirements("Simple requirements")

            assert (
                result["analysis"] == "This is a text analysis that is not valid JSON"
            )
            assert result["structured"] is False

    @pytest.mark.asyncio
    async def test_analyze_requirements_with_context(
        self, service: OllamaLLMService
    ) -> None:
        """Test requirements analysis with domain context."""
        context = {"domain": "e-commerce"}

        mock_ollama_response = OllamaResponse(
            model="test-model",
            created_at="2023-01-01T00:00:00Z",
            response='{"domain_specific": "e-commerce analysis"}',
            done=True,
        )

        with patch.object(
            service.client, "generate", new_callable=AsyncMock
        ) as mock_generate, patch.object(
            service.client, "__aenter__", return_value=service.client
        ), patch.object(
            service.client, "__aexit__", return_value=None
        ):

            mock_generate.return_value = mock_ollama_response

            await service.analyze_requirements("Build online store", context=context)

            call_args = mock_generate.call_args[0][0]
            assert "e-commerce" in call_args.prompt

    @pytest.mark.asyncio
    async def test_analyze_requirements_error(self, service: OllamaLLMService) -> None:
        """Test requirements analysis with error."""
        with patch.object(
            service.client, "__aenter__", return_value=service.client
        ), patch.object(service.client, "__aexit__", return_value=None), patch.object(
            service.client, "generate", side_effect=Exception("Analysis failed")
        ):

            with pytest.raises(LLMServiceError) as exc_info:
                await service.analyze_requirements("Test requirements")

            assert "Requirements analysis failed" in str(exc_info.value)
            assert exc_info.value.operation == "analyze_requirements"


class TestOllamaLLMServiceCodeImprovement:
    """Test code improvement functionality."""

    @pytest.mark.asyncio
    async def test_suggest_improvements_success(
        self, service: OllamaLLMService
    ) -> None:
        """Test successful code improvement suggestions."""
        code = "def buggy_function():\n    return 1/0"
        errors = [
            "ZeroDivisionError: division by zero",
            "Function lacks error handling",
        ]

        mock_ollama_response = OllamaResponse(
            model="test-model",
            created_at="2023-01-01T00:00:00Z",
            response=(
                "def improved_function():\n    try:\n        return 1/1\n"
                "    except ZeroDivisionError:\n        return None"
            ),
            done=True,
            prompt_eval_count=50,
            eval_count=40,
        )

        with patch.object(
            service.client, "generate", new_callable=AsyncMock
        ) as mock_generate, patch.object(
            service.client, "__aenter__", return_value=service.client
        ), patch.object(
            service.client, "__aexit__", return_value=None
        ):

            mock_generate.return_value = mock_ollama_response

            response = await service.suggest_improvements(code, errors)

            assert isinstance(response, GenerationResponse)
            assert "improved_function" in response.generated_text
            assert response.prompt_tokens == 50
            assert response.completion_tokens == 40
            assert response.context_used["error_count"] == 2
            assert response.context_used["code_length"] == len(code)

            # Verify proper prompt construction
            call_args = mock_generate.call_args[0][0]
            assert code in call_args.prompt
            assert "ZeroDivisionError" in call_args.prompt
            assert "error handling" in call_args.prompt
            assert "code reviewer" in call_args.system

    @pytest.mark.asyncio
    async def test_suggest_improvements_with_context(
        self, service: OllamaLLMService
    ) -> None:
        """Test code improvements with additional context."""
        code = "print('hello')"
        errors = ["Style issue"]
        context = {"language": "python", "standards": "PEP 8"}

        mock_ollama_response = OllamaResponse(
            model="test-model",
            created_at="2023-01-01T00:00:00Z",
            response="Improved code with PEP 8 compliance",
            done=True,
        )

        with patch.object(
            service.client, "generate", new_callable=AsyncMock
        ) as mock_generate, patch.object(
            service.client, "__aenter__", return_value=service.client
        ), patch.object(
            service.client, "__aexit__", return_value=None
        ):

            mock_generate.return_value = mock_ollama_response

            await service.suggest_improvements(code, errors, context)

            call_args = mock_generate.call_args[0][0]
            assert "python" in call_args.prompt
            assert "PEP 8" in call_args.prompt

    @pytest.mark.asyncio
    async def test_suggest_improvements_error(self, service: OllamaLLMService) -> None:
        """Test code improvement with error."""
        with patch.object(
            service.client, "__aenter__", return_value=service.client
        ), patch.object(service.client, "__aexit__", return_value=None), patch.object(
            service.client, "generate", side_effect=Exception("Improvement failed")
        ):

            with pytest.raises(LLMServiceError) as exc_info:
                await service.suggest_improvements("code", ["error"])

            assert "Code improvement failed" in str(exc_info.value)
            assert exc_info.value.operation == "suggest_improvements"


class TestOllamaLLMServiceHealthCheck:
    """Test health check functionality."""

    @pytest.mark.asyncio
    async def test_health_check_healthy(self, service: OllamaLLMService) -> None:
        """Test healthy service health check."""
        mock_health_info = {
            "status": "healthy",
            "response_time_ms": 50.5,
            "server_info": {"version": "0.1.0"},
        }

        mock_models = [
            OllamaModel(
                name="test-model",
                modified_at="2023-01-01T00:00:00Z",
                size=1000000,
                digest="digest1",
            ),
            OllamaModel(
                name="other-model",
                modified_at="2023-01-01T00:00:00Z",
                size=2000000,
                digest="digest2",
            ),
        ]

        with patch.object(
            service.client, "health_check", new_callable=AsyncMock
        ) as mock_health, patch.object(
            service.client, "list_models", new_callable=AsyncMock
        ) as mock_list, patch.object(
            service.client, "__aenter__", return_value=service.client
        ), patch.object(
            service.client, "__aexit__", return_value=None
        ):

            mock_health.return_value = mock_health_info
            mock_list.return_value = mock_models

            response = await service.health_check()

            assert isinstance(response, HealthCheckResponse)
            assert response.status == "healthy"
            assert response.ollama_available is True
            assert response.models_available == ["test-model", "other-model"]
            assert response.default_model_ready is True  # test-model matches default
            assert response.response_time_ms == 50.5
            assert response.error_message is None

    @pytest.mark.asyncio
    async def test_health_check_unhealthy_connection(
        self, service: OllamaLLMService
    ) -> None:
        """Test unhealthy service due to connection error."""
        mock_health_info = {
            "status": "unhealthy",
            "response_time_ms": 1000.0,
            "error": "Connection refused",
        }

        with patch.object(
            service.client, "health_check", new_callable=AsyncMock
        ) as mock_health, patch.object(
            service.client, "__aenter__", return_value=service.client
        ), patch.object(
            service.client, "__aexit__", return_value=None
        ):

            mock_health.return_value = mock_health_info

            response = await service.health_check()

            assert response.status == "unhealthy"
            assert response.ollama_available is False
            assert response.models_available == []
            assert response.default_model_ready is False
            assert "Connection refused" in response.error_message

    @pytest.mark.asyncio
    async def test_health_check_model_listing_failure(
        self, service: OllamaLLMService
    ) -> None:
        """Test health check when model listing fails."""
        mock_health_info = {"status": "healthy", "response_time_ms": 50.0}

        with patch.object(
            service.client, "health_check", new_callable=AsyncMock
        ) as mock_health, patch.object(
            service.client, "list_models", side_effect=Exception("Models unavailable")
        ), patch.object(
            service.client, "__aenter__", return_value=service.client
        ), patch.object(
            service.client, "__aexit__", return_value=None
        ):

            mock_health.return_value = mock_health_info

            response = await service.health_check()

            assert response.status == "healthy"
            assert response.ollama_available is True
            assert response.models_available == []
            assert response.default_model_ready is False

    @pytest.mark.asyncio
    async def test_health_check_exception(self, service: OllamaLLMService) -> None:
        """Test health check with unexpected exception."""
        with patch.object(
            service.client, "__aenter__", return_value=service.client
        ), patch.object(service.client, "__aexit__", return_value=None), patch.object(
            service.client, "health_check", side_effect=Exception("Unexpected error")
        ):

            response = await service.health_check()

            assert response.status == "unhealthy"
            assert response.ollama_available is False
            assert "Unexpected error" in response.error_message


class TestOllamaLLMServiceModelManagement:
    """Test model management functionality."""

    @pytest.mark.asyncio
    async def test_get_available_models_success(
        self, service: OllamaLLMService
    ) -> None:
        """Test successful retrieval of available models."""
        mock_models = [
            OllamaModel(
                name="model1",
                modified_at="2023-01-01T00:00:00Z",
                size=1000000,
                digest="digest1",
            ),
            OllamaModel(
                name="model2",
                modified_at="2023-01-01T00:00:00Z",
                size=2000000,
                digest="digest2",
            ),
        ]

        with patch.object(
            service.client, "list_models", new_callable=AsyncMock
        ) as mock_list, patch.object(
            service.client, "__aenter__", return_value=service.client
        ), patch.object(
            service.client, "__aexit__", return_value=None
        ):

            mock_list.return_value = mock_models

            models = await service.get_available_models()

            assert models == ["model1", "model2"]
            mock_list.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_available_models_error(self, service: OllamaLLMService) -> None:
        """Test error handling when getting available models."""
        with patch.object(
            service.client, "__aenter__", return_value=service.client
        ), patch.object(service.client, "__aexit__", return_value=None), patch.object(
            service.client, "list_models", side_effect=Exception("Models unavailable")
        ):

            with pytest.raises(LLMServiceError) as exc_info:
                await service.get_available_models()

            assert "Failed to retrieve models" in str(exc_info.value)
            assert exc_info.value.operation == "get_available_models"


class TestOllamaLLMServicePromptConstruction:
    """Test prompt construction methods."""

    def test_build_code_generation_prompt_basic(
        self, service: OllamaLLMService
    ) -> None:
        """Test basic code generation prompt construction."""
        prompt = "Generate a function"
        result = service._build_code_generation_prompt(prompt, None)

        assert result == "Generate a function"

    def test_build_code_generation_prompt_with_context(
        self, service: OllamaLLMService
    ) -> None:
        """Test code generation prompt with context."""
        prompt = "Generate a function"
        context = {
            "language": "python",
            "framework": "flask",
            "requirements": "REST API",
            "constraints": "Must be async",
        }

        result = service._build_code_generation_prompt(prompt, context)

        assert "Generate a function" in result
        assert "python" in result
        assert "flask" in result
        assert "REST API" in result
        assert "async" in result

    def test_build_requirements_analysis_prompt_basic(
        self, service: OllamaLLMService
    ) -> None:
        """Test basic requirements analysis prompt construction."""
        requirements = "Build a web application"
        result = service._build_requirements_analysis_prompt(requirements, None)

        assert "Build a web application" in result
        assert "JSON format" in result
        assert "structured analysis" in result

    def test_build_requirements_analysis_prompt_with_domain(
        self, service: OllamaLLMService
    ) -> None:
        """Test requirements analysis prompt with domain context."""
        requirements = "Build a web application"
        context = {"domain": "healthcare"}

        result = service._build_requirements_analysis_prompt(requirements, context)

        assert "Build a web application" in result
        assert "healthcare" in result

    def test_build_improvement_prompt_basic(self, service: OllamaLLMService) -> None:
        """Test basic improvement prompt construction."""
        code = "def broken_function():\n    return 1/0"
        errors = ["ZeroDivisionError", "No error handling"]

        result = service._build_improvement_prompt(code, errors, None)

        assert code in result
        assert "ZeroDivisionError" in result
        assert "No error handling" in result
        assert "Specific fixes" in result

    def test_build_improvement_prompt_with_context(
        self, service: OllamaLLMService
    ) -> None:
        """Test improvement prompt with additional context."""
        code = "print('test')"
        errors = ["Style issue"]
        context = {"language": "python", "standards": "PEP 8"}

        result = service._build_improvement_prompt(code, errors, context)

        assert "python" in result
        assert "PEP 8" in result

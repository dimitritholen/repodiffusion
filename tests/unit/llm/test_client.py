"""
Unit tests for OllamaClient HTTP wrapper.

Tests HTTP operations, error handling, retry logic,
and async context management with mocked HTTP responses.
"""

import json
from unittest.mock import AsyncMock, Mock, patch

import httpx
import pytest

from repodiff.llm.client import OllamaClient
from repodiff.llm.exceptions import (
    OllamaConnectionError,
    OllamaInvalidResponseError,
    OllamaModelBusyError,
    OllamaModelNotFoundError,
    OllamaResponseError,
    OllamaTimeoutError,
)
from repodiff.llm.models import (
    LLMConfig,
    OllamaModel,
    OllamaRequest,
    OllamaResponse,
)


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
def client(config: LLMConfig) -> OllamaClient:
    """Create test client."""
    return OllamaClient(config)


class TestOllamaClientInitialization:
    """Test OllamaClient initialization and configuration."""

    def test_client_initialization(self, config: LLMConfig) -> None:
        """Test client initialization with config."""
        client = OllamaClient(config)

        assert client.config == config
        assert client._client is None

    def test_client_configuration_access(self, client: OllamaClient) -> None:
        """Test access to client configuration."""
        assert client.config.base_url == "http://test-ollama:11434"
        assert client.config.timeout == 30
        assert client.config.max_retries == 2


class TestOllamaClientContextManager:
    """Test async context manager functionality."""

    @pytest.mark.asyncio
    async def test_context_manager_client_creation(self, client: OllamaClient) -> None:
        """Test that context manager creates HTTP client."""
        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value = mock_client

            async with client:
                assert client._client == mock_client
                mock_client_class.assert_called_once()

            # Should close client on exit
            mock_client.aclose.assert_called_once()
            assert client._client is None

    @pytest.mark.asyncio
    async def test_context_manager_cleanup_on_exception(
        self, client: OllamaClient
    ) -> None:
        """Test that context manager cleans up on exception."""
        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value = mock_client

            with pytest.raises(ValueError):
                async with client:
                    raise ValueError("")

            # Should still close client after exception
            mock_client.aclose.assert_called_once()
            assert client._client is None


class TestOllamaClientHttpRequests:
    """Test HTTP request handling and error conditions."""

    @pytest.mark.asyncio
    async def test_successful_request(self, client: OllamaClient) -> None:
        """Test successful HTTP request."""
        expected_response = {
            "response": "Generated text",
            "done": True,
            "model": "test",
        }

        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.return_value = expected_response
            mock_client.request.return_value = mock_response
            mock_client_class.return_value = mock_client

            async with client:
                result = await client._make_request(
                    "POST", "/api/generate", {"test": "data"}
                )

            assert result == expected_response
            mock_client.request.assert_called_once_with(
                "POST", "http://test-ollama:11434/api/generate", json={"test": "data"}
            )

    @pytest.mark.asyncio
    async def test_model_not_found_error(self, client: OllamaClient) -> None:
        """Test 404 response handling for model not found."""
        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_response = Mock()
            mock_response.status_code = 404
            mock_client.request.return_value = mock_response
            mock_client_class.return_value = mock_client

            async with client:
                with pytest.raises(OllamaModelNotFoundError) as exc_info:
                    await client._make_request(
                        "POST", "/api/generate", {"model": "nonexistent-model"}
                    )

                assert "nonexistent-model" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_model_busy_error(self, client: OllamaClient) -> None:
        """Test 503 response handling for model busy."""
        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_response = Mock()
            mock_response.status_code = 503
            mock_client.request.return_value = mock_response
            mock_client_class.return_value = mock_client

            async with client:
                with pytest.raises(OllamaModelBusyError) as exc_info:
                    await client._make_request(
                        "POST", "/api/generate", {"model": "busy-model"}
                    )

                assert "busy-model" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_http_error_response(self, client: OllamaClient) -> None:
        """Test handling of HTTP error responses."""
        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_response = Mock()
            mock_response.status_code = 500
            mock_response.text = "Internal server error"
            mock_client.request.return_value = mock_response
            mock_client_class.return_value = mock_client

            async with client:
                with pytest.raises(OllamaResponseError) as exc_info:
                    await client._make_request("GET", "/api/test")

                assert exc_info.value.status_code == 500
                assert "Internal server error" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_invalid_json_response(self, client: OllamaClient) -> None:
        """Test handling of invalid JSON responses."""
        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_response = Mock()
            mock_response.status_code = 200
            mock_response.json.side_effect = json.JSONDecodeError("Invalid JSON", "", 0)
            mock_response.text = "Invalid JSON response"
            mock_client.request.return_value = mock_response
            mock_client_class.return_value = mock_client

            async with client:
                with pytest.raises(OllamaInvalidResponseError) as exc_info:
                    await client._make_request("GET", "/api/test")

                assert "Failed to parse JSON response" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_timeout_error(self, client: OllamaClient) -> None:
        """Test timeout error handling."""
        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.request.side_effect = httpx.TimeoutException(
                "Request timed out"
            )
            mock_client_class.return_value = mock_client

            with pytest.raises(OllamaTimeoutError) as exc_info:
                async with client:
                    await client._make_request("GET", "/api/test")

            assert exc_info.value.timeout_seconds == client.config.timeout

    @pytest.mark.asyncio
    async def test_network_error(self, client: OllamaClient) -> None:
        """Test network error handling."""
        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client.request.side_effect = httpx.NetworkError("Network unreachable")
            mock_client_class.return_value = mock_client

            with pytest.raises(OllamaConnectionError) as exc_info:
                async with client:
                    await client._make_request("GET", "/api/test")

            assert "Network error" in str(exc_info.value)
            assert exc_info.value.base_url == client.config.base_url

    @pytest.mark.asyncio
    async def test_retry_logic(self, client: OllamaClient) -> None:
        """Test retry logic on transient errors."""
        expected_response = {"success": True}

        with patch("httpx.AsyncClient") as mock_client_class, patch(
            "asyncio.sleep", new_callable=AsyncMock
        ) as mock_sleep:

            mock_client = AsyncMock()
            mock_client_class.return_value = mock_client

            # First two calls fail, third succeeds
            mock_response_fail = Mock()
            mock_response_fail.status_code = 503

            mock_response_success = Mock()
            mock_response_success.status_code = 200
            mock_response_success.json.return_value = expected_response

            mock_client.request.side_effect = [
                httpx.TimeoutException("Timeout"),
                httpx.TimeoutException("Timeout"),
                mock_response_success,
            ]

            async with client:
                result = await client._make_request("GET", "/api/test")

            assert result == expected_response
            assert mock_client.request.call_count == 3
            assert mock_sleep.call_count == 2  # Sleep between retries


class TestOllamaClientGeneration:
    """Test text generation functionality."""

    @pytest.mark.asyncio
    async def test_generate_text(self, client: OllamaClient) -> None:
        """Test text generation request."""
        request = OllamaRequest(model="test-model", prompt="Generate code")

        # Mock successful response
        mock_response_data = {
            "model": "test-model",
            "created_at": "2023-01-01T00:00:00Z",
            "response": "Generated code here",
            "done": True,
            "prompt_eval_count": 10,
            "eval_count": 20,
        }

        with patch.object(client, "_make_request") as mock_request:
            mock_request.return_value = mock_response_data

            response = await client.generate(request)

            assert isinstance(response, OllamaResponse)
            assert response.model == "test-model"
            assert response.response == "Generated code here"
            assert response.done is True
            assert response.prompt_eval_count == 10
            assert response.eval_count == 20

            mock_request.assert_called_once_with(
                "POST", "/api/generate", request.model_dump(exclude_none=True)
            )

    @pytest.mark.asyncio
    async def test_generate_stream(self, client: OllamaClient) -> None:
        """Test streaming text generation."""
        request = OllamaRequest(model="test-model", prompt="Generate code", stream=True)

        # Mock streaming response chunks
        mock_chunks = [
            {
                "model": "test-model",
                "created_at": "2023-01-01T00:00:00Z",
                "response": "Generated ",
                "done": False,
            },
            {
                "model": "test-model",
                "created_at": "2023-01-01T00:00:00Z",
                "response": "code",
                "done": True,
            },
        ]

        async def mock_stream_generator():
            for chunk in mock_chunks:
                yield chunk

        with patch.object(client, "_make_request") as mock_request:
            mock_request.return_value = mock_stream_generator()

            responses = []
            async for response in client.generate_stream(request):
                responses.append(response)

            assert len(responses) == 2
            assert responses[0].response == "Generated "
            assert responses[0].done is False
            assert responses[1].response == "code"
            assert responses[1].done is True

            # Should force streaming mode
            expected_request = request.model_copy()
            expected_request.stream = True
            mock_request.assert_called_once_with(
                "POST",
                "/api/generate",
                expected_request.model_dump(exclude_none=True),
                stream=True,
            )


class TestOllamaClientModelManagement:
    """Test model management operations."""

    @pytest.mark.asyncio
    async def test_list_models(self, client: OllamaClient) -> None:
        """Test listing available models."""
        mock_response = {
            "models": [
                {
                    "name": "model1",
                    "modified_at": "2023-01-01T00:00:00Z",
                    "size": 1000000,
                    "digest": "digest1",
                },
                {
                    "name": "model2",
                    "modified_at": "2023-01-02T00:00:00Z",
                    "size": 2000000,
                    "digest": "digest2",
                },
            ]
        }

        with patch.object(client, "_make_request") as mock_request:
            mock_request.return_value = mock_response

            models = await client.list_models()

            assert len(models) == 2
            assert isinstance(models[0], OllamaModel)
            assert models[0].name == "model1"
            assert models[0].size == 1000000
            assert models[1].name == "model2"
            assert models[1].size == 2000000

            mock_request.assert_called_once_with("GET", "/api/tags")

    @pytest.mark.asyncio
    async def test_show_model(self, client: OllamaClient) -> None:
        """Test showing model details."""
        mock_response = {
            "modelfile": "FROM model1",
            "parameters": {"num_gpu": 1},
            "template": "{{ .Prompt }}",
        }

        with patch.object(client, "_make_request") as mock_request:
            mock_request.return_value = mock_response

            result = await client.show_model("test-model")

            assert result == mock_response
            mock_request.assert_called_once_with(
                "POST", "/api/show", {"name": "test-model"}
            )

    @pytest.mark.asyncio
    async def test_pull_model(self, client: OllamaClient) -> None:
        """Test pulling a model."""
        mock_progress_chunks = [
            {"status": "pulling", "digest": "sha256:123", "completed": 1024},
            {"status": "downloading", "digest": "sha256:123", "completed": 2048},
            {"status": "success"},
        ]

        async def mock_stream_generator():
            for chunk in mock_progress_chunks:
                yield chunk

        with patch.object(client, "_make_request") as mock_request:
            mock_request.return_value = mock_stream_generator()

            progress_updates = []
            async for update in client.pull_model("new-model"):
                progress_updates.append(update)

            assert len(progress_updates) == 3
            assert progress_updates[0]["status"] == "pulling"
            assert progress_updates[1]["status"] == "downloading"
            assert progress_updates[2]["status"] == "success"

            mock_request.assert_called_once_with(
                "POST", "/api/pull", {"name": "new-model"}, stream=True
            )


class TestOllamaClientHealthCheck:
    """Test health checking functionality."""

    @pytest.mark.asyncio
    async def test_healthy_health_check(self, client: OllamaClient) -> None:
        """Test successful health check."""
        mock_response = {"status": "ok", "version": "0.1.0"}

        with patch.object(client, "_make_request") as mock_request:
            mock_request.return_value = mock_response

            result = await client.health_check()

            assert result["status"] == "healthy"
            assert "response_time_ms" in result
            assert result["server_info"] == mock_response

            mock_request.assert_called_once_with("GET", "/")

    @pytest.mark.asyncio
    async def test_unhealthy_health_check(self, client: OllamaClient) -> None:
        """Test failed health check."""
        with patch.object(client, "_make_request") as mock_request:
            mock_request.side_effect = OllamaConnectionError("Connection failed")

            result = await client.health_check()

            assert result["status"] == "unhealthy"
            assert "response_time_ms" in result
            assert "Connection failed" in result["error"]


class TestOllamaClientChatOperations:
    """Test chat functionality."""

    @pytest.mark.asyncio
    async def test_chat_request(self, client: OllamaClient) -> None:
        """Test chat request."""
        messages = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there!"},
        ]
        mock_response = {
            "message": {"role": "assistant", "content": "How can I help?"},
            "done": True,
        }

        with patch.object(client, "_make_request") as mock_request:
            mock_request.return_value = mock_response

            result = await client.chat("test-model", messages)

            assert result == mock_response
            mock_request.assert_called_once_with(
                "POST",
                "/api/chat",
                {
                    "model": "test-model",
                    "messages": messages,
                    "stream": False,
                },
                stream=False,
            )

    @pytest.mark.asyncio
    async def test_chat_streaming(self, client: OllamaClient) -> None:
        """Test streaming chat request."""
        messages = [{"role": "user", "content": "Hello"}]

        async def mock_stream():
            yield {"message": {"content": "Hello "}, "done": False}
            yield {"message": {"content": "there!"}, "done": True}

        with patch.object(client, "_make_request") as mock_request:
            mock_request.return_value = mock_stream()

            result = await client.chat("test-model", messages, stream=True)
            chunks = []
            async for chunk in result:
                chunks.append(chunk)

            assert len(chunks) == 2
            assert chunks[0]["message"]["content"] == "Hello "
            assert chunks[1]["message"]["content"] == "there!"

            mock_request.assert_called_once_with(
                "POST",
                "/api/chat",
                {
                    "model": "test-model",
                    "messages": messages,
                    "stream": True,
                },
                stream=True,
            )


class TestOllamaClientResourceCleanup:
    """Test resource cleanup and client management."""

    @pytest.mark.asyncio
    async def test_explicit_close(self, client: OllamaClient) -> None:
        """Test explicit client closing."""
        with patch("httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value = mock_client

            await client._ensure_client()
            assert client._client == mock_client

            await client.close()
            mock_client.aclose.assert_called_once()
            assert client._client is None

    @pytest.mark.asyncio
    async def test_close_when_no_client(self, client: OllamaClient) -> None:
        """Test closing when no client exists."""
        # Should not raise exception
        await client.close()
        assert client._client is None

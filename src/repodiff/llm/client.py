"""
HTTP client for Ollama API integration.

This module provides a low-level HTTP wrapper for the Ollama API,
handling connection management, request/response processing, and
error handling following clean architecture principles.
"""

import asyncio
import json
import time
from typing import Any, AsyncGenerator, Dict, List, Optional
from urllib.parse import urljoin

import httpx

from .exceptions import (
    OllamaConnectionError,
    OllamaInvalidResponseError,
    OllamaModelBusyError,
    OllamaModelNotFoundError,
    OllamaResponseError,
    OllamaTimeoutError,
)
from .models import (
    LLMConfig,
    OllamaModel,
    OllamaModelsResponse,
    OllamaRequest,
    OllamaResponse,
)


class OllamaClient:
    """
    Low-level HTTP client for Ollama API operations.

    Provides methods for interacting with Ollama server including:
    - Text generation (streaming and non-streaming)
    - Model management (list, pull, etc.)
    - Health checking and server status
    - Connection and retry management
    """

    def __init__(self, config: LLMConfig) -> None:
        """Initialize Ollama client with configuration."""
        self.config = config
        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self) -> "OllamaClient":
        """Async context manager entry."""
        await self._ensure_client()
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Async context manager exit with cleanup."""
        if self._client:
            await self._client.aclose()
            self._client = None

    async def _ensure_client(self) -> None:
        """Ensure HTTP client is initialized."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(self.config.timeout),
                limits=httpx.Limits(max_keepalive_connections=5, max_connections=10),
            )

    async def _make_request(
        self,
        method: str,
        endpoint: str,
        json_data: Optional[Dict[str, Any]] = None,
        stream: bool = False,
    ) -> Any:  # Using Any to avoid complex Union with AsyncGenerator
        """
        Make HTTP request to Ollama API with retry logic and error handling.

        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            json_data: Request body as JSON
            stream: Whether to stream the response

        Returns:
            Response data or async generator for streaming responses

        Raises:
            OllamaConnectionError: For connection failures
            OllamaResponseError: For HTTP error responses
            OllamaTimeoutError: For timeout conditions
            OllamaInvalidResponseError: For malformed responses
        """
        await self._ensure_client()
        url = urljoin(self.config.base_url, endpoint)

        for attempt in range(self.config.max_retries + 1):
            try:
                start_time = time.time()

                if stream:
                    return self._handle_streaming_response(
                        method, url, json_data, start_time
                    )
                else:
                    return await self._handle_regular_response(
                        method, url, json_data, start_time
                    )

            except httpx.TimeoutException as e:
                if attempt == self.config.max_retries:
                    raise OllamaTimeoutError(
                        self.config.timeout,
                        f"{method} {endpoint}"
                    ) from e
                # Wait before retry with exponential backoff
                await asyncio.sleep(2 ** attempt)

            except httpx.NetworkError as e:
                if attempt == self.config.max_retries:
                    raise OllamaConnectionError(
                        f"Network error connecting to Ollama at {self.config.base_url}",
                        base_url=self.config.base_url,
                        timeout=self.config.timeout,
                        original_error=e
                    ) from e
                await asyncio.sleep(2 ** attempt)

            except (OllamaModelNotFoundError, OllamaModelBusyError,
                    OllamaResponseError, OllamaInvalidResponseError) as e:
                # These errors should be raised immediately without retry
                raise e

            except Exception as e:
                if attempt == self.config.max_retries:
                    raise OllamaConnectionError(
                        f"Unexpected error connecting to Ollama: {e!s}",
                        base_url=self.config.base_url,
                        original_error=e
                    ) from e
                await asyncio.sleep(2 ** attempt)

    async def _handle_regular_response(
        self,
        method: str,
        url: str,
        json_data: Optional[Dict[str, Any]],
        start_time: float,
    ) -> Dict[str, Any]:
        """Handle non-streaming HTTP response."""
        if self._client is None:
            raise RuntimeError("HTTP client is not initialized")

        response = await self._client.request(
            method, url, json=json_data
        )

        # Check for specific error conditions
        if response.status_code == 404:
            # Try to extract model name from error
            model_name = "unknown"
            if json_data and "model" in json_data:
                model_name = json_data["model"]
            raise OllamaModelNotFoundError(model_name)

        elif response.status_code == 503:
            # Service temporarily unavailable (model busy)
            model_name = "unknown"
            if json_data and "model" in json_data:
                model_name = json_data["model"]
            raise OllamaModelBusyError(model_name)

        elif response.status_code >= 400:
            raise OllamaResponseError(
                f"HTTP {response.status_code}: {response.text}",
                status_code=response.status_code,
                response_body=response.text
            )

        try:
            json_response: Dict[str, Any] = response.json()
            return json_response
        except json.JSONDecodeError as e:
            raise OllamaInvalidResponseError(
                "Failed to parse JSON response from Ollama API",
                response_data=response.text,
                expected_format="JSON"
            ) from e

    async def _handle_streaming_response(
        self,
        method: str,
        url: str,
        json_data: Optional[Dict[str, Any]],
        start_time: float,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Handle streaming HTTP response."""
        if self._client is None:
            raise RuntimeError("HTTP client is not initialized")

        async with self._client.stream(method, url, json=json_data) as response:
            if response.status_code >= 400:
                error_text = await response.aread()
                raise OllamaResponseError(
                    f"HTTP {response.status_code}: {error_text.decode()}",
                    status_code=response.status_code,
                    response_body=error_text.decode()
                )

            async for line in response.aiter_lines():
                if line.strip():
                    try:
                        yield json.loads(line)
                    except json.JSONDecodeError as e:
                        raise OllamaInvalidResponseError(
                            f"Invalid JSON in streaming response: {line}",
                            response_data=line,
                            expected_format="JSON"
                        ) from e
        # This method is a generator, no explicit return needed

    async def generate(self, request: OllamaRequest) -> OllamaResponse:
        """
        Generate text using Ollama model.

        Args:
            request: Generation request parameters

        Returns:
            Generated response from Ollama

        Raises:
            OllamaModelNotFoundError: If requested model is not available
            OllamaConnectionError: If connection to Ollama fails
            OllamaResponseError: If API returns an error
        """
        response_data = await self._make_request(
            "POST", "/api/generate", request.model_dump(exclude_none=True)
        )

        return OllamaResponse(**response_data)

    async def generate_stream(
        self, request: OllamaRequest
    ) -> AsyncGenerator[OllamaResponse, None]:
        """
        Generate text using Ollama model with streaming response.

        Args:
            request: Generation request parameters

        Yields:
            Streaming response chunks from Ollama

        Raises:
            OllamaModelNotFoundError: If requested model is not available
            OllamaConnectionError: If connection to Ollama fails
            OllamaResponseError: If API returns an error
        """
        # Force streaming mode
        request.stream = True

        async_gen = await self._make_request(
            "POST", "/api/generate", request.model_dump(exclude_none=True), stream=True
        )

        async for chunk_data in async_gen:
            yield OllamaResponse(**chunk_data)

    async def chat(
        self,
        model: str,
        messages: List[Dict[str, str]],
        stream: bool = False,
    ) -> Any:  # Using Any to avoid complex Union with AsyncGenerator
        """
        Conduct chat conversation with Ollama model.

        Args:
            model: Model name to use
            messages: List of chat messages
            stream: Whether to stream the response

        Returns:
            Chat response or streaming generator

        Raises:
            OllamaModelNotFoundError: If requested model is not available
            OllamaConnectionError: If connection to Ollama fails
        """
        data = {
            "model": model,
            "messages": messages,
            "stream": stream,
        }

        return await self._make_request("POST", "/api/chat", data, stream=stream)

    async def list_models(self) -> List[OllamaModel]:
        """
        List available models on Ollama server.

        Returns:
            List of available models

        Raises:
            OllamaConnectionError: If connection to Ollama fails
        """
        response_data = await self._make_request("GET", "/api/tags")
        models_response = OllamaModelsResponse(**response_data)
        return models_response.models

    async def pull_model(self, model_name: str) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Pull a model from Ollama registry.

        Args:
            model_name: Name of model to pull

        Yields:
            Progress updates during model download

        Raises:
            OllamaConnectionError: If connection to Ollama fails
            OllamaResponseError: If model pull fails
        """
        data = {"name": model_name}
        async_gen = await self._make_request("POST", "/api/pull", data, stream=True)

        async for chunk in async_gen:
            yield chunk

    async def show_model(self, model_name: str) -> Dict[str, Any]:
        """
        Get detailed information about a specific model.

        Args:
            model_name: Name of model to inspect

        Returns:
            Model details and configuration

        Raises:
            OllamaModelNotFoundError: If model doesn't exist
            OllamaConnectionError: If connection to Ollama fails
        """
        data = {"name": model_name}
        result: Dict[str, Any] = await self._make_request("POST", "/api/show", data)
        return result

    async def health_check(self) -> Dict[str, Any]:
        """
        Check Ollama server health and availability.

        Returns:
            Health status information

        Raises:
            OllamaConnectionError: If connection to Ollama fails
        """
        start_time = time.time()
        try:
            # Simple GET request to root endpoint
            response_data = await self._make_request("GET", "/")
            end_time = time.time()

            return {
                "status": "healthy",
                "response_time_ms": (end_time - start_time) * 1000,
                "server_info": response_data,
            }
        except Exception as e:
            end_time = time.time()
            return {
                "status": "unhealthy",
                "response_time_ms": (end_time - start_time) * 1000,
                "error": str(e),
            }

    async def close(self) -> None:
        """Close the HTTP client and clean up resources."""
        if self._client:
            await self._client.aclose()
            self._client = None

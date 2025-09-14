"""
Data models for LLM integration, specifically Ollama API interactions.

This module defines Pydantic models for:
- Configuration settings
- API request/response structures
- Internal data transfer objects
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class LLMConfig(BaseModel):
    """Configuration settings for LLM integration."""

    base_url: str = Field(
        default="http://localhost:11434",
        description="Base URL for Ollama API server"
    )
    timeout: int = Field(
        default=60,
        ge=1,
        le=300,
        description="Request timeout in seconds"
    )
    default_model: str = Field(
        default="codellama",
        description="Default model name to use for generation"
    )
    max_retries: int = Field(
        default=3,
        ge=0,
        le=10,
        description="Maximum number of retry attempts for failed requests"
    )

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, v: str) -> str:
        """Ensure base_url doesn't end with a slash."""
        return v.rstrip("/")


class OllamaRequest(BaseModel):
    """Request model for Ollama API calls."""

    model: str = Field(description="Name of the model to use")
    prompt: str = Field(description="Input prompt for the model")
    stream: bool = Field(default=False, description="Whether to stream the response")
    format: Optional[str] = Field(default=None, description="Response format (json, etc.)")
    options: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional options for model generation"
    )
    system: Optional[str] = Field(
        default=None,
        description="System prompt to set behavior"
    )
    template: Optional[str] = Field(
        default=None,
        description="Override the model's default template"
    )
    context: Optional[List[int]] = Field(
        default=None,
        description="Context from previous conversation"
    )
    raw: bool = Field(
        default=False,
        description="Bypass the templating system"
    )

    @field_validator("prompt")
    @classmethod
    def validate_prompt(cls, v: str) -> str:
        """Ensure prompt is not empty."""
        if not v.strip():
            raise ValueError("Prompt cannot be empty")
        return v.strip()


class OllamaResponse(BaseModel):
    """Response model for Ollama API calls."""

    model: str = Field(description="Model used for generation")
    created_at: datetime = Field(description="Response creation timestamp")
    response: str = Field(description="Generated text response")
    done: bool = Field(description="Whether generation is complete")
    context: Optional[List[int]] = Field(
        default=None,
        description="Context tokens for conversation continuity"
    )
    total_duration: Optional[int] = Field(
        default=None,
        description="Total time taken in nanoseconds"
    )
    load_duration: Optional[int] = Field(
        default=None,
        description="Time spent loading model in nanoseconds"
    )
    prompt_eval_count: Optional[int] = Field(
        default=None,
        description="Number of tokens in the prompt"
    )
    prompt_eval_duration: Optional[int] = Field(
        default=None,
        description="Time spent evaluating prompt in nanoseconds"
    )
    eval_count: Optional[int] = Field(
        default=None,
        description="Number of tokens generated"
    )
    eval_duration: Optional[int] = Field(
        default=None,
        description="Time spent generating response in nanoseconds"
    )


class OllamaModel(BaseModel):
    """Model information from Ollama API."""

    name: str = Field(description="Model name")
    modified_at: datetime = Field(description="Last modification time")
    size: int = Field(description="Model size in bytes")
    digest: str = Field(description="Model digest/hash")
    details: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional model details"
    )


class OllamaModelsResponse(BaseModel):
    """Response from the models endpoint."""

    models: List[OllamaModel] = Field(description="List of available models")


class GenerationRequest(BaseModel):
    """High-level request for code generation."""

    prompt: str = Field(description="Generation prompt")
    context: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional context for generation"
    )
    model: Optional[str] = Field(
        default=None,
        description="Specific model to use (overrides default)"
    )
    system_prompt: Optional[str] = Field(
        default=None,
        description="System-level instructions"
    )
    max_tokens: Optional[int] = Field(
        default=None,
        ge=1,
        description="Maximum number of tokens to generate"
    )
    temperature: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=2.0,
        description="Sampling temperature for generation"
    )


class GenerationResponse(BaseModel):
    """High-level response from code generation."""

    generated_text: str = Field(description="Generated code or text")
    model_used: str = Field(description="Model that generated the response")
    prompt_tokens: Optional[int] = Field(
        default=None,
        description="Number of tokens in input prompt"
    )
    completion_tokens: Optional[int] = Field(
        default=None,
        description="Number of tokens in generated response"
    )
    total_duration_ms: Optional[float] = Field(
        default=None,
        description="Total generation time in milliseconds"
    )
    context_used: Dict[str, Any] = Field(
        default_factory=dict,
        description="Context information used in generation"
    )


class HealthCheckResponse(BaseModel):
    """Response from health check operations."""

    status: str = Field(description="Health status (healthy, unhealthy, unknown)")
    ollama_available: bool = Field(description="Whether Ollama is accessible")
    models_available: List[str] = Field(
        default_factory=list,
        description="List of available model names"
    )
    default_model_ready: bool = Field(
        description="Whether the default model is available"
    )
    response_time_ms: Optional[float] = Field(
        default=None,
        description="API response time in milliseconds"
    )
    error_message: Optional[str] = Field(
        default=None,
        description="Error message if unhealthy"
    )

"""
Data models for LLM integration, specifically Ollama API interactions.

This module defines Pydantic models for:
- Configuration settings
- API request/response structures
- Internal data transfer objects
"""

from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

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


class FileType(str, Enum):
    """Supported file types for code extraction."""

    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    HTML = "html"
    CSS = "css"
    JSON = "json"
    YAML = "yaml"
    TOML = "toml"
    MARKDOWN = "markdown"
    TEXT = "text"
    DOCKERFILE = "dockerfile"
    SHELL = "shell"
    SQL = "sql"
    UNKNOWN = "unknown"


class ExtractedFile(BaseModel):
    """Represents a single file extracted from LLM response."""

    path: str = Field(description="Relative file path within the application")
    content: str = Field(description="File content")
    file_type: FileType = Field(description="Detected file type")
    language: Optional[str] = Field(
        default=None,
        description="Programming language if applicable"
    )
    dependencies: List[str] = Field(
        default_factory=list,
        description="Dependencies detected in this file"
    )
    description: Optional[str] = Field(
        default=None,
        description="File description from LLM response"
    )
    is_executable: bool = Field(
        default=False,
        description="Whether the file should be executable"
    )

    @field_validator("path")
    @classmethod
    def validate_path(cls, v: str) -> str:
        """Ensure path is clean and relative."""
        # Handle both Windows and Unix style absolute paths
        if v.startswith('/') or (len(v) > 1 and v[1] == ':'):
            # Unix style absolute path or Windows drive letter
            v = v.lstrip('/')
            if len(v) > 1 and v[1] == ':':
                # Windows absolute path like C:\path\file.py - take everything after drive
                v = v[3:] if len(v) > 3 else ""

        if not v:
            v = "file"  # Default fallback

        path = Path(v)
        # Additional check for pathlib absolute detection
        if path.is_absolute():
            parts = path.parts[1:] if path.parts else ("file",)
            path = Path(*parts) if parts else Path("file")

        return str(path).replace("\\", "/")  # Normalize to forward slashes

    @field_validator("content")
    @classmethod
    def validate_content(cls, v: str) -> str:
        """Ensure content is not empty."""
        if not v.strip():
            raise ValueError("File content cannot be empty")
        return v


class BuildInstruction(BaseModel):
    """Build or setup instruction extracted from LLM response."""

    step: int = Field(description="Step number in the build process")
    command: str = Field(description="Command to execute")
    description: str = Field(description="Human-readable description of the step")
    working_directory: Optional[str] = Field(
        default=None,
        description="Directory where command should be executed"
    )
    environment_vars: Dict[str, str] = Field(
        default_factory=dict,
        description="Environment variables needed for this step"
    )
    is_optional: bool = Field(
        default=False,
        description="Whether this step is optional"
    )


class ApplicationMetadata(BaseModel):
    """Metadata for the extracted application."""

    name: str = Field(description="Application name")
    description: Optional[str] = Field(
        default=None,
        description="Application description"
    )
    application_type: str = Field(description="Type of application (web, cli, library, etc.)")
    version: str = Field(default="0.1.0", description="Application version")
    dependencies: Dict[str, List[str]] = Field(
        default_factory=dict,
        description="Dependencies by package manager (npm, pip, etc.)"
    )
    environment_requirements: Dict[str, str] = Field(
        default_factory=dict,
        description="Required environment variables and their descriptions"
    )
    build_instructions: List[BuildInstruction] = Field(
        default_factory=list,
        description="Step-by-step build/setup instructions"
    )
    entry_points: Dict[str, str] = Field(
        default_factory=dict,
        description="Entry points (main files, start scripts, etc.)"
    )
    ports: List[int] = Field(
        default_factory=list,
        description="Ports used by the application"
    )


class ExtractedApplication(BaseModel):
    """Complete application extracted from LLM response."""

    metadata: ApplicationMetadata = Field(description="Application metadata")
    files: List[ExtractedFile] = Field(description="All files in the application")
    structure_valid: bool = Field(
        default=True,
        description="Whether the extracted structure appears valid"
    )
    parsing_warnings: List[str] = Field(
        default_factory=list,
        description="Warnings encountered during parsing"
    )
    extraction_confidence: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Confidence score for the extraction quality"
    )

    @property
    def file_paths(self) -> Set[str]:
        """Get set of all file paths in the application."""
        return {file.path for file in self.files}

    @property
    def total_files(self) -> int:
        """Get total number of files."""
        return len(self.files)

    @property
    def total_lines(self) -> int:
        """Get total lines of code across all files."""
        return sum(len(file.content.splitlines()) for file in self.files)

    def get_files_by_type(self, file_type: FileType) -> List[ExtractedFile]:
        """Get all files of a specific type."""
        return [file for file in self.files if file.file_type == file_type]

    def get_file_by_path(self, path: str) -> Optional[ExtractedFile]:
        """Get a specific file by its path."""
        normalized_path = str(Path(path)).replace("\\", "/")
        for file in self.files:
            if file.path == normalized_path:
                return file
        return None


class ApplicationGenerationResponse(BaseModel):
    """Enhanced response that includes extracted application structure."""

    raw_response: GenerationResponse = Field(description="Original LLM generation response")
    extracted_application: Optional[ExtractedApplication] = Field(
        default=None,
        description="Extracted and structured application code"
    )
    parsing_success: bool = Field(description="Whether parsing was successful")
    parsing_errors: List[str] = Field(
        default_factory=list,
        description="Errors encountered during parsing"
    )
    parser_used: str = Field(description="Name/version of parser used")

    @property
    def has_valid_application(self) -> bool:
        """Check if a valid application was extracted."""
        return (
            self.parsing_success and
            self.extracted_application is not None and
            self.extracted_application.structure_valid and
            self.extracted_application.total_files > 0
        )

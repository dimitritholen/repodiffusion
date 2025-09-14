"""
LLM Integration Package for Repo Diffusion.

This package provides local Large Language Model integration capabilities,
specifically designed for Ollama-based code generation and analysis.

The package follows clean architecture principles with:
- OllamaClient: Low-level HTTP API wrapper
- LLMService: Abstract interface for LLM operations
- OllamaLLMService: Concrete Ollama implementation
"""

from .client import OllamaClient
from .exceptions import (
    LLMException,
    OllamaConnectionError,
    OllamaModelNotFoundError,
    OllamaResponseError,
)
from .models import (
    ApplicationGenerationResponse,
    ApplicationMetadata,
    BuildInstruction,
    ExtractedApplication,
    ExtractedFile,
    FileType,
    GenerationResponse,
    LLMConfig,
    OllamaRequest,
    OllamaResponse,
)
from .prompt_engineering import (
    ApplicationPromptStrategy,
    CLIApplicationPromptStrategy,
    EnhancedPrompt,
    LibraryPromptStrategy,
    OperationType,
    PromptContext,
    PromptEngineer,
    WebApplicationPromptStrategy,
)
from .response_parser import ApplicationResponseParser, create_application_response_parser
from .service import LLMService, OllamaLLMService

__all__ = [
    # Exceptions
    "LLMException",
    "OllamaConnectionError",
    "OllamaModelNotFoundError",
    "OllamaResponseError",
    # Core Models
    "LLMConfig",
    "OllamaRequest",
    "OllamaResponse",
    "GenerationResponse",
    # Application Parsing Models
    "ApplicationGenerationResponse",
    "ApplicationMetadata",
    "BuildInstruction",
    "ExtractedApplication",
    "ExtractedFile",
    "FileType",
    # Services
    "LLMService",
    "OllamaLLMService",
    # Clients
    "OllamaClient",
    # Response Parsing
    "ApplicationResponseParser",
    "create_application_response_parser",
    # Prompt Engineering
    "ApplicationPromptStrategy",
    "CLIApplicationPromptStrategy",
    "EnhancedPrompt",
    "LibraryPromptStrategy",
    "OperationType",
    "PromptContext",
    "PromptEngineer",
    "WebApplicationPromptStrategy",
]

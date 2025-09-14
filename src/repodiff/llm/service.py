"""
High-level LLM service interfaces and implementations.

This module provides business-logic-focused interfaces for LLM operations,
abstracting away the low-level API details and providing application-specific
functionality for code generation and analysis.
"""

import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from .client import OllamaClient
from .exceptions import (
    LLMServiceError,
    OllamaConnectionError,
    OllamaModelNotFoundError,
)
from .models import (
    ApplicationGenerationResponse,
    GenerationResponse,
    HealthCheckResponse,
    LLMConfig,
    OllamaRequest,
)
from .prompt_engineering import (
    OperationType,
    PromptContext,
    PromptEngineer,
)
from .response_parser import create_application_response_parser

logger = logging.getLogger(__name__)


class LLMService(ABC):
    """
    Abstract interface for Large Language Model services.

    Defines high-level operations for code generation, requirement analysis,
    and other LLM-based tasks. Implementations provide specific LLM backends
    while maintaining consistent business logic interfaces.
    """

    @abstractmethod
    async def generate_code(
        self,
        prompt: str,
        context: Optional[Dict[str, Any]] = None,
        model: Optional[str] = None,
    ) -> GenerationResponse:
        """
        Generate code based on prompt and context.

        Args:
            prompt: Code generation prompt
            context: Additional context for generation
            model: Optional model override

        Returns:
            Generated code response

        Raises:
            LLMServiceError: For service-level errors
        """

    @abstractmethod
    async def analyze_requirements(
        self,
        requirements: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Analyze requirements document and extract structured information.

        Args:
            requirements: Requirements document text
            context: Additional analysis context

        Returns:
            Structured analysis results

        Raises:
            LLMServiceError: For analysis failures
        """

    @abstractmethod
    async def suggest_improvements(
        self,
        code: str,
        errors: List[str],
        context: Optional[Dict[str, Any]] = None,
    ) -> GenerationResponse:
        """
        Suggest code improvements based on errors and context.

        Args:
            code: Current code to improve
            errors: List of error messages or issues
            context: Additional context for improvement

        Returns:
            Suggested improvements

        Raises:
            LLMServiceError: For improvement generation failures
        """

    @abstractmethod
    async def health_check(self) -> HealthCheckResponse:
        """
        Check service health and availability.

        Returns:
            Health status information

        Raises:
            LLMServiceError: For health check failures
        """

    @abstractmethod
    async def get_available_models(self) -> List[str]:
        """
        Get list of available models.

        Returns:
            List of model names

        Raises:
            LLMServiceError: For model listing failures
        """

    @abstractmethod
    async def generate_application_code(
        self,
        operation_type: OperationType,
        application_type: str,
        context: Optional[PromptContext] = None,
        model: Optional[str] = None,
    ) -> GenerationResponse:
        """
        Generate application-specific code using specialized prompts.

        Args:
            operation_type: Type of operation (scaffold, refinement, etc.)
            application_type: Target application type
            context: Optional context for prompt generation
            model: Optional model override

        Returns:
            Generated code response

        Raises:
            LLMServiceError: For generation failures
        """

    @abstractmethod
    async def generate_complete_application(
        self,
        operation_type: OperationType,
        application_type: str,
        context: Optional[PromptContext] = None,
        model: Optional[str] = None,
    ) -> ApplicationGenerationResponse:
        """
        Generate complete application with structured parsing.

        This method combines application-aware code generation with response
        parsing to extract structured application files and metadata.

        Args:
            operation_type: Type of operation (scaffold, refinement, etc.)
            application_type: Target application type
            context: Optional context for prompt generation
            model: Optional model override

        Returns:
            Enhanced response with parsed application structure

        Raises:
            LLMServiceError: For generation or parsing failures
        """


class OllamaLLMService(LLMService):
    """
    Concrete implementation of LLMService using Ollama backend.

    Provides business logic implementation for code generation tasks,
    with Ollama-specific optimizations and prompt engineering.
    """

    def __init__(self, config: LLMConfig) -> None:
        """Initialize Ollama LLM service with configuration."""
        self.config = config
        self.client = OllamaClient(config)
        self._prompts = self._initialize_prompts()
        self.prompt_engineer = PromptEngineer()
        self.response_parser = create_application_response_parser()

    def _initialize_prompts(self) -> Dict[str, str]:
        """Initialize system prompts for different operations."""
        return {
            "code_generation": """You are an expert software engineer specializing in clean, maintainable code generation.

Follow these principles:
- Write clean, readable code with appropriate comments
- Follow language-specific best practices and conventions
- Include proper error handling where appropriate
- Use meaningful variable and function names
- Structure code for maintainability and testability

Generate code that directly addresses the requirements. Focus on correctness and clarity.""",

            "requirements_analysis": """You are an expert business analyst and software architect.

Analyze the provided requirements and extract:
- Core functional requirements
- Non-functional requirements (performance, security, etc.)
- Suggested application architecture
- Technology recommendations
- Potential risks and considerations

Provide structured, actionable analysis that can guide implementation decisions.""",

            "code_improvement": """You are an expert code reviewer and software engineer.

Analyze the provided code and error messages, then suggest specific improvements:
- Fix identified errors and issues
- Improve code quality and maintainability
- Optimize performance where appropriate
- Enhance error handling and robustness
- Maintain existing functionality while fixing problems

Provide clear, implementable suggestions with explanations."""
        }

    async def generate_code(
        self,
        prompt: str,
        context: Optional[Dict[str, Any]] = None,
        model: Optional[str] = None,
    ) -> GenerationResponse:
        """Generate code using Ollama backend."""
        try:
            # Construct enhanced prompt with context
            enhanced_prompt = self._build_code_generation_prompt(prompt, context)

            # Use specified model or default
            model_name = model or self.config.default_model

            logger.info(f"Generating code using model: {model_name}")

            async with self.client as client:
                request = OllamaRequest(
                    model=model_name,
                    prompt=enhanced_prompt,
                    system=self._prompts["code_generation"],
                )

                response = await client.generate(request)

                return GenerationResponse(
                    generated_text=response.response,
                    model_used=response.model,
                    prompt_tokens=response.prompt_eval_count,
                    completion_tokens=response.eval_count,
                    total_duration_ms=(
                        response.total_duration / 1_000_000
                        if response.total_duration else None
                    ),
                    context_used=context or {},
                )

        except (OllamaConnectionError, OllamaModelNotFoundError) as e:
            logger.error(f"Ollama error during code generation: {e}")
            raise LLMServiceError(
                f"Code generation failed: {e!s}",
                operation="generate_code",
                service_context={"prompt": prompt[:100], "model": model_name}
            ) from e

        except Exception as e:
            logger.error(f"Unexpected error during code generation: {e}")
            raise LLMServiceError(
                f"Unexpected error in code generation: {e!s}",
                operation="generate_code"
            ) from e

    async def analyze_requirements(
        self,
        requirements: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Analyze requirements using structured prompting."""
        try:
            analysis_prompt = self._build_requirements_analysis_prompt(
                requirements, context
            )

            logger.info("Analyzing requirements document")

            async with self.client as client:
                request = OllamaRequest(
                    model=self.config.default_model,
                    prompt=analysis_prompt,
                    system=self._prompts["requirements_analysis"],
                    format="json",  # Request structured JSON response
                )

                response = await client.generate(request)

                # Attempt to parse structured response
                try:
                    import json
                    analysis_result: Dict[str, Any] = json.loads(response.response)
                except json.JSONDecodeError:
                    # Fallback to text response
                    logger.warning("Could not parse structured analysis, using text")
                    analysis_result = {
                        "analysis": response.response,
                        "structured": False,
                    }

                return analysis_result

        except Exception as e:
            logger.error(f"Requirements analysis failed: {e}")
            raise LLMServiceError(
                f"Requirements analysis failed: {e!s}",
                operation="analyze_requirements"
            ) from e

    async def suggest_improvements(
        self,
        code: str,
        errors: List[str],
        context: Optional[Dict[str, Any]] = None,
    ) -> GenerationResponse:
        """Suggest code improvements based on errors."""
        try:
            improvement_prompt = self._build_improvement_prompt(code, errors, context)

            logger.info(f"Suggesting improvements for {len(errors)} error(s)")

            async with self.client as client:
                request = OllamaRequest(
                    model=self.config.default_model,
                    prompt=improvement_prompt,
                    system=self._prompts["code_improvement"],
                )

                response = await client.generate(request)

                return GenerationResponse(
                    generated_text=response.response,
                    model_used=response.model,
                    prompt_tokens=response.prompt_eval_count,
                    completion_tokens=response.eval_count,
                    total_duration_ms=(
                        response.total_duration / 1_000_000
                        if response.total_duration else None
                    ),
                    context_used={
                        "error_count": len(errors),
                        "code_length": len(code),
                        **(context or {}),
                    },
                )

        except Exception as e:
            logger.error(f"Code improvement suggestion failed: {e}")
            raise LLMServiceError(
                f"Code improvement failed: {e!s}",
                operation="suggest_improvements"
            ) from e

    async def health_check(self) -> HealthCheckResponse:
        """Check Ollama service health."""
        try:
            async with self.client as client:
                # Check basic connectivity
                health_info = await client.health_check()

                # Get available models
                try:
                    models = await client.list_models()
                    model_names = [model.name for model in models]
                    default_model_ready = self.config.default_model in model_names
                except Exception:
                    model_names = []
                    default_model_ready = False

                return HealthCheckResponse(
                    status="healthy" if health_info["status"] == "healthy" else "unhealthy",
                    ollama_available=health_info["status"] == "healthy",
                    models_available=model_names,
                    default_model_ready=default_model_ready,
                    response_time_ms=health_info.get("response_time_ms"),
                    error_message=health_info.get("error") if health_info["status"] != "healthy" else None,
                )

        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return HealthCheckResponse(
                status="unhealthy",
                ollama_available=False,
                models_available=[],
                default_model_ready=False,
                error_message=str(e),
            )

    async def get_available_models(self) -> List[str]:
        """Get list of available models from Ollama."""
        try:
            async with self.client as client:
                models = await client.list_models()
                return [model.name for model in models]

        except Exception as e:
            logger.error(f"Failed to get available models: {e}")
            raise LLMServiceError(
                f"Failed to retrieve models: {e!s}",
                operation="get_available_models"
            ) from e

    async def generate_application_code(
        self,
        operation_type: OperationType,
        application_type: str,
        context: Optional[PromptContext] = None,
        model: Optional[str] = None,
    ) -> GenerationResponse:
        """Generate application-specific code using specialized prompts."""
        try:
            # Use the prompt engineer to generate application-aware prompts
            enhanced_prompt = self.prompt_engineer.generate_prompt(
                operation_type=operation_type,
                application_type=application_type,
                context=context
            )

            # Use specified model or default
            model_name = model or self.config.default_model

            logger.info(
                f"Generating {operation_type.value} code for {application_type} "
                f"using model: {model_name}"
            )

            async with self.client as client:
                # Create Ollama request with enhanced prompt
                request = OllamaRequest(
                    model=model_name,
                    prompt=enhanced_prompt.user_prompt,
                    system=enhanced_prompt.system_prompt,
                    format=enhanced_prompt.format_instruction,
                )

                # Apply generation parameters if specified
                if enhanced_prompt.temperature is not None:
                    request.options["temperature"] = enhanced_prompt.temperature
                if enhanced_prompt.max_tokens is not None:
                    request.options["num_predict"] = enhanced_prompt.max_tokens

                response = await client.generate(request)

                # Create generation response with enhanced metadata
                context_data = context.custom_context if context else {}
                context_data.update({
                    "operation_type": operation_type.value,
                    "application_type": application_type,
                    "enhanced_prompt_used": True,
                    "temperature": enhanced_prompt.temperature,
                    "max_tokens": enhanced_prompt.max_tokens,
                })

                return GenerationResponse(
                    generated_text=response.response,
                    model_used=response.model,
                    prompt_tokens=response.prompt_eval_count,
                    completion_tokens=response.eval_count,
                    total_duration_ms=(
                        response.total_duration / 1_000_000
                        if response.total_duration else None
                    ),
                    context_used=context_data,
                )

        except ValueError as e:
            # Handle prompt engineering errors (unsupported app type, etc.)
            logger.error(f"Prompt engineering error: {e}")
            raise LLMServiceError(
                f"Prompt generation failed: {e!s}",
                operation="generate_application_code",
                service_context={
                    "operation_type": operation_type.value,
                    "application_type": application_type,
                    "model": model_name
                }
            ) from e

        except (OllamaConnectionError, OllamaModelNotFoundError) as e:
            logger.error(f"Ollama error during application code generation: {e}")
            raise LLMServiceError(
                f"Application code generation failed: {e!s}",
                operation="generate_application_code",
                service_context={
                    "operation_type": operation_type.value,
                    "application_type": application_type,
                    "model": model_name
                }
            ) from e

        except Exception as e:
            logger.error(f"Unexpected error during application code generation: {e}")
            raise LLMServiceError(
                f"Unexpected error in application code generation: {e!s}",
                operation="generate_application_code"
            ) from e

    async def generate_complete_application(
        self,
        operation_type: OperationType,
        application_type: str,
        context: Optional[PromptContext] = None,
        model: Optional[str] = None,
    ) -> ApplicationGenerationResponse:
        """Generate complete application with structured parsing."""
        try:
            logger.info(
                f"Generating complete {operation_type.value} application "
                f"of type {application_type}"
            )

            # First generate the raw application code
            raw_response = await self.generate_application_code(
                operation_type=operation_type,
                application_type=application_type,
                context=context,
                model=model,
            )

            # Parse the response to extract structured application
            parsed_response = self.response_parser.parse_application_response(
                response=raw_response,
                expected_app_type=application_type,
            )

            logger.info(
                f"Application parsing complete: "
                f"success={parsed_response.parsing_success}, "
                f"files={parsed_response.extracted_application.total_files if parsed_response.extracted_application else 0}"
            )

            return parsed_response

        except LLMServiceError:
            # Re-raise LLMServiceError from generate_application_code
            raise

        except Exception as e:
            logger.error(f"Unexpected error during complete application generation: {e}")
            raise LLMServiceError(
                f"Complete application generation failed: {e!s}",
                operation="generate_complete_application",
                service_context={
                    "operation_type": operation_type.value,
                    "application_type": application_type,
                    "model": model or self.config.default_model,
                }
            ) from e

    def get_supported_application_types(self) -> List[str]:
        """Get list of application types supported by the prompt engineer."""
        return self.prompt_engineer.get_available_applications()

    def create_prompt_context(
        self,
        operation_type: OperationType,
        application_type: str,
        **kwargs: Any
    ) -> PromptContext:
        """Create a prompt context for application-aware generation."""
        return self.prompt_engineer.create_context(
            operation_type=operation_type,
            application_type=application_type,
            **kwargs
        )

    def _build_code_generation_prompt(
        self,
        prompt: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Build enhanced prompt for code generation."""
        enhanced_prompt = prompt

        if context:
            if "language" in context:
                enhanced_prompt += f"\n\nTarget language: {context['language']}"

            if "framework" in context:
                enhanced_prompt += f"\nFramework: {context['framework']}"

            if "requirements" in context:
                enhanced_prompt += f"\nRequirements: {context['requirements']}"

            if "constraints" in context:
                enhanced_prompt += f"\nConstraints: {context['constraints']}"

        return enhanced_prompt

    def _build_requirements_analysis_prompt(
        self,
        requirements: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Build structured prompt for requirements analysis."""
        prompt = f"""Please analyze the following requirements document:

{requirements}

Provide a structured analysis including:
1. Core functional requirements
2. Non-functional requirements
3. Suggested application type and architecture
4. Technology recommendations
5. Potential risks and considerations
6. Implementation complexity assessment

Respond in JSON format with clear sections for each analysis area."""

        if context and "domain" in context:
            prompt += f"\n\nDomain context: {context['domain']}"

        return prompt

    def _build_improvement_prompt(
        self,
        code: str,
        errors: List[str],
        context: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Build prompt for code improvement suggestions."""
        prompt = f"""Please analyze the following code and suggest improvements to fix the identified errors:

Current code:
```
{code}
```

Identified errors:
{chr(10).join(f'- {error}' for error in errors)}

Please provide:
1. Specific fixes for each identified error
2. Improved code that addresses all issues
3. Explanation of changes made
4. Additional recommendations for code quality improvement"""

        if context:
            if "language" in context:
                prompt += f"\n\nLanguage: {context['language']}"
            if "standards" in context:
                prompt += f"\nCoding standards: {context['standards']}"

        return prompt

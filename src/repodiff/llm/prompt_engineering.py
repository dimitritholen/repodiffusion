"""
Application-aware prompt engineering system for Repo Diffusion.

This module provides specialized prompt generation based on application type,
operation context, and project requirements. It orchestrates different prompt
strategies to optimize LLM responses for specific development scenarios.
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from repodiff.core import Requirements

logger = logging.getLogger(__name__)


class OperationType(Enum):
    """Different types of LLM operations requiring specialized prompts."""

    SCAFFOLD_GENERATION = "scaffold_generation"
    CODE_REFINEMENT = "code_refinement"
    ERROR_FIXING = "error_fixing"
    REQUIREMENTS_ANALYSIS = "requirements_analysis"
    ARCHITECTURE_DESIGN = "architecture_design"


@dataclass
class PromptContext:
    """Context information for prompt generation."""

    operation_type: OperationType
    application_type: str
    requirements: Optional[Requirements] = None
    existing_code: Optional[str] = None
    errors: List[str] = field(default_factory=list)
    iteration_count: int = 0
    custom_context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EnhancedPrompt:
    """Complete prompt structure with system and user components."""

    system_prompt: str
    user_prompt: str
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    format_instruction: Optional[str] = None  # e.g., "json", "code"


class ApplicationPromptStrategy(ABC):
    """Abstract base for application-specific prompt strategies."""

    @property
    @abstractmethod
    def application_type(self) -> str:
        """The application type this strategy handles."""
        pass

    @abstractmethod
    def generate_scaffold_prompt(self, context: PromptContext) -> EnhancedPrompt:
        """Generate prompt for initial code scaffolding."""
        pass

    @abstractmethod
    def generate_refinement_prompt(self, context: PromptContext) -> EnhancedPrompt:
        """Generate prompt for iterative code refinement."""
        pass

    @abstractmethod
    def generate_error_fixing_prompt(self, context: PromptContext) -> EnhancedPrompt:
        """Generate prompt for error correction."""
        pass

    @abstractmethod
    def generate_requirements_analysis_prompt(self, context: PromptContext) -> EnhancedPrompt:
        """Generate prompt for requirements analysis."""
        pass

    def generate_architecture_prompt(self, context: PromptContext) -> EnhancedPrompt:
        """Generate prompt for architecture design (default implementation)."""
        system_prompt = f"""You are an expert software architect specializing in {self.application_type} applications.

Analyze the requirements and design a clean, maintainable architecture following these principles:
- Single Responsibility Principle
- Open/Closed Principle
- Dependency Inversion
- Clear separation of concerns
- Testability and maintainability

Provide a structured architecture design with clear module boundaries and interfaces."""

        user_prompt = f"""Design an architecture for this {self.application_type} application:

Requirements:
{context.requirements.text if context.requirements else 'No specific requirements provided'}

Please provide:
1. High-level architecture overview
2. Module/component breakdown
3. Data flow design
4. Interface definitions
5. Technology stack recommendations
6. Testing strategy

Focus on clean architecture patterns suitable for {self.application_type} applications."""

        return EnhancedPrompt(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.3,  # Lower temperature for architectural decisions
            format_instruction="json"
        )


class WebApplicationPromptStrategy(ApplicationPromptStrategy):
    """Prompt strategy for web applications (React + FastAPI)."""

    @property
    def application_type(self) -> str:
        return "webapp"

    def generate_scaffold_prompt(self, context: PromptContext) -> EnhancedPrompt:
        system_prompt = """You are an expert full-stack web developer specializing in modern web applications.

Create clean, production-ready code using these technologies:
- Frontend: React with TypeScript, functional components, hooks
- Backend: FastAPI with Python, async/await patterns
- Database: SQLAlchemy with SQLite for development
- Authentication: JWT-based auth with proper security
- Testing: pytest for backend, jest/testing-library for frontend
- Build tools: Vite for frontend, uvicorn for backend

Follow these principles:
- Component-based architecture
- RESTful API design
- Proper error handling and validation
- Responsive design principles
- Security best practices
- Comprehensive testing"""

        features_text = ""
        if context.requirements and context.requirements.features:
            features_text = "\nKey features to implement:\n" + "\n".join(f"- {feature}" for feature in context.requirements.features)

        user_prompt = f"""Generate a complete web application scaffold with the following requirements:

{context.requirements.text if context.requirements else 'Create a modern web application'}
{features_text}

Provide a complete project structure including:
1. Frontend React application with TypeScript
2. Backend FastAPI application with proper routing
3. Database models and migrations
4. Authentication system
5. API endpoints for all features
6. Basic styling and responsive layout
7. Unit and integration tests
8. Docker configuration
9. README with setup instructions

Structure the response as a complete project with clear file organization."""

        return EnhancedPrompt(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.2,
            max_tokens=4000
        )

    def generate_refinement_prompt(self, context: PromptContext) -> EnhancedPrompt:
        system_prompt = """You are an expert web developer performing code review and improvement.

Focus on these web application quality aspects:
- React component optimization and reusability
- FastAPI endpoint efficiency and error handling
- Database query optimization
- Frontend state management
- API integration patterns
- Security vulnerabilities
- Performance bottlenecks
- Accessibility compliance
- Mobile responsiveness"""

        iteration_context = ""
        if context.iteration_count > 0:
            iteration_context = f"\nThis is iteration #{context.iteration_count} of refinement. Focus on incremental improvements."

        user_prompt = f"""Improve this web application code:

Current Code:
```
{context.existing_code or 'No existing code provided'}
```

Issues to address:
{chr(10).join(f'- {error}' for error in context.errors) if context.errors else 'General code quality improvement'}
{iteration_context}

Provide specific improvements for:
1. Code structure and organization
2. Performance optimizations
3. Security enhancements
4. User experience improvements
5. Test coverage gaps
6. Documentation updates

Return only the improved code with clear explanations for changes made."""

        return EnhancedPrompt(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.1
        )

    def generate_error_fixing_prompt(self, context: PromptContext) -> EnhancedPrompt:
        system_prompt = """You are an expert web developer debugging and fixing application issues.

Common web application error categories:
- Frontend: Component lifecycle, state management, API integration
- Backend: Route handlers, database operations, authentication
- Integration: CORS, API contracts, data validation
- Build/Deploy: Bundle optimization, environment configuration

Provide targeted fixes that maintain code quality and don't introduce regressions."""

        user_prompt = f"""Fix the following errors in this web application:

Code with Issues:
```
{context.existing_code or 'No code provided'}
```

Errors to Fix:
{chr(10).join(f'- {error}' for error in context.errors)}

For each error:
1. Identify the root cause
2. Provide the specific fix
3. Explain why this solution works
4. Suggest preventive measures

Return the corrected code with detailed explanations."""

        return EnhancedPrompt(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.1,
            max_tokens=3000
        )

    def generate_requirements_analysis_prompt(self, context: PromptContext) -> EnhancedPrompt:
        system_prompt = """You are an expert web application analyst and architect.

Analyze requirements for web applications considering:
- User interface requirements and user experience
- Backend API and data management needs
- Database design and scalability
- Authentication and authorization
- Third-party integrations
- Performance and security requirements
- Deployment and infrastructure needs"""

        user_prompt = f"""Analyze these web application requirements:

Requirements Document:
{context.requirements.text if context.requirements else 'No requirements provided'}

Provide a structured analysis including:
1. Core functional requirements (user stories)
2. Frontend requirements (UI/UX, components)
3. Backend requirements (APIs, business logic)
4. Database requirements (entities, relationships)
5. Non-functional requirements (performance, security)
6. Technology stack recommendations
7. Development timeline estimation
8. Potential risks and mitigation strategies

Format the response as structured JSON with clear categorization."""

        return EnhancedPrompt(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.3,
            format_instruction="json"
        )


class CLIApplicationPromptStrategy(ApplicationPromptStrategy):
    """Prompt strategy for command-line applications."""

    @property
    def application_type(self) -> str:
        return "cli"

    def generate_scaffold_prompt(self, context: PromptContext) -> EnhancedPrompt:
        system_prompt = """You are an expert CLI application developer.

Create robust command-line applications using:
- Click or Typer for command parsing
- Rich for beautiful terminal output
- Proper argument validation and help text
- Configuration file support (YAML/TOML)
- Comprehensive error handling
- Cross-platform compatibility
- Logging and debugging capabilities
- Shell completion support

Follow CLI best practices:
- Clear command hierarchy
- Consistent option naming
- Meaningful exit codes
- Pipe-friendly output
- Progressive disclosure of complexity"""

        user_prompt = f"""Create a complete CLI application scaffold:

Requirements:
{context.requirements.text if context.requirements else 'Create a professional CLI tool'}

Generate:
1. Main CLI entry point with command groups
2. Individual command modules
3. Configuration management
4. Input validation and error handling
5. Help documentation and examples
6. Testing framework setup
7. Installation and packaging files
8. README with usage examples

Structure as a complete Python package with proper CLI patterns."""

        return EnhancedPrompt(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.2,
            max_tokens=3500
        )

    def generate_refinement_prompt(self, context: PromptContext) -> EnhancedPrompt:
        system_prompt = """You are an expert CLI developer improving command-line applications.

Focus on CLI-specific quality aspects:
- Command interface consistency
- Argument parsing and validation
- Output formatting and clarity
- Error messaging and user guidance
- Performance for large inputs
- Memory efficiency
- Cross-platform compatibility
- Shell integration features"""

        user_prompt = f"""Improve this CLI application code:

Current Code:
```
{context.existing_code or 'No existing code provided'}
```

Issues to address:
{chr(10).join(f'- {error}' for error in context.errors) if context.errors else 'General CLI quality improvement'}

Provide improvements for:
1. Command structure and usability
2. Input validation and error handling
3. Output formatting and user experience
4. Performance optimization
5. Cross-platform compatibility
6. Documentation and help text

Return improved code with explanations for changes."""

        return EnhancedPrompt(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.1
        )

    def generate_error_fixing_prompt(self, context: PromptContext) -> EnhancedPrompt:
        system_prompt = """You are an expert CLI developer debugging command-line applications.

Common CLI error patterns:
- Argument parsing issues
- File system operations
- Process execution and pipes
- Configuration loading
- Platform-specific problems
- User input validation
- Output formatting errors"""

        user_prompt = f"""Fix these CLI application errors:

Code with Issues:
```
{context.existing_code or 'No code provided'}
```

Errors to Fix:
{chr(10).join(f'- {error}' for error in context.errors)}

For each error:
1. Diagnose the CLI-specific issue
2. Provide the targeted fix
3. Ensure cross-platform compatibility
4. Add proper error handling

Return corrected code with detailed explanations."""

        return EnhancedPrompt(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.1
        )

    def generate_requirements_analysis_prompt(self, context: PromptContext) -> EnhancedPrompt:
        system_prompt = """You are an expert CLI application analyst.

Analyze requirements for command-line tools considering:
- User workflows and command sequences
- Input/output data formats
- Configuration requirements
- Integration with system tools
- Performance for batch operations
- Cross-platform deployment needs"""

        user_prompt = f"""Analyze these CLI application requirements:

Requirements:
{context.requirements.text if context.requirements else 'No requirements provided'}

Provide analysis including:
1. Command structure and user workflows
2. Input/output requirements
3. Configuration and customization needs
4. System integration requirements
5. Performance and scalability needs
6. Platform compatibility requirements
7. Installation and distribution strategy
8. Testing approach for CLI applications

Format as structured JSON analysis."""

        return EnhancedPrompt(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.3,
            format_instruction="json"
        )


class LibraryPromptStrategy(ApplicationPromptStrategy):
    """Prompt strategy for library/package development."""

    @property
    def application_type(self) -> str:
        return "library"

    def generate_scaffold_prompt(self, context: PromptContext) -> EnhancedPrompt:
        system_prompt = """You are an expert library developer creating reusable packages.

Create professional libraries with:
- Clean, documented public APIs
- Comprehensive type hints
- Extensive test coverage
- Clear documentation and examples
- Semantic versioning
- Backwards compatibility considerations
- Minimal dependencies
- Performance optimization

Follow library best practices:
- Single responsibility principle
- Intuitive API design
- Comprehensive error handling
- Thread safety where applicable
- Memory efficiency
- Extensive testing"""

        user_prompt = f"""Create a complete library/package scaffold:

Requirements:
{context.requirements.text if context.requirements else 'Create a reusable library'}

Generate:
1. Core library modules with clean APIs
2. Comprehensive type definitions
3. Complete test suite (unit, integration)
4. API documentation with examples
5. Usage examples and tutorials
6. Package configuration (setup.py/pyproject.toml)
7. CI/CD pipeline configuration
8. Contributing guidelines

Structure as a publishable Python package with professional standards."""

        return EnhancedPrompt(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.2,
            max_tokens=3500
        )

    def generate_refinement_prompt(self, context: PromptContext) -> EnhancedPrompt:
        system_prompt = """You are an expert library developer improving package quality.

Focus on library-specific aspects:
- API design and consistency
- Performance optimization
- Memory usage efficiency
- Thread safety
- Error handling patterns
- Documentation completeness
- Test coverage and quality
- Backwards compatibility"""

        user_prompt = f"""Improve this library code:

Current Code:
```
{context.existing_code or 'No existing code provided'}
```

Issues to address:
{chr(10).join(f'- {error}' for error in context.errors) if context.errors else 'General library quality improvement'}

Provide improvements for:
1. API design and usability
2. Performance and memory optimization
3. Error handling and validation
4. Type safety and documentation
5. Test coverage expansion
6. Code organization and modularity

Return improved code with detailed explanations."""

        return EnhancedPrompt(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.1
        )

    def generate_error_fixing_prompt(self, context: PromptContext) -> EnhancedPrompt:
        system_prompt = """You are an expert library developer debugging package issues.

Common library error patterns:
- API contract violations
- Type annotation issues
- Import and module organization
- Thread safety problems
- Memory leaks or inefficiencies
- Backwards compatibility breaks
- Testing and mocking issues"""

        user_prompt = f"""Fix these library errors:

Code with Issues:
```
{context.existing_code or 'No code provided'}
```

Errors to Fix:
{chr(10).join(f'- {error}' for error in context.errors)}

For each error:
1. Identify the library-specific issue
2. Provide the appropriate fix
3. Ensure API consistency
4. Maintain backwards compatibility where possible

Return corrected code with comprehensive explanations."""

        return EnhancedPrompt(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.1
        )

    def generate_requirements_analysis_prompt(self, context: PromptContext) -> EnhancedPrompt:
        system_prompt = """You are an expert library analyst and API designer.

Analyze requirements for library development considering:
- Target use cases and user personas
- API surface design
- Performance requirements
- Compatibility constraints
- Documentation needs
- Testing strategies"""

        user_prompt = f"""Analyze these library requirements:

Requirements:
{context.requirements.text if context.requirements else 'No requirements provided'}

Provide analysis including:
1. Core functionality and API design
2. Target audience and use cases
3. Performance and scalability requirements
4. Compatibility and dependency constraints
5. Documentation and example needs
6. Testing and quality assurance strategy
7. Distribution and versioning approach
8. Maintenance and support considerations

Format as structured JSON analysis."""

        return EnhancedPrompt(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=0.3,
            format_instruction="json"
        )


class PromptEngineer:
    """Main orchestrator for application-aware prompt generation."""

    def __init__(self) -> None:
        """Initialize prompt engineer with available strategies."""
        self._strategies: Dict[str, ApplicationPromptStrategy] = {}

        # Register default strategies
        self._register_default_strategies()

        logger.info(f"Initialized PromptEngineer with {len(self._strategies)} strategies")

    def _register_default_strategies(self) -> None:
        """Register the default application prompt strategies."""
        strategies = [
            WebApplicationPromptStrategy(),
            CLIApplicationPromptStrategy(),
            LibraryPromptStrategy(),
        ]

        for strategy in strategies:
            self._strategies[strategy.application_type] = strategy
            logger.debug(f"Registered strategy: {strategy.application_type}")

    def register_strategy(self, strategy: ApplicationPromptStrategy) -> None:
        """Register a custom application prompt strategy."""
        self._strategies[strategy.application_type] = strategy
        logger.info(f"Registered custom strategy: {strategy.application_type}")

    def get_available_applications(self) -> List[str]:
        """Get list of supported application types."""
        return list(self._strategies.keys())

    def generate_prompt(
        self,
        operation_type: OperationType,
        application_type: str,
        context: Optional[PromptContext] = None
    ) -> EnhancedPrompt:
        """
        Generate application-aware prompt for specified operation.

        Args:
            operation_type: Type of operation to generate prompt for
            application_type: Target application type
            context: Additional context for prompt generation

        Returns:
            Enhanced prompt with system and user components

        Raises:
            ValueError: If application type is not supported
        """
        if application_type not in self._strategies:
            available = ", ".join(self.get_available_applications())
            raise ValueError(
                f"Unsupported application type '{application_type}'. "
                f"Available types: {available}"
            )

        strategy = self._strategies[application_type]

        # Create default context if none provided
        if context is None:
            context = PromptContext(
                operation_type=operation_type,
                application_type=application_type
            )
        else:
            # Ensure context has correct operation and application type
            context.operation_type = operation_type
            context.application_type = application_type

        logger.debug(
            f"Generating {operation_type.value} prompt for {application_type}"
        )

        # Delegate to appropriate strategy method
        if operation_type == OperationType.SCAFFOLD_GENERATION:
            return strategy.generate_scaffold_prompt(context)
        elif operation_type == OperationType.CODE_REFINEMENT:
            return strategy.generate_refinement_prompt(context)
        elif operation_type == OperationType.ERROR_FIXING:
            return strategy.generate_error_fixing_prompt(context)
        elif operation_type == OperationType.REQUIREMENTS_ANALYSIS:
            return strategy.generate_requirements_analysis_prompt(context)
        elif operation_type == OperationType.ARCHITECTURE_DESIGN:
            return strategy.generate_architecture_prompt(context)
        else:
            raise ValueError(f"Unsupported operation type: {operation_type}")

    def create_context(
        self,
        operation_type: OperationType,
        application_type: str,
        requirements: Optional[Requirements] = None,
        existing_code: Optional[str] = None,
        errors: Optional[List[str]] = None,
        iteration_count: int = 0,
        custom_context: Optional[Dict[str, Any]] = None
    ) -> PromptContext:
        """Create a prompt context with the provided parameters."""
        return PromptContext(
            operation_type=operation_type,
            application_type=application_type,
            requirements=requirements,
            existing_code=existing_code,
            errors=errors or [],
            iteration_count=iteration_count,
            custom_context=custom_context or {}
        )

"""
Unit tests for the prompt engineering system.

Tests the application-aware prompt generation functionality including
different strategies, operation types, and context handling.
"""

from unittest.mock import Mock

import pytest

from repodiff.core import Requirements
from repodiff.llm.prompt_engineering import (
    ApplicationPromptStrategy,
    CLIApplicationPromptStrategy,
    EnhancedPrompt,
    LibraryPromptStrategy,
    OperationType,
    PromptContext,
    PromptEngineer,
    WebApplicationPromptStrategy,
)


class TestPromptContext:
    """Test cases for PromptContext data structure."""

    def test_prompt_context_initialization(self):
        """Test basic PromptContext initialization."""
        context = PromptContext(
            operation_type=OperationType.SCAFFOLD_GENERATION, application_type="webapp"
        )

        assert context.operation_type == OperationType.SCAFFOLD_GENERATION
        assert context.application_type == "webapp"
        assert context.requirements is None
        assert context.existing_code is None
        assert context.errors == []
        assert context.iteration_count == 0
        assert context.custom_context == {}

    def test_prompt_context_with_full_data(self):
        """Test PromptContext initialization with all parameters."""
        requirements = Requirements(
            text="Build a todo app",
            application_type="webapp",
            features=["user auth", "task management"],
            constraints=["mobile responsive"],
        )

        context = PromptContext(
            operation_type=OperationType.ERROR_FIXING,
            application_type="webapp",
            requirements=requirements,
            existing_code="def broken_function(): pass",
            errors=["TypeError: missing argument", "SyntaxError: invalid syntax"],
            iteration_count=3,
            custom_context={"complexity": "high"},
        )

        assert context.operation_type == OperationType.ERROR_FIXING
        assert context.application_type == "webapp"
        assert context.requirements == requirements
        assert context.existing_code == "def broken_function(): pass"
        assert len(context.errors) == 2
        assert context.iteration_count == 3
        assert context.custom_context["complexity"] == "high"


class TestEnhancedPrompt:
    """Test cases for EnhancedPrompt data structure."""

    def test_enhanced_prompt_basic(self):
        """Test basic EnhancedPrompt creation."""
        prompt = EnhancedPrompt(
            system_prompt="You are a developer", user_prompt="Write a function"
        )

        assert prompt.system_prompt == "You are a developer"
        assert prompt.user_prompt == "Write a function"
        assert prompt.temperature is None
        assert prompt.max_tokens is None
        assert prompt.format_instruction is None

    def test_enhanced_prompt_with_parameters(self):
        """Test EnhancedPrompt with all parameters."""
        prompt = EnhancedPrompt(
            system_prompt="You are a developer",
            user_prompt="Write a function",
            temperature=0.5,
            max_tokens=2000,
            format_instruction="json",
        )

        assert prompt.temperature == 0.5
        assert prompt.max_tokens == 2000
        assert prompt.format_instruction == "json"


class TestWebApplicationPromptStrategy:
    """Test cases for WebApplicationPromptStrategy."""

    def setUp(self):
        self.strategy = WebApplicationPromptStrategy()

    def test_application_type(self):
        """Test that strategy returns correct application type."""
        strategy = WebApplicationPromptStrategy()
        assert strategy.application_type == "webapp"

    def test_scaffold_generation_prompt(self):
        """Test scaffold generation prompt for web applications."""
        strategy = WebApplicationPromptStrategy()
        requirements = Requirements(
            text="Build a todo app with user authentication",
            features=["user registration", "task CRUD", "priority levels"],
        )

        context = PromptContext(
            operation_type=OperationType.SCAFFOLD_GENERATION,
            application_type="webapp",
            requirements=requirements,
        )

        prompt = strategy.generate_scaffold_prompt(context)

        assert isinstance(prompt, EnhancedPrompt)
        assert "React with TypeScript" in prompt.system_prompt
        assert "FastAPI with Python" in prompt.system_prompt
        assert "todo app with user authentication" in prompt.user_prompt
        assert "user registration" in prompt.user_prompt
        assert prompt.temperature == 0.2
        assert prompt.max_tokens == 4000

    def test_refinement_prompt(self):
        """Test refinement prompt for web applications."""
        strategy = WebApplicationPromptStrategy()
        context = PromptContext(
            operation_type=OperationType.CODE_REFINEMENT,
            application_type="webapp",
            existing_code="const App = () => { return <div>Hello</div>; };",
            errors=["Missing key prop", "Unused variable"],
            iteration_count=2,
        )

        prompt = strategy.generate_refinement_prompt(context)

        assert "React component optimization" in prompt.system_prompt
        assert "iteration #2" in prompt.user_prompt
        assert "Missing key prop" in prompt.user_prompt
        assert prompt.temperature == 0.1

    def test_error_fixing_prompt(self):
        """Test error fixing prompt for web applications."""
        strategy = WebApplicationPromptStrategy()
        context = PromptContext(
            operation_type=OperationType.ERROR_FIXING,
            application_type="webapp",
            existing_code="function broken() { return undefined.property; }",
            errors=["Cannot read property of undefined"],
        )

        prompt = strategy.generate_error_fixing_prompt(context)

        assert "debugging and fixing" in prompt.system_prompt
        assert "Cannot read property of undefined" in prompt.user_prompt
        assert "function broken()" in prompt.user_prompt
        assert prompt.temperature == 0.1

    def test_requirements_analysis_prompt(self):
        """Test requirements analysis prompt for web applications."""
        strategy = WebApplicationPromptStrategy()
        requirements = Requirements(text="Build an e-commerce platform")

        context = PromptContext(
            operation_type=OperationType.REQUIREMENTS_ANALYSIS,
            application_type="webapp",
            requirements=requirements,
        )

        prompt = strategy.generate_requirements_analysis_prompt(context)

        assert "web application analyst" in prompt.system_prompt
        assert "e-commerce platform" in prompt.user_prompt
        assert "Frontend requirements" in prompt.user_prompt
        assert prompt.format_instruction == "json"

    def test_architecture_prompt(self):
        """Test architecture design prompt (default implementation)."""
        strategy = WebApplicationPromptStrategy()
        requirements = Requirements(text="Build a social media platform")

        context = PromptContext(
            operation_type=OperationType.ARCHITECTURE_DESIGN,
            application_type="webapp",
            requirements=requirements,
        )

        prompt = strategy.generate_architecture_prompt(context)

        assert "software architect specializing in webapp" in prompt.system_prompt
        assert "social media platform" in prompt.user_prompt
        assert prompt.temperature == 0.3
        assert prompt.format_instruction == "json"


class TestCLIApplicationPromptStrategy:
    """Test cases for CLIApplicationPromptStrategy."""

    def test_application_type(self):
        """Test that strategy returns correct application type."""
        strategy = CLIApplicationPromptStrategy()
        assert strategy.application_type == "cli"

    def test_scaffold_generation_prompt(self):
        """Test scaffold generation for CLI applications."""
        strategy = CLIApplicationPromptStrategy()
        requirements = Requirements(text="Build a file management CLI tool")

        context = PromptContext(
            operation_type=OperationType.SCAFFOLD_GENERATION,
            application_type="cli",
            requirements=requirements,
        )

        prompt = strategy.generate_scaffold_prompt(context)

        assert "Click or Typer" in prompt.system_prompt
        assert "Rich for beautiful terminal output" in prompt.system_prompt
        assert "file management CLI tool" in prompt.user_prompt
        assert prompt.temperature == 0.2
        assert prompt.max_tokens == 3500

    def test_refinement_prompt(self):
        """Test refinement prompt for CLI applications."""
        strategy = CLIApplicationPromptStrategy()
        context = PromptContext(
            operation_type=OperationType.CODE_REFINEMENT,
            application_type="cli",
            existing_code="import click\n@click.command()\ndef main(): pass",
            errors=["Missing help text", "No input validation"],
        )

        prompt = strategy.generate_refinement_prompt(context)

        assert "CLI developer improving" in prompt.system_prompt
        assert "Command interface consistency" in prompt.system_prompt
        assert "Missing help text" in prompt.user_prompt


class TestLibraryPromptStrategy:
    """Test cases for LibraryPromptStrategy."""

    def test_application_type(self):
        """Test that strategy returns correct application type."""
        strategy = LibraryPromptStrategy()
        assert strategy.application_type == "library"

    def test_scaffold_generation_prompt(self):
        """Test scaffold generation for library applications."""
        strategy = LibraryPromptStrategy()
        requirements = Requirements(text="Build a data processing library")

        context = PromptContext(
            operation_type=OperationType.SCAFFOLD_GENERATION,
            application_type="library",
            requirements=requirements,
        )

        prompt = strategy.generate_scaffold_prompt(context)

        assert "library developer creating reusable packages" in prompt.system_prompt
        assert "Comprehensive type hints" in prompt.system_prompt
        assert "data processing library" in prompt.user_prompt
        assert prompt.temperature == 0.2
        assert prompt.max_tokens == 3500

    def test_requirements_analysis_prompt(self):
        """Test requirements analysis for library applications."""
        strategy = LibraryPromptStrategy()
        requirements = Requirements(text="Build a machine learning utilities library")

        context = PromptContext(
            operation_type=OperationType.REQUIREMENTS_ANALYSIS,
            application_type="library",
            requirements=requirements,
        )

        prompt = strategy.generate_requirements_analysis_prompt(context)

        assert "library analyst and API designer" in prompt.system_prompt
        assert "machine learning utilities library" in prompt.user_prompt
        assert "API surface design" in prompt.system_prompt


class TestPromptEngineer:
    """Test cases for PromptEngineer orchestrator."""

    def test_initialization(self):
        """Test PromptEngineer initialization."""
        engineer = PromptEngineer()

        available_apps = engineer.get_available_applications()
        assert "webapp" in available_apps
        assert "cli" in available_apps
        assert "library" in available_apps
        assert len(available_apps) == 3

    def test_register_custom_strategy(self):
        """Test registering a custom prompt strategy."""
        engineer = PromptEngineer()

        # Create a mock strategy
        custom_strategy = Mock(spec=ApplicationPromptStrategy)
        custom_strategy.application_type = "game"

        engineer.register_strategy(custom_strategy)

        available_apps = engineer.get_available_applications()
        assert "game" in available_apps
        assert len(available_apps) == 4

    def test_generate_prompt_webapp_scaffold(self):
        """Test generating scaffold prompt for webapp."""
        engineer = PromptEngineer()

        context = PromptContext(
            operation_type=OperationType.SCAFFOLD_GENERATION,
            application_type="webapp",
            requirements=Requirements(text="Build a blog platform"),
        )

        prompt = engineer.generate_prompt(
            operation_type=OperationType.SCAFFOLD_GENERATION,
            application_type="webapp",
            context=context,
        )

        assert isinstance(prompt, EnhancedPrompt)
        assert "React with TypeScript" in prompt.system_prompt
        assert "blog platform" in prompt.user_prompt

    def test_generate_prompt_cli_refinement(self):
        """Test generating refinement prompt for CLI app."""
        engineer = PromptEngineer()

        prompt = engineer.generate_prompt(
            operation_type=OperationType.CODE_REFINEMENT, application_type="cli"
        )

        assert isinstance(prompt, EnhancedPrompt)
        assert "CLI developer improving" in prompt.system_prompt

    def test_generate_prompt_library_error_fixing(self):
        """Test generating error fixing prompt for library."""
        engineer = PromptEngineer()

        context = PromptContext(
            operation_type=OperationType.ERROR_FIXING,
            application_type="library",
            errors=["Import error", "Type annotation missing"],
        )

        prompt = engineer.generate_prompt(
            operation_type=OperationType.ERROR_FIXING,
            application_type="library",
            context=context,
        )

        assert isinstance(prompt, EnhancedPrompt)
        assert "library developer debugging" in prompt.system_prompt
        assert "Import error" in prompt.user_prompt

    def test_unsupported_application_type(self):
        """Test error handling for unsupported application type."""
        engineer = PromptEngineer()

        with pytest.raises(ValueError, match="Unsupported application type 'mobile'"):
            engineer.generate_prompt(
                operation_type=OperationType.SCAFFOLD_GENERATION,
                application_type="mobile",
            )

    def test_unsupported_operation_type(self):
        """Test error handling for invalid operation type."""
        engineer = PromptEngineer()

        # Mock an invalid operation by creating a custom enum-like object
        class InvalidOperationType:
            def __init__(self, value):
                self.value = value

        invalid_operation = InvalidOperationType("invalid_operation")

        with pytest.raises(ValueError, match="Unsupported operation type"):
            engineer.generate_prompt(
                operation_type=invalid_operation,  # type: ignore[arg-type]
                application_type="webapp",
            )

    def test_create_context_helper(self):
        """Test the create_context helper method."""
        engineer = PromptEngineer()

        requirements = Requirements(text="Test app")

        context = engineer.create_context(
            operation_type=OperationType.SCAFFOLD_GENERATION,
            application_type="webapp",
            requirements=requirements,
            iteration_count=5,
            custom_context={"test": "data"},
        )

        assert context.operation_type == OperationType.SCAFFOLD_GENERATION
        assert context.application_type == "webapp"
        assert context.requirements == requirements
        assert context.iteration_count == 5
        assert context.custom_context["test"] == "data"

    def test_context_override_in_generate_prompt(self):
        """Test that generate_prompt properly overrides context parameters."""
        engineer = PromptEngineer()

        # Create context with different operation type
        context = PromptContext(
            operation_type=OperationType.ERROR_FIXING,  # Different from what we'll pass
            application_type="cli",  # Different from what we'll pass
        )

        prompt = engineer.generate_prompt(
            operation_type=OperationType.SCAFFOLD_GENERATION,
            application_type="webapp",
            context=context,
        )

        # Should use webapp scaffold prompt, not CLI error fixing
        assert "React with TypeScript" in prompt.system_prompt
        assert "FastAPI with Python" in prompt.system_prompt


class TestPromptEngineering:
    """Integration tests for the complete prompt engineering system."""

    def test_end_to_end_webapp_scaffold(self):
        """Test complete webapp scaffolding workflow."""
        engineer = PromptEngineer()

        # Create realistic requirements
        requirements = Requirements(
            text="Build a task management web application with user authentication, "
            "task creation, editing, and deletion. Users should be able to "
            "organize tasks by priority and due date.",
            application_type="webapp",
            features=[
                "User registration and login",
                "Task CRUD operations",
                "Priority levels (high, medium, low)",
                "Due date tracking",
                "Task filtering and search",
            ],
            constraints=[
                "Mobile responsive design",
                "Fast load times < 2 seconds",
                "Support modern browsers",
            ],
        )

        # Create context
        context = engineer.create_context(
            operation_type=OperationType.SCAFFOLD_GENERATION,
            application_type="webapp",
            requirements=requirements,
            custom_context={"complexity": "medium"},
        )

        # Generate prompt
        prompt = engineer.generate_prompt(
            operation_type=OperationType.SCAFFOLD_GENERATION,
            application_type="webapp",
            context=context,
        )

        # Validate prompt structure and content
        assert isinstance(prompt, EnhancedPrompt)
        assert len(prompt.system_prompt) > 100  # Substantial system prompt
        assert len(prompt.user_prompt) > 100  # Substantial user prompt

        # Check for key technologies mentioned
        assert "React with TypeScript" in prompt.system_prompt
        assert "FastAPI with Python" in prompt.system_prompt
        assert "SQLAlchemy" in prompt.system_prompt

        # Check for requirements integration
        assert "task management web application" in prompt.user_prompt
        assert "User registration and login" in prompt.user_prompt
        assert "Priority levels" in prompt.user_prompt

        # Check for appropriate parameters
        assert prompt.temperature == 0.2  # Lower temperature for scaffolding
        assert prompt.max_tokens == 4000  # Enough tokens for complete scaffold

    def test_end_to_end_cli_error_fixing(self):
        """Test complete CLI error fixing workflow."""
        engineer = PromptEngineer()

        # Simulate broken CLI code
        broken_code = """
import click

@click.command()
@click.option('--count', default=1, help='Number of greetings.')
@click.option('--name', prompt='Your name', help='The person to greet.')
def hello(count, name):
    for i in range(count):
        click.echo(f'Hello {name}!')  # This line has an issue in older Python

if __name__ == '__main__':
    hello()
"""

        errors = [
            "SyntaxError: invalid syntax (f-string not supported in Python < 3.6)",
            "Click option validation missing",
            "No proper error handling for invalid count values",
        ]

        context = engineer.create_context(
            operation_type=OperationType.ERROR_FIXING,
            application_type="cli",
            existing_code=broken_code,
            errors=errors,
            custom_context={"python_version": "3.5"},
        )

        prompt = engineer.generate_prompt(
            operation_type=OperationType.ERROR_FIXING,
            application_type="cli",
            context=context,
        )

        # Validate error fixing prompt
        assert "CLI developer debugging" in prompt.system_prompt
        assert "f-string not supported" in prompt.user_prompt
        assert "Click option validation" in prompt.user_prompt
        assert (
            broken_code.strip() in prompt.user_prompt
        )  # Code might have whitespace differences
        assert prompt.temperature == 0.1  # Very low temperature for precision


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

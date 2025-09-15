"""
Integration tests for prompt engineering system with other components.

Tests the integration between prompt engineering and plugin management
systems to ensure context-aware prompting works end-to-end.
"""

from unittest.mock import Mock

import pytest

from repodiff.core import Requirements
from repodiff.llm.models import LLMConfig
from repodiff.llm.prompt_engineering import (
    ApplicationPromptStrategy,
    EnhancedPrompt,
    OperationType,
    PromptEngineer,
)
from repodiff.llm.service import OllamaLLMService
from repodiff.plugins.manager import PluginManager


class TestPromptPluginIntegration:
    """Test integration between prompt engineering and plugin systems."""

    @pytest.fixture
    def mock_registry(self):
        """Create mock application type registry."""
        registry = Mock()
        registry.list_applications = Mock(return_value=["webapp", "cli", "library"])
        registry.get_application_info = Mock(
            return_value={
                "name": "webapp",
                "description": "Web application",
                "plugin_class": "WebApplicationPlugin",
                "default_framework": "react",
            }
        )
        return registry

    @pytest.fixture
    def plugin_manager(self, mock_registry):
        """Create plugin manager with mocked registry."""
        return PluginManager(
            registry=mock_registry,
            cache_size=10,
            auto_validate=False,  # Skip validation for testing
        )

    @pytest.fixture
    def prompt_engineer(self):
        """Create prompt engineer instance."""
        return PromptEngineer()

    @pytest.fixture
    def mock_llm_service(self):
        """Create mock LLM service."""
        config = LLMConfig(
            base_url="http://localhost:11434", default_model="codellama", timeout=30
        )
        service = Mock(spec=OllamaLLMService)
        service.config = config
        service.prompt_engineer = PromptEngineer()
        service.get_supported_application_types.return_value = [
            "webapp",
            "cli",
            "library",
        ]
        return service

    def test_prompt_engineer_application_type_compatibility(
        self, prompt_engineer, plugin_manager
    ):
        """Test that prompt engineer supports same application types as plugins."""
        # Get application types from prompt engineer
        prompt_app_types = set(prompt_engineer.get_available_applications())

        # Get application types from plugin registry
        plugin_app_types = set(plugin_manager.registry.list_applications())

        # They should have overlap (at minimum the core types)
        common_types = prompt_app_types.intersection(plugin_app_types)

        # Should support at least webapp, cli, library
        expected_types = {"webapp", "cli", "library"}
        assert expected_types.issubset(common_types)

    def test_context_aware_prompt_generation_webapp(self, prompt_engineer):
        """Test generating context-aware prompts for web applications."""
        # Create realistic requirements for a web app
        requirements = Requirements(
            text="Build a social media dashboard where users can view posts, "
            "create new posts, like and comment on posts, and manage their profile.",
            application_type="webapp",
            features=[
                "User authentication and profiles",
                "Post creation and editing",
                "Social interactions (likes, comments)",
                "Real-time notifications",
                "Responsive mobile design",
            ],
            constraints=[
                "Must support 1000+ concurrent users",
                "Load time under 2 seconds",
                "Mobile-first design approach",
            ],
        )

        # Create context for scaffolding
        context = prompt_engineer.create_context(
            operation_type=OperationType.SCAFFOLD_GENERATION,
            application_type="webapp",
            requirements=requirements,
            custom_context={
                "target_audience": "social media users",
                "complexity": "high",
            },
        )

        # Generate prompt
        prompt = prompt_engineer.generate_prompt(
            operation_type=OperationType.SCAFFOLD_GENERATION,
            application_type="webapp",
            context=context,
        )

        # Verify context is properly integrated
        assert "social media dashboard" in prompt.user_prompt
        assert "User authentication" in prompt.user_prompt
        assert "Real-time notifications" in prompt.user_prompt

        # Verify web-specific technologies mentioned
        assert "React" in prompt.system_prompt
        assert "FastAPI" in prompt.system_prompt
        assert "SQLAlchemy" in prompt.system_prompt

    def test_context_aware_prompt_generation_cli(self, prompt_engineer):
        """Test generating context-aware prompts for CLI applications."""
        requirements = Requirements(
            text="Build a file management CLI tool that can organize files by type, "
            "compress directories, and generate reports on disk usage.",
            application_type="cli",
            features=[
                "File organization by extension",
                "Directory compression/decompression",
                "Disk usage analysis and reporting",
                "Configurable file filters",
                "Batch operations support",
            ],
        )

        context = prompt_engineer.create_context(
            operation_type=OperationType.SCAFFOLD_GENERATION,
            application_type="cli",
            requirements=requirements,
            custom_context={
                "target_os": ["Windows", "Linux", "macOS"],
                "complexity": "medium",
            },
        )

        prompt = prompt_engineer.generate_prompt(
            operation_type=OperationType.SCAFFOLD_GENERATION,
            application_type="cli",
            context=context,
        )

        # Verify CLI-specific context integration
        assert "file management CLI tool" in prompt.user_prompt
        assert "organize files by type" in prompt.user_prompt

        # Verify CLI-specific technologies
        assert "Click or Typer" in prompt.system_prompt
        assert "Rich for beautiful terminal output" in prompt.system_prompt
        assert "Cross-platform compatibility" in prompt.system_prompt

    def test_iterative_refinement_context(self, prompt_engineer):
        """Test context handling during iterative refinement."""
        # Start with initial code
        initial_code = """
def calculate_total(items):
    total = 0
    for item in items:
        total += item.price
    return total
"""

        # First refinement iteration
        context_iteration_1 = prompt_engineer.create_context(
            operation_type=OperationType.CODE_REFINEMENT,
            application_type="library",
            existing_code=initial_code,
            errors=["Missing type hints", "No error handling for None values"],
            iteration_count=1,
            custom_context={"focus": "type_safety"},
        )

        prompt_1 = prompt_engineer.generate_prompt(
            operation_type=OperationType.CODE_REFINEMENT,
            application_type="library",
            context=context_iteration_1,
        )

        # Verify first iteration context
        assert (
            "iteration #1" in prompt_1.user_prompt
            or "Missing type hints" in prompt_1.user_prompt
        )
        assert initial_code.strip() in prompt_1.user_prompt

        # Second refinement iteration with improved code
        improved_code = """
from typing import List, Optional

def calculate_total(items: List[Item]) -> float:
    if not items:
        return 0.0

    total = 0.0
    for item in items:
        if item is not None and hasattr(item, 'price'):
            total += item.price
    return total
"""

        context_iteration_2 = prompt_engineer.create_context(
            operation_type=OperationType.CODE_REFINEMENT,
            application_type="library",
            existing_code=improved_code,
            errors=["Missing Item class definition", "Could optimize with sum()"],
            iteration_count=2,
            custom_context={"focus": "optimization"},
        )

        prompt_2 = prompt_engineer.generate_prompt(
            operation_type=OperationType.CODE_REFINEMENT,
            application_type="library",
            context=context_iteration_2,
        )

        # Verify iteration progression
        assert "library developer improving" in prompt_2.system_prompt
        assert improved_code.strip() in prompt_2.user_prompt
        assert "optimize with sum()" in prompt_2.user_prompt

    def test_error_fixing_with_application_context(self, prompt_engineer):
        """Test error fixing prompts with application-specific context."""
        # Web application error scenario
        broken_react_code = """
import React, { useState } from 'react';

function TodoList() {
    const [todos, setTodos] = useState([]);

    const addTodo = (text) => {
        const newTodo = { id: Date.now(), text: text, completed: false };
        setTodos([...todos, newTodo]);
    };

    const toggleTodo = (id) => {
        setTodos(todos.map(todo =>
            todo.id === id ? { ...todo, completed: !todo.completed } : todo
        ));
    };

    return (
        <div>
            <h1>My Todos</h1>
            {todos.map(todo =>
                <div key={todo.id} onClick={() => toggleTodo(todo.id)}>
                    {todo.text} - {todo.completed ? 'Done' : 'Pending'}
                </div>
            )}
            <button onClick={() => addTodo('New Task')}>Add Todo</button>
        </div>
    );
}

export default TodoList;
"""

        errors = [
            "React Hook useEffect missing dependency array",
            "Missing PropTypes validation",
            "Accessibility issues: missing ARIA labels",
            "No error boundary for failed todo operations",
        ]

        context = prompt_engineer.create_context(
            operation_type=OperationType.ERROR_FIXING,
            application_type="webapp",
            existing_code=broken_react_code,
            errors=errors,
            custom_context={
                "framework": "react",
                "accessibility_required": True,
                "error_handling_level": "comprehensive",
            },
        )

        prompt = prompt_engineer.generate_prompt(
            operation_type=OperationType.ERROR_FIXING,
            application_type="webapp",
            context=context,
        )

        # Verify web-specific error fixing approach
        assert "web developer debugging" in prompt.system_prompt
        assert (
            "React component" in prompt.system_prompt
            or "Frontend:" in prompt.system_prompt
        )
        assert "useEffect missing" in prompt.user_prompt
        assert "ARIA labels" in prompt.user_prompt
        assert broken_react_code.strip() in prompt.user_prompt

    def test_requirements_analysis_integration(self, prompt_engineer):
        """Test requirements analysis with different application contexts."""
        # Test same requirements analyzed for different application types
        base_requirements = Requirements(
            text="Create a system to track and manage inventory for a small retail "
            "business. "
            "Need to handle products, suppliers, stock levels, and sales tracking."
        )

        # Analyze as web application
        webapp_context = prompt_engineer.create_context(
            operation_type=OperationType.REQUIREMENTS_ANALYSIS,
            application_type="webapp",
            requirements=base_requirements,
        )

        webapp_prompt = prompt_engineer.generate_prompt(
            operation_type=OperationType.REQUIREMENTS_ANALYSIS,
            application_type="webapp",
            context=webapp_context,
        )

        # Analyze as CLI application
        cli_context = prompt_engineer.create_context(
            operation_type=OperationType.REQUIREMENTS_ANALYSIS,
            application_type="cli",
            requirements=base_requirements,
        )

        cli_prompt = prompt_engineer.generate_prompt(
            operation_type=OperationType.REQUIREMENTS_ANALYSIS,
            application_type="cli",
            context=cli_context,
        )

        # Both should contain the core requirements
        assert "inventory" in webapp_prompt.user_prompt
        assert "inventory" in cli_prompt.user_prompt
        assert "stock levels" in webapp_prompt.user_prompt
        assert "stock levels" in cli_prompt.user_prompt

        # But should have different analytical focus
        assert "web application analyst" in webapp_prompt.system_prompt
        assert "CLI application analyst" in cli_prompt.system_prompt

        # Web version should mention UI concerns
        assert "Frontend requirements" in webapp_prompt.user_prompt
        assert "Backend requirements" in webapp_prompt.user_prompt

        # CLI version should mention command workflow
        assert "Command structure" in cli_prompt.user_prompt
        assert "user workflows" in cli_prompt.user_prompt

    def test_prompt_strategy_extensibility(self, prompt_engineer):
        """Test that new application types can be added to prompt engineer."""
        # Initially should have core types
        initial_types = prompt_engineer.get_available_applications()
        assert "webapp" in initial_types
        assert "cli" in initial_types
        assert "library" in initial_types

        # Create a custom strategy for mobile apps
        class MobileAppPromptStrategy(ApplicationPromptStrategy):
            @property
            def application_type(self) -> str:
                return "mobile"

            def generate_scaffold_prompt(self, context) -> EnhancedPrompt:
                return EnhancedPrompt(
                    system_prompt="You are a mobile app developer.",
                    user_prompt="Create a mobile application scaffold.",
                    temperature=0.2,
                )

            def generate_refinement_prompt(self, context) -> EnhancedPrompt:
                return EnhancedPrompt(
                    system_prompt="You are improving a mobile app.",
                    user_prompt="Refine this mobile application code.",
                    temperature=0.1,
                )

            def generate_error_fixing_prompt(self, context) -> EnhancedPrompt:
                return EnhancedPrompt(
                    system_prompt="You are debugging a mobile app.",
                    user_prompt="Fix these mobile application errors.",
                    temperature=0.1,
                )

            def generate_requirements_analysis_prompt(self, context) -> EnhancedPrompt:
                return EnhancedPrompt(
                    system_prompt="You are a mobile app analyst.",
                    user_prompt="Analyze these mobile app requirements.",
                    temperature=0.3,
                    format_instruction="json",
                )

        # Register the new strategy
        mobile_strategy = MobileAppPromptStrategy()
        prompt_engineer.register_strategy(mobile_strategy)

        # Verify it's now available
        updated_types = prompt_engineer.get_available_applications()
        assert "mobile" in updated_types
        assert len(updated_types) == len(initial_types) + 1

        # Test using the new strategy
        mobile_prompt = prompt_engineer.generate_prompt(
            operation_type=OperationType.SCAFFOLD_GENERATION, application_type="mobile"
        )

        assert "mobile app developer" in mobile_prompt.system_prompt
        assert "mobile application scaffold" in mobile_prompt.user_prompt


class TestEndToEndPromptWorkflow:
    """Test complete end-to-end prompt engineering workflows."""

    def test_webapp_development_workflow(self):
        """Test complete workflow from requirements to error fixing for webapp."""
        engineer = PromptEngineer()

        # Step 1: Requirements Analysis
        requirements = Requirements(
            text="Build an e-commerce platform with product catalog, shopping cart, "
            "user accounts, payment processing, and order management.",
            features=[
                "Product browsing",
                "Shopping cart",
                "User authentication",
                "Payment integration",
                "Order tracking",
            ],
            constraints=["PCI compliance", "Mobile responsive", "High availability"],
        )

        # Analyze requirements
        analysis_context = engineer.create_context(
            operation_type=OperationType.REQUIREMENTS_ANALYSIS,
            application_type="webapp",
            requirements=requirements,
        )

        analysis_prompt = engineer.generate_prompt(
            operation_type=OperationType.REQUIREMENTS_ANALYSIS,
            application_type="webapp",
            context=analysis_context,
        )

        # Step 2: Architecture Design
        architecture_prompt = engineer.generate_prompt(
            operation_type=OperationType.ARCHITECTURE_DESIGN,
            application_type="webapp",
            context=analysis_context,
        )

        # Step 3: Initial Scaffolding
        scaffold_context = engineer.create_context(
            operation_type=OperationType.SCAFFOLD_GENERATION,
            application_type="webapp",
            requirements=requirements,
            custom_context={"complexity": "high", "security_level": "high"},
        )

        scaffold_prompt = engineer.generate_prompt(
            operation_type=OperationType.SCAFFOLD_GENERATION,
            application_type="webapp",
            context=scaffold_context,
        )

        # Step 4: Refinement Iteration
        initial_code = "// Generated webapp scaffold code here"
        refinement_context = engineer.create_context(
            operation_type=OperationType.CODE_REFINEMENT,
            application_type="webapp",
            requirements=requirements,
            existing_code=initial_code,
            iteration_count=1,
            custom_context={"focus": "security_improvements"},
        )

        refinement_prompt = engineer.generate_prompt(
            operation_type=OperationType.CODE_REFINEMENT,
            application_type="webapp",
            context=refinement_context,
        )

        # Step 5: Error Fixing
        error_fixing_context = engineer.create_context(
            operation_type=OperationType.ERROR_FIXING,
            application_type="webapp",
            existing_code=initial_code,
            errors=[
                "SQL injection vulnerability",
                "Missing CSRF protection",
                "Insecure password storage",
            ],
            custom_context={"security_focus": True},
        )

        error_fixing_prompt = engineer.generate_prompt(
            operation_type=OperationType.ERROR_FIXING,
            application_type="webapp",
            context=error_fixing_context,
        )

        # Verify workflow progression
        # Analysis should be thorough
        assert "e-commerce platform" in analysis_prompt.user_prompt
        assert (
            "payment processing" in analysis_prompt.user_prompt
        )  # This is in the requirements text
        assert analysis_prompt.format_instruction == "json"

        # Architecture should be structured
        assert "software architect" in architecture_prompt.system_prompt
        assert architecture_prompt.format_instruction == "json"

        # Scaffolding should be comprehensive
        assert "React with TypeScript" in scaffold_prompt.system_prompt
        assert "FastAPI" in scaffold_prompt.system_prompt
        assert "e-commerce platform" in scaffold_prompt.user_prompt

        # Refinement should build on previous work
        assert (
            "improving" in refinement_prompt.system_prompt
            or "web developer" in refinement_prompt.system_prompt
        )
        assert refinement_context.iteration_count == 1  # Verify iteration tracking

        # Error fixing should be targeted
        assert "debugging" in error_fixing_prompt.system_prompt
        assert "SQL injection" in error_fixing_prompt.user_prompt
        assert "CSRF protection" in error_fixing_prompt.user_prompt

        # All prompts should maintain webapp context
        for prompt in [
            analysis_prompt,
            architecture_prompt,
            scaffold_prompt,
            refinement_prompt,
            error_fixing_prompt,
        ]:
            # Each prompt should be substantial
            assert len(prompt.system_prompt) > 50
            assert len(prompt.user_prompt) > 50
            # Should have appropriate temperature settings
            assert prompt.temperature is not None
            assert 0.0 <= prompt.temperature <= 1.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

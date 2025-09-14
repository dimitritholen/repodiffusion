"""
Unit tests for core data structures and interfaces.
"""

from datetime import datetime
from pathlib import Path

import pytest

from repodiff.core import (
    Requirements,
    ProjectStructure,
    ValidationResult,
    QualityGate,
    OperationStatus,
    OperationResult,
    GenerationProgress,
    TemplateMetadata,
    ScaffoldConfig,
    ImprovementSuggestion,
    RefinementState,
)


class TestRequirements:
    """Test cases for Requirements dataclass."""

    def test_init_basic(self) -> None:
        """Test basic initialization."""
        req = Requirements(text="Build a web application")
        assert req.text == "Build a web application"
        assert req.application_type is None
        assert req.features == []
        assert req.constraints == []

    def test_init_with_values(self) -> None:
        """Test initialization with all fields."""
        req = Requirements(
            text="Build a web application",
            application_type="webapp",
            features=["authentication", "database"],
            constraints=["no external dependencies"],
        )
        assert req.text == "Build a web application"
        assert req.application_type == "webapp"
        assert req.features == ["authentication", "database"]
        assert req.constraints == ["no external dependencies"]


class TestProjectStructure:
    """Test cases for ProjectStructure dataclass."""

    def test_init_with_path_object(self) -> None:
        """Test initialization with Path object."""
        project_path = Path("/tmp/project")
        project = ProjectStructure(
            root_path=project_path,
            files={"main.py": "print('hello')"},
            directories=["src", "tests"],
            dependencies=["click"],
        )
        assert project.root_path == project_path
        assert isinstance(project.root_path, Path)
        assert project.files == {"main.py": "print('hello')"}

    def test_init_with_string_path(self) -> None:
        """Test initialization with string path (converted to Path)."""
        project = ProjectStructure(
            root_path="/tmp/project",
            files={},
            directories=[],
            dependencies=[],
        )
        assert project.root_path == Path("/tmp/project")
        assert isinstance(project.root_path, Path)


class TestValidationResult:
    """Test cases for ValidationResult dataclass."""

    def test_init_minimal(self) -> None:
        """Test minimal initialization."""
        result = ValidationResult(
            oracle_name="test_oracle",
            passed=True,
        )
        assert result.oracle_name == "test_oracle"
        assert result.passed is True
        assert result.errors == []
        assert result.warnings == []
        assert result.execution_time == 0.0
        assert result.details == {}

    def test_init_with_errors(self) -> None:
        """Test initialization with errors and warnings."""
        result = ValidationResult(
            oracle_name="test_oracle",
            passed=False,
            errors=["Error 1", "Error 2"],
            warnings=["Warning 1"],
            execution_time=1.5,
            details={"test": "value"},
        )
        assert result.oracle_name == "test_oracle"
        assert result.passed is False
        assert result.errors == ["Error 1", "Error 2"]
        assert result.warnings == ["Warning 1"]
        assert result.execution_time == 1.5
        assert result.details == {"test": "value"}


class TestQualityGate:
    """Test cases for QualityGate dataclass."""

    def test_init_basic(self) -> None:
        """Test basic initialization."""
        gate = QualityGate(
            name="coverage",
            description="Test coverage must be > 90%",
            threshold=0.9,
            metric_type="coverage",
        )
        assert gate.name == "coverage"
        assert gate.description == "Test coverage must be > 90%"
        assert gate.threshold == 0.9
        assert gate.metric_type == "coverage"
        assert gate.required is True

    def test_init_optional(self) -> None:
        """Test initialization with optional gate."""
        gate = QualityGate(
            name="performance",
            description="Response time should be < 100ms",
            threshold=100.0,
            metric_type="time",
            required=False,
        )
        assert gate.required is False


class TestOperationResult:
    """Test cases for OperationResult dataclass."""

    def test_init_basic(self) -> None:
        """Test basic initialization."""
        result = OperationResult(status=OperationStatus.SUCCESS)
        assert result.status == OperationStatus.SUCCESS
        assert result.message == ""
        assert result.data == {}
        assert result.errors == []
        assert result.warnings == []
        assert result.execution_time == 0.0
        assert isinstance(result.timestamp, datetime)

    def test_init_with_data(self) -> None:
        """Test initialization with full data."""
        result = OperationResult(
            status=OperationStatus.FAILURE,
            message="Operation failed",
            data={"result": "partial"},
            errors=["Error 1", "Error 2"],
            warnings=["Warning 1"],
            execution_time=2.5,
        )
        assert result.status == OperationStatus.FAILURE
        assert result.message == "Operation failed"
        assert result.data == {"result": "partial"}
        assert result.errors == ["Error 1", "Error 2"]
        assert result.warnings == ["Warning 1"]
        assert result.execution_time == 2.5


class TestGenerationProgress:
    """Test cases for GenerationProgress dataclass."""

    def test_init_minimal(self) -> None:
        """Test minimal initialization."""
        progress = GenerationProgress(
            current_iteration=1,
            max_iterations=10,
            phase="scaffolding",
        )
        assert progress.current_iteration == 1
        assert progress.max_iterations == 10
        assert progress.phase == "scaffolding"
        assert progress.completed_tasks == []
        assert progress.pending_tasks == []
        assert progress.current_task is None
        assert isinstance(progress.start_time, datetime)


class TestTemplateMetadata:
    """Test cases for TemplateMetadata dataclass."""

    def test_init_basic(self) -> None:
        """Test basic initialization."""
        metadata = TemplateMetadata(
            name="webapp-basic",
            description="Basic web application template",
            application_type="webapp",
            version="1.0.0",
            author="test-author",
        )
        assert metadata.name == "webapp-basic"
        assert metadata.description == "Basic web application template"
        assert metadata.application_type == "webapp"
        assert metadata.version == "1.0.0"
        assert metadata.author == "test-author"
        assert metadata.tags == []
        assert metadata.requirements == []
        assert metadata.parameters == {}


class TestScaffoldConfig:
    """Test cases for ScaffoldConfig dataclass."""

    def test_init_with_path_object(self) -> None:
        """Test initialization with Path object."""
        config = ScaffoldConfig(
            template_name="webapp-basic",
            output_path=Path("/tmp/project"),
        )
        assert config.template_name == "webapp-basic"
        assert config.output_path == Path("/tmp/project")
        assert isinstance(config.output_path, Path)
        assert config.overwrite_existing is False
        assert config.include_tests is True

    def test_init_with_string_path(self) -> None:
        """Test initialization with string path (converted to Path)."""
        config = ScaffoldConfig(
            template_name="cli-basic",
            output_path="/tmp/cli-project",
        )
        assert config.template_name == "cli-basic"
        assert config.output_path == Path("/tmp/cli-project")
        assert isinstance(config.output_path, Path)


class TestImprovementSuggestion:
    """Test cases for ImprovementSuggestion dataclass."""

    def test_init_minimal(self) -> None:
        """Test minimal initialization."""
        suggestion = ImprovementSuggestion(
            id="test-001",
            category="test",
            description="Add missing unit test",
            file_path="src/main.py",
        )
        assert suggestion.id == "test-001"
        assert suggestion.category == "test"
        assert suggestion.description == "Add missing unit test"
        assert suggestion.file_path == "src/main.py"
        assert suggestion.line_number is None
        assert suggestion.severity == "medium"
        assert suggestion.confidence_score == 0.5
        assert suggestion.oracle_source == ""

    def test_init_with_full_data(self) -> None:
        """Test initialization with complete data."""
        suggestion = ImprovementSuggestion(
            id="security-042",
            category="security",
            description="SQL injection vulnerability",
            file_path="src/database.py",
            line_number=156,
            severity="high",
            suggested_fix="Use parameterized queries",
            confidence_score=0.9,
            oracle_source="bandit",
            context={"rule": "B608", "details": "hardcoded_sql_expressions"},
        )
        assert suggestion.severity == "high"
        assert suggestion.line_number == 156
        assert suggestion.confidence_score == 0.9
        assert suggestion.oracle_source == "bandit"
        assert suggestion.context["rule"] == "B608"


class TestRefinementState:
    """Test cases for RefinementState dataclass."""

    def test_init_basic(self) -> None:
        """Test basic initialization."""
        state = RefinementState(
            iteration=5,
            edit_radius="medium",
        )
        assert state.iteration == 5
        assert state.edit_radius == "medium"
        assert state.focus_areas == []
        assert state.applied_improvements == []
        assert state.pending_improvements == []
        assert state.rejected_improvements == []
        assert state.quality_metrics == {}
        assert state.convergence_score == 0.0
        assert state.should_continue is True
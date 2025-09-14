"""
Unit tests for core data structures and interfaces.
"""

from pathlib import Path

import pytest

from repodiff.core import Requirements, ProjectStructure, ValidationResult, QualityGate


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
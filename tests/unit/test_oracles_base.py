"""
Tests for the base oracle implementation.
"""

import time
from unittest.mock import Mock

import pytest

from repodiff.core import ProjectStructure, ValidationResult
from repodiff.oracles.base import BaseOracle


class TestOracle(BaseOracle):
    """Test oracle implementation for testing purposes."""

    def __init__(self, name: str, validation_result=None, raise_exception=False):
        super().__init__(name)
        self.validation_result = validation_result or (True, [], [], {})
        self.raise_exception = raise_exception

    def _execute_validation(self, project: ProjectStructure):
        """Execute validation with configurable results."""
        if self.raise_exception:
            raise ValueError("")
        return self.validation_result


@pytest.fixture
def sample_project():
    """Create a sample project structure for testing."""
    project = Mock(spec=ProjectStructure)
    project.name = "test-project"
    project.files = ["main.py", "requirements.txt"]
    return project


class TestBaseOracle:
    """Test cases for BaseOracle."""

    def test_init(self):
        """Test oracle initialization."""
        oracle = TestOracle("test_oracle")
        assert oracle.name == "test_oracle"

    def test_name_property(self):
        """Test name property access."""
        oracle = TestOracle("my_oracle")
        assert oracle.name == "my_oracle"

    def test_validate_success(self, sample_project):
        """Test successful validation."""
        oracle = TestOracle(
            "test_oracle", validation_result=(True, [], [], {"success": True})
        )

        result = oracle.validate(sample_project)

        assert isinstance(result, ValidationResult)
        assert result.oracle_name == "test_oracle"
        assert result.passed is True
        assert result.errors == []
        assert result.warnings == []
        assert result.execution_time > 0
        assert result.details == {"success": True}

    def test_validate_failure_with_errors(self, sample_project):
        """Test validation failure with errors."""
        oracle = TestOracle(
            "test_oracle",
            validation_result=(
                False,
                ["Error 1", "Error 2"],
                ["Warning 1"],
                {"failed": True},
            ),
        )

        result = oracle.validate(sample_project)

        assert isinstance(result, ValidationResult)
        assert result.oracle_name == "test_oracle"
        assert result.passed is False
        assert result.errors == ["Error 1", "Error 2"]
        assert result.warnings == ["Warning 1"]
        assert result.execution_time > 0
        assert result.details == {"failed": True}

    def test_validate_with_warnings_only(self, sample_project):
        """Test validation success with warnings."""
        oracle = TestOracle(
            "test_oracle",
            validation_result=(
                True,
                [],
                ["Warning 1", "Warning 2"],
                {"warnings_only": True},
            ),
        )

        result = oracle.validate(sample_project)

        assert result.passed is True
        assert result.errors == []
        assert result.warnings == ["Warning 1", "Warning 2"]
        assert result.details == {"warnings_only": True}

    def test_validate_exception_handling(self, sample_project):
        """Test validation exception handling."""
        oracle = TestOracle("test_oracle", raise_exception=True)

        result = oracle.validate(sample_project)

        assert isinstance(result, ValidationResult)
        assert result.oracle_name == "test_oracle"
        assert result.passed is False
        assert len(result.errors) == 1
        assert "Oracle execution failed: Test validation error" in result.errors[0]
        assert result.warnings == []
        assert result.execution_time > 0
        assert result.details == {"exception": "Test validation error"}

    def test_validate_execution_time_measurement(self, sample_project):
        """Test that execution time is properly measured."""
        oracle = TestOracle("test_oracle")

        # Mock time to ensure execution time is measured

        start_time = time.time()
        result = oracle.validate(sample_project)
        end_time = time.time()

        # Execution time should be reasonable (less than total elapsed time)
        assert 0 < result.execution_time <= (end_time - start_time)

    def test_validate_multiple_calls(self, sample_project):
        """Test multiple validation calls return consistent results."""
        oracle = TestOracle(
            "test_oracle",
            validation_result=(True, [], ["Consistent warning"], {"test": "data"}),
        )

        result1 = oracle.validate(sample_project)
        result2 = oracle.validate(sample_project)

        # Results should be consistent (except execution time)
        assert result1.oracle_name == result2.oracle_name
        assert result1.passed == result2.passed
        assert result1.errors == result2.errors
        assert result1.warnings == result2.warnings
        assert result1.details == result2.details

    def test_abstract_method_enforcement(self):
        """Test that BaseOracle cannot be instantiated directly."""
        with pytest.raises(TypeError):
            BaseOracle("test")  # Should fail due to abstract method

    def test_validate_with_empty_lists(self, sample_project):
        """Test validation with empty errors and warnings."""
        oracle = TestOracle("test_oracle", validation_result=(True, [], [], {}))

        result = oracle.validate(sample_project)

        assert result.passed is True
        assert result.errors == []
        assert result.warnings == []
        assert result.details == {}

    def test_validate_with_complex_details(self, sample_project):
        """Test validation with complex details object."""
        complex_details = {
            "metrics": {"lines": 100, "functions": 10},
            "files_checked": ["main.py", "utils.py"],
            "nested": {"level1": {"level2": "value"}},
        }

        oracle = TestOracle(
            "test_oracle", validation_result=(True, [], [], complex_details)
        )

        result = oracle.validate(sample_project)

        assert result.details == complex_details
        assert result.details["metrics"]["lines"] == 100
        assert result.details["nested"]["level1"]["level2"] == "value"

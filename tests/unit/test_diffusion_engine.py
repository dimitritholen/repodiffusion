"""
Tests for the diffusion engine.
"""
import pytest
from unittest.mock import Mock, MagicMock

from repodiff.core import (
    ApplicationPlugin,
    Oracle,
    ProjectStructure,
    QualityGate,
    Requirements,
    ValidationResult,
)
from repodiff.diffusion.engine import DiffusionEngine


@pytest.fixture
def sample_requirements():
    """Create sample requirements for testing."""
    return Requirements(
        text="Create a web application with user authentication",
        features=["web interface", "user authentication"],
        constraints=["must use Python"]
    )


@pytest.fixture
def mock_plugin():
    """Create a mock application plugin."""
    plugin = Mock(spec=ApplicationPlugin)

    # Mock project structure
    project = Mock(spec=ProjectStructure)
    project.files = ["main.py", "requirements.txt"]
    plugin.generate_scaffold.return_value = project

    # Mock oracles
    oracle1 = Mock(spec=Oracle)
    oracle1.name = "test_oracle"
    oracle2 = Mock(spec=Oracle)
    oracle2.name = "type_oracle"
    plugin.define_oracles.return_value = [oracle1, oracle2]

    # Mock quality gates
    gate = Mock(spec=QualityGate)
    gate.name = "test_gate"
    plugin.get_quality_gates.return_value = [gate]

    return plugin


@pytest.fixture
def diffusion_engine():
    """Create a diffusion engine instance."""
    return DiffusionEngine(max_iterations=5)


class TestDiffusionEngine:
    """Test cases for DiffusionEngine."""

    def test_init_default_iterations(self):
        """Test engine initialization with default max iterations."""
        engine = DiffusionEngine()
        assert engine.max_iterations == 10

    def test_init_custom_iterations(self):
        """Test engine initialization with custom max iterations."""
        engine = DiffusionEngine(max_iterations=5)
        assert engine.max_iterations == 5

    def test_generate_application_success_first_iteration(
        self, diffusion_engine, sample_requirements, mock_plugin
    ):
        """Test successful application generation on first iteration."""
        # Mock all oracles passing
        oracle1_result = ValidationResult(
            oracle_name="test_oracle",
            passed=True,
            errors=[],
            warnings=[],
            details={}
        )
        oracle2_result = ValidationResult(
            oracle_name="type_oracle",
            passed=True,
            errors=[],
            warnings=[],
            details={}
        )

        mock_plugin.define_oracles.return_value[0].validate.return_value = oracle1_result
        mock_plugin.define_oracles.return_value[1].validate.return_value = oracle2_result

        success, project = diffusion_engine.generate_application(
            sample_requirements, mock_plugin
        )

        assert success is True
        assert project is not None
        mock_plugin.generate_scaffold.assert_called_once_with(sample_requirements)

    def test_generate_application_success_after_iterations(
        self, diffusion_engine, sample_requirements, mock_plugin
    ):
        """Test successful application generation after multiple iterations."""
        # Mock oracles failing first, then passing
        failing_result = ValidationResult(
            oracle_name="test_oracle",
            passed=False,
            errors=["Test error"],
            warnings=[],
            details={}
        )
        passing_result = ValidationResult(
            oracle_name="test_oracle",
            passed=True,
            errors=[],
            warnings=[],
            details={}
        )

        oracle = mock_plugin.define_oracles.return_value[0]
        oracle.validate.side_effect = [failing_result, passing_result]

        # Second oracle always passes
        mock_plugin.define_oracles.return_value[1].validate.return_value = ValidationResult(
            oracle_name="type_oracle",
            passed=True,
            errors=[],
            warnings=[],
            details={}
        )

        success, project = diffusion_engine.generate_application(
            sample_requirements, mock_plugin
        )

        assert success is True
        assert project is not None

    def test_generate_application_failure_max_iterations(
        self, diffusion_engine, sample_requirements, mock_plugin
    ):
        """Test application generation failure after max iterations."""
        # Mock oracle always failing
        failing_result = ValidationResult(
            oracle_name="test_oracle",
            passed=False,
            errors=["Persistent error"],
            warnings=[],
            details={}
        )

        for oracle in mock_plugin.define_oracles.return_value:
            oracle.validate.return_value = failing_result

        success, project = diffusion_engine.generate_application(
            sample_requirements, mock_plugin
        )

        assert success is False
        assert project is not None  # Should still return the project

    def test_run_oracles(self, diffusion_engine):
        """Test running oracles against a project."""
        project = Mock(spec=ProjectStructure)

        # Create mock oracles
        oracle1 = Mock(spec=Oracle)
        result1 = ValidationResult("oracle1", True, [], [], {})
        oracle1.validate.return_value = result1

        oracle2 = Mock(spec=Oracle)
        result2 = ValidationResult("oracle2", False, ["error"], [], {})
        oracle2.validate.return_value = result2

        oracles = [oracle1, oracle2]

        results = diffusion_engine._run_oracles(project, oracles)

        assert len(results) == 2
        assert results[0] == result1
        assert results[1] == result2
        oracle1.validate.assert_called_once_with(project)
        oracle2.validate.assert_called_once_with(project)

    def test_all_gates_pass_success(self, diffusion_engine):
        """Test quality gate checking when all pass."""
        passing_results = [
            ValidationResult("oracle1", True, [], [], {}),
            ValidationResult("oracle2", True, [], [], {}),
        ]
        quality_gates = [Mock(spec=QualityGate)]

        result = diffusion_engine._all_gates_pass(passing_results, quality_gates)

        assert result is True

    def test_all_gates_pass_failure(self, diffusion_engine):
        """Test quality gate checking when some fail."""
        mixed_results = [
            ValidationResult("oracle1", True, [], [], {}),
            ValidationResult("oracle2", False, ["error"], [], {}),
        ]
        quality_gates = [Mock(spec=QualityGate)]

        result = diffusion_engine._all_gates_pass(mixed_results, quality_gates)

        assert result is False

    def test_generate_improvements(self, diffusion_engine):
        """Test improvement generation from oracle results."""
        results = [
            ValidationResult("oracle1", True, [], [], {}),  # No improvements needed
            ValidationResult("oracle2", False, ["error1", "error2"], [], {}),
            ValidationResult("oracle3", False, ["error3"], [], {}),
        ]

        improvements = diffusion_engine._generate_improvements(results, 1)

        expected = [
            "Fix oracle2 error: error1",
            "Fix oracle2 error: error2",
            "Fix oracle3 error: error3"
        ]
        assert improvements == expected

    def test_generate_improvements_all_passing(self, diffusion_engine):
        """Test improvement generation when all oracles pass."""
        results = [
            ValidationResult("oracle1", True, [], [], {}),
            ValidationResult("oracle2", True, [], [], {}),
        ]

        improvements = diffusion_engine._generate_improvements(results, 1)

        assert improvements == []

    def test_apply_improvements(self, diffusion_engine):
        """Test improvement application (currently returns unchanged)."""
        project = Mock(spec=ProjectStructure)
        improvements = ["Fix error 1", "Fix error 2"]

        result = diffusion_engine._apply_improvements(project, improvements)

        # Currently just returns the same project
        assert result == project

    def test_log_iteration(self, diffusion_engine, capsys):
        """Test iteration logging."""
        results = [Mock(spec=ValidationResult)]
        improvements = ["improvement1", "improvement2"]

        diffusion_engine._log_iteration(3, results, improvements)

        captured = capsys.readouterr()
        assert "Iteration 3: 2 improvements generated" in captured.out

    def test_generate_application_with_target_directory(
        self, diffusion_engine, sample_requirements, mock_plugin
    ):
        """Test generate_application with target directory parameter."""
        # Mock successful generation
        oracle_result = ValidationResult("oracle", True, [], [], {})
        for oracle in mock_plugin.define_oracles.return_value:
            oracle.validate.return_value = oracle_result

        success, project = diffusion_engine.generate_application(
            sample_requirements, mock_plugin, "/target/dir"
        )

        assert success is True
        assert project is not None
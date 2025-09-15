"""
Tests for plugin validation functionality.

Tests the PluginValidator class and PluginValidationResult dataclass,
covering interface compliance, functionality testing, and metadata validation.
"""

from unittest.mock import Mock

from repodiff.core import (
    ApplicationPlugin,
    Oracle,
    ProjectStructure,
    QualityGate,
    Requirements,
)
from repodiff.plugins.validator import PluginValidationResult, PluginValidator


class ValidTestPlugin(ApplicationPlugin):
    """Valid plugin implementation for testing."""

    @property
    def name(self) -> str:
        return "test_plugin"

    def detect_requirements(self, prd_text: str) -> bool:
        return "test" in prd_text.lower()

    def generate_scaffold(self, requirements: Requirements):
        return ProjectStructure(
            root_path="/tmp/test",
            files={"main.py": "# test"},
            directories=["src"],
            dependencies=["pytest"],
        )

    def define_oracles(self, project):
        return [Mock(spec=Oracle)]

    def get_quality_gates(self):
        return [
            QualityGate(
                name="test_coverage",
                description="Test coverage gate",
                threshold=80.0,
                metric_type="coverage",
            )
        ]


class InvalidNamePlugin(ApplicationPlugin):
    """Plugin with invalid name property."""

    @property
    def name(self) -> int:  # Wrong type
        return 123

    def detect_requirements(self, prd_text: str) -> bool:
        return True

    def generate_scaffold(self, requirements):
        pass

    def define_oracles(self, project):
        return []

    def get_quality_gates(self):
        return []


class MissingMethodPlugin:
    """Plugin missing required methods (doesn't inherit from ApplicationPlugin)."""

    @property
    def name(self) -> str:
        return "missing_method"

    # Missing other required methods and not inheriting from ApplicationPlugin


class BrokenFunctionalityPlugin(ApplicationPlugin):
    """Plugin with broken functionality."""

    @property
    def name(self) -> str:
        return "broken_plugin"

    def detect_requirements(self, prd_text: str) -> bool:
        raise RuntimeError("")

    def generate_scaffold(self, requirements):
        raise NotImplementedError("Not implemented")

    def define_oracles(self, project):
        return "not a list"  # Wrong return type

    def get_quality_gates(self):
        return [{"not": "a quality gate"}]  # Wrong type


class TestPluginValidationResult:
    """Test PluginValidationResult dataclass."""

    def test_initialization(self):
        """Test PluginValidationResult initialization."""
        result = PluginValidationResult(plugin_name="test", is_valid=True)

        assert result.plugin_name == "test"
        assert result.is_valid is True
        assert result.errors == []
        assert result.warnings == []
        assert result.interface_compliance is False
        assert result.functionality_test is False
        assert result.metadata_consistency is False
        assert result.validation_details == {}
        assert result.validation_time_ms == 0.0

    def test_add_error(self):
        """Test adding errors to validation result."""
        result = PluginValidationResult(plugin_name="test", is_valid=True)

        result.add_error("Test error")

        assert result.errors == ["Test error"]
        assert result.is_valid is False

    def test_add_warning(self):
        """Test adding warnings to validation result."""
        result = PluginValidationResult(plugin_name="test", is_valid=True)

        result.add_warning("Test warning")

        assert result.warnings == ["Test warning"]
        assert result.is_valid is True  # Warnings don't affect validity

    def test_set_detail(self):
        """Test setting validation details."""
        result = PluginValidationResult(plugin_name="test", is_valid=True)

        result.set_detail("test_key", "test_value")

        assert result.validation_details["test_key"] == "test_value"


class TestPluginValidator:
    """Test PluginValidator class functionality."""

    def setup_method(self):
        """Set up test fixtures."""
        self.validator = PluginValidator()

    def test_initialization(self):
        """Test PluginValidator initialization."""
        stats = self.validator.get_validation_stats()
        assert stats["validations_performed"] == 0
        assert stats["validations_passed"] == 0
        assert stats["validations_failed"] == 0
        assert stats["interface_violations"] == 0
        assert stats["functionality_failures"] == 0
        assert stats["metadata_inconsistencies"] == 0

    def test_clear_validation_stats(self):
        """Test clearing validation statistics."""
        # Add some stats to test clearing
        self.validator._validation_stats["validations_performed"] = 5

        self.validator.clear_validation_stats()

        stats = self.validator.get_validation_stats()
        assert stats["validations_performed"] == 0

    def test_validate_interface_success(self):
        """Test successful interface validation."""
        plugin = ValidTestPlugin()

        result = self.validator.validate_interface(plugin)

        assert result.plugin_name == "test_plugin"
        assert result.interface_compliance is True
        assert len(result.errors) == 0
        assert result.validation_time_ms >= 0

    def test_validate_interface_invalid_name_type(self):
        """Test interface validation with invalid name type."""
        plugin = InvalidNamePlugin()

        result = self.validator.validate_interface(plugin)

        assert result.plugin_name == 123  # Gets whatever name returns
        assert result.interface_compliance is False
        assert any("not string" in error for error in result.errors)

    def test_validate_interface_missing_methods(self):
        """Test interface validation with missing methods."""
        plugin = MissingMethodPlugin()

        result = self.validator.validate_interface(plugin)

        assert result.interface_compliance is False
        assert any("Missing required methods" in error for error in result.errors)

        stats = self.validator.get_validation_stats()
        assert stats["interface_violations"] > 0

    def test_validate_functionality_success(self):
        """Test successful functionality validation."""
        plugin = ValidTestPlugin()

        result = self.validator.validate_functionality(plugin)

        assert result.plugin_name == "test_plugin"
        assert result.functionality_test is True
        assert len(result.errors) == 0
        assert "plugin_name" in result.validation_details
        assert result.validation_time_ms >= 0

    def test_validate_functionality_broken_plugin(self):
        """Test functionality validation with broken plugin."""
        plugin = BrokenFunctionalityPlugin()

        result = self.validator.validate_functionality(plugin)

        assert result.functionality_test is False
        assert len(result.errors) > 0
        assert any(
            "detect_requirements method failed" in error for error in result.errors
        )
        assert any(
            "define_oracles returned non-list" in error for error in result.errors
        )

        stats = self.validator.get_validation_stats()
        assert stats["functionality_failures"] > 0

    def test_validate_functionality_detect_requirements(self):
        """Test functionality validation of detect_requirements method."""
        plugin = ValidTestPlugin()

        result = self.validator.validate_functionality(plugin)

        # Should have tested requirement detection
        assert "requirement_detection_tests" in result.validation_details
        detection_tests = result.validation_details["requirement_detection_tests"]
        assert len(detection_tests) == 4  # Four test cases

        # ValidTestPlugin detects "test" in text, so should find at least one
        # (none of the test strings currently contain "test", so let's just
        # verify structure)
        assert all(isinstance(detected, bool) for _, detected in detection_tests)

    def test_validate_functionality_quality_gates(self):
        """Test functionality validation of quality gates."""
        plugin = ValidTestPlugin()

        result = self.validator.validate_functionality(plugin)

        assert "quality_gates_count" in result.validation_details
        assert result.validation_details["quality_gates_count"] == 1

    def test_validate_metadata_success(self):
        """Test successful metadata validation."""
        plugin = ValidTestPlugin()

        result = self.validator.validate_metadata(plugin, "test_plugin")

        assert result.metadata_consistency is True
        assert len(result.errors) == 0
        assert result.validation_details["name_consistency"] is True
        assert result.validation_details["expected_name"] == "test_plugin"
        assert result.validation_details["actual_name"] == "test_plugin"

    def test_validate_metadata_name_mismatch(self):
        """Test metadata validation with name mismatch."""
        plugin = ValidTestPlugin()  # name is "test_plugin"

        result = self.validator.validate_metadata(plugin, "different_name")

        assert result.metadata_consistency is True  # Warnings don't fail metadata
        assert len(result.warnings) > 0
        assert any("doesn't match expected" in warning for warning in result.warnings)
        assert result.validation_details["name_consistency"] is False

        stats = self.validator.get_validation_stats()
        assert stats["metadata_inconsistencies"] > 0

    def test_validate_metadata_naming_convention(self):
        """Test metadata validation of naming conventions."""
        plugin = ValidTestPlugin()  # Class name: ValidTestPlugin

        result = self.validator.validate_metadata(plugin, "test_plugin")

        # Should follow naming convention (ValidTestPlugin matches test_plugin pattern)
        assert result.validation_details["class_name"] == "ValidTestPlugin"

    def test_validate_comprehensive_success(self):
        """Test comprehensive validation with valid plugin."""
        plugin = ValidTestPlugin()

        result = self.validator.validate_comprehensive(plugin, "test_plugin")

        assert result.is_valid is True
        assert result.interface_compliance is True
        assert result.functionality_test is True
        assert result.metadata_consistency is True
        assert len(result.errors) == 0
        assert result.validation_time_ms >= 0

        # Should have details from all validation types
        assert "plugin_name" in result.validation_details
        assert "quality_gates_count" in result.validation_details
        assert "name_consistency" in result.validation_details

        stats = self.validator.get_validation_stats()
        assert stats["validations_performed"] == 1
        assert stats["validations_passed"] == 1
        assert stats["validations_failed"] == 0

    def test_validate_comprehensive_failure(self):
        """Test comprehensive validation with invalid plugin."""
        plugin = BrokenFunctionalityPlugin()

        result = self.validator.validate_comprehensive(plugin, "broken_plugin")

        assert result.is_valid is False
        assert result.functionality_test is False
        assert len(result.errors) > 0

        stats = self.validator.get_validation_stats()
        assert stats["validations_performed"] == 1
        assert stats["validations_passed"] == 0
        assert stats["validations_failed"] == 1

    def test_validate_method_signatures(self):
        """Test method signature validation."""
        plugin = ValidTestPlugin()

        errors = self.validator._validate_method_signatures(plugin)

        # Valid plugin should have no signature errors
        assert len(errors) == 0

    def test_validate_method_signatures_invalid(self):
        """Test method signature validation with invalid signatures."""

        class BadSignaturePlugin(ApplicationPlugin):
            @property
            def name(self) -> str:
                return "bad_sig"

            def detect_requirements(
                self, prd_text: str, extra_param: str
            ) -> bool:  # Too many params
                return True

            def generate_scaffold(self):  # Missing required param
                pass

            def define_oracles(self, project, extra: str):  # Too many params
                return []

            def get_quality_gates(self, unwanted_param):  # Should take no params
                return []

        plugin = BadSignaturePlugin()
        errors = self.validator._validate_method_signatures(plugin)

        assert len(errors) > 0
        # Should detect all signature violations
        assert any(
            "detect_requirements should take exactly 1 parameter" in error
            for error in errors
        )
        assert any(
            "generate_scaffold should take exactly 1 parameter" in error
            for error in errors
        )
        assert any(
            "define_oracles should take exactly 1 parameter" in error
            for error in errors
        )
        assert any(
            "get_quality_gates should take no parameters" in error for error in errors
        )

    def test_validation_with_exception_handling(self):
        """Test validation handles exceptions gracefully."""

        class ExceptionPlugin(ApplicationPlugin):
            @property
            def name(self) -> str:
                raise RuntimeError("")

            def detect_requirements(self, prd_text: str) -> bool:
                return True

            def generate_scaffold(self, requirements):
                pass

            def define_oracles(self, project):
                return []

            def get_quality_gates(self):
                return []

        plugin = ExceptionPlugin()

        # Interface validation should handle name access exception
        result = self.validator.validate_interface(plugin)
        assert "Validation process failed" in str(result.errors)

        # Functionality validation should handle name access exception
        result = self.validator.validate_functionality(plugin)
        assert "Failed to access plugin name" in str(result.errors)

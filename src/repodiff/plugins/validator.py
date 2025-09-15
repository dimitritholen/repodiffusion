"""
Plugin validation system for comprehensive plugin testing.

This module provides thorough validation of ApplicationPlugin implementations,
including interface compliance, functional testing, and metadata consistency.
"""

import inspect
import logging
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

from repodiff.core import (
    ApplicationPlugin,
    Oracle,
    ProjectStructure,
    QualityGate,
    Requirements,
)

logger = logging.getLogger(__name__)


@dataclass
class PluginValidationResult:
    """
    Result of plugin validation.

    Contains detailed information about validation status,
    errors, warnings, and specific compliance checks.
    """

    plugin_name: str
    is_valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    interface_compliance: bool = False
    functionality_test: bool = False
    metadata_consistency: bool = False
    validation_details: Dict[str, Any] = field(default_factory=dict)
    validation_time_ms: float = 0.0

    def add_error(self, error: str) -> None:
        """Add an error to the validation result."""
        self.errors.append(error)
        self.is_valid = False

    def add_warning(self, warning: str) -> None:
        """Add a warning to the validation result."""
        self.warnings.append(warning)

    def set_detail(self, key: str, value: Any) -> None:
        """Set validation detail information."""
        self.validation_details[key] = value


class PluginValidator:
    """
    Validates plugin implementations for compliance and functionality.

    Provides comprehensive validation including interface compliance,
    functional testing, metadata consistency, and integration compatibility.
    """

    def __init__(self) -> None:
        """Initialize plugin validator."""
        self._validation_stats = {
            "validations_performed": 0,
            "validations_passed": 0,
            "validations_failed": 0,
            "interface_violations": 0,
            "functionality_failures": 0,
            "metadata_inconsistencies": 0,
        }

    def validate_interface(
        self, plugin: ApplicationPlugin
    ) -> PluginValidationResult:  # noqa: PLR0912
        """
        Validate plugin implements ApplicationPlugin interface correctly.

        Args:
            plugin: Plugin instance to validate

        Returns:
            Validation result with interface compliance details

        Raises:
            PluginValidationError: If validation process fails
        """
        start_time = time.time()

        try:
            plugin_name = plugin.name if hasattr(plugin, "name") else "unknown"
        except Exception:
            plugin_name = "unknown"

        result = PluginValidationResult(plugin_name=plugin_name, is_valid=True)

        try:
            logger.debug(
                f"Validating interface compliance for plugin: {result.plugin_name}"
            )

            # Check required methods exist and are callable
            required_methods = [
                "name",
                "detect_requirements",
                "generate_scaffold",
                "define_oracles",
                "get_quality_gates",
            ]

            missing_methods = []
            invalid_methods = []

            for method_name in required_methods:
                if not hasattr(plugin, method_name):
                    missing_methods.append(method_name)
                    continue

                method = getattr(plugin, method_name)

                # Check if it's callable (for methods) or accessible (for properties)
                if method_name == "name":
                    # Name should be a property or attribute
                    try:
                        # Try to access as property
                        name_value = plugin.name
                        if not isinstance(name_value, str):
                            invalid_methods.append(f"{method_name} (not string)")  # type: ignore[unreachable]
                    except Exception as e:
                        invalid_methods.append(f"{method_name} (access error: {e})")
                # Other methods should be callable
                elif not callable(method):
                    invalid_methods.append(f"{method_name} (not callable)")

            # Report missing methods
            if missing_methods:
                result.add_error(f"Missing required methods: {missing_methods}")
                self._validation_stats["interface_violations"] += 1

            # Report invalid methods
            if invalid_methods:
                result.add_error(f"Invalid method implementations: {invalid_methods}")
                self._validation_stats["interface_violations"] += 1

            # Check method signatures
            signature_errors = self._validate_method_signatures(plugin)
            for error in signature_errors:
                result.add_error(error)

            # Set compliance status
            result.interface_compliance = len(result.errors) == 0

            if result.interface_compliance:
                result.set_detail("interface_methods", "all required methods present")
                logger.debug(
                    f"Interface validation passed for plugin: {result.plugin_name}"
                )
            else:
                logger.warning(
                    f"Interface validation failed for plugin: {result.plugin_name}"
                )

        except Exception as e:
            logger.exception(
                f"Interface validation error for plugin {result.plugin_name}"
            )
            result.add_error(f"Validation process failed: {e}")
            self._validation_stats["interface_violations"] += 1
            return result
        else:
            return result
        finally:
            result.validation_time_ms = (time.time() - start_time) * 1000

    def validate_functionality(  # noqa: PLR0912, PLR0915
        self, plugin: ApplicationPlugin
    ) -> PluginValidationResult:
        """
        Test basic plugin functionality with sample inputs.

        Args:
            plugin: Plugin instance to validate

        Returns:
            Validation result with functionality test details

        Raises:
            PluginValidationError: If validation process fails
        """
        start_time = time.time()

        try:
            plugin_name = plugin.name if hasattr(plugin, "name") else "unknown"
        except Exception:
            plugin_name = "unknown"

        result = PluginValidationResult(plugin_name=plugin_name, is_valid=True)

        try:
            logger.debug(f"Validating functionality for plugin: {result.plugin_name}")

            # Test name property
            try:
                name = plugin.name
                if not isinstance(name, str) or not name.strip():
                    result.add_error("Plugin name is empty or not a string")
                else:
                    result.set_detail("plugin_name", name)
            except Exception as e:
                result.add_error(f"Failed to access plugin name: {e}")

            # Test detect_requirements method
            test_requirements_texts = [
                "Build a web application with user authentication",
                "Create a command-line tool for data processing",
                "Develop a Python library for mathematical calculations",
                "Design a game with multiple levels and scoring",
            ]

            detection_results = []
            try:
                for test_text in test_requirements_texts:
                    detected = plugin.detect_requirements(test_text)
                    detection_results.append((test_text[:30] + "...", detected))

                    if not isinstance(detected, bool):
                        result.add_error(f"detect_req non-bool: {type(detected)}")  # type: ignore[unreachable]

                result.set_detail("requirement_detection_tests", detection_results)

                # Check if plugin detects at least one requirement type
                if not any(detected for _, detected in detection_results):
                    result.add_warning(
                        "Plugin doesn't detect any of the test requirements"
                    )

            except Exception as e:
                result.add_error(f"detect_requirements method failed: {e}")

            # Test get_quality_gates method
            try:
                quality_gates = plugin.get_quality_gates()
                if not isinstance(quality_gates, list):
                    result.add_error(f"get_gates non-list: {type(quality_gates)}")  # type: ignore[unreachable]
                else:
                    # Validate quality gate objects
                    invalid_gates = []
                    for i, gate in enumerate(quality_gates):
                        if not isinstance(gate, QualityGate):
                            invalid_gates.append(f"Index {i}: not a QualityGate")  # type: ignore[unreachable]

                    if invalid_gates:
                        result.add_error(f"Invalid quality gates: {invalid_gates}")
                    else:
                        result.set_detail("quality_gates_count", len(quality_gates))

            except Exception as e:
                result.add_error(f"get_quality_gates method failed: {e}")

            # Test generate_scaffold method with mock requirements
            try:
                mock_requirements = Requirements(
                    text="Test application requirements",
                    application_type=result.plugin_name,
                    features=["feature1", "feature2"],
                    constraints=["constraint1"],
                )

                # This is a basic test - we don't expect it to succeed fully,
                # but it should at least be callable and not crash immediately
                try:
                    scaffold = plugin.generate_scaffold(mock_requirements)
                    result.set_detail("scaffold_generation", "method callable")

                    # Basic validation of scaffold structure if returned
                    if hasattr(scaffold, "root_path") and hasattr(scaffold, "files"):
                        result.set_detail("scaffold_structure", "appears valid")

                except NotImplementedError:
                    result.add_warning(
                        "generate_scaffold not implemented (placeholder)"
                    )
                except Exception as e:
                    result.add_warning(f"generate_scaffold failed with test data: {e}")

            except Exception as e:
                result.add_error(f"generate_scaffold validation failed: {e}")

            # Test define_oracles method with mock project
            try:
                # Use proper temporary directory
                temp_dir = tempfile.mkdtemp()
                mock_project = ProjectStructure(
                    root_path=Path(temp_dir),
                    files={"test.py": "# test file"},
                    directories=["src", "tests"],
                    dependencies=["pytest"],
                )

                oracles = plugin.define_oracles(mock_project)
                if not isinstance(oracles, list):
                    result.add_error(f"oracles returned non-list: {type(oracles)}")  # type: ignore[unreachable]
                else:
                    # Validate oracle objects
                    invalid_oracles = []
                    for i, oracle in enumerate(oracles):
                        if not isinstance(oracle, Oracle):
                            invalid_oracles.append(f"Index {i}: not an Oracle instance")  # type: ignore[unreachable]

                    if invalid_oracles:
                        result.add_warning(f"Invalid oracles: {invalid_oracles}")
                    else:
                        result.set_detail("oracles_count", len(oracles))

            except NotImplementedError:
                result.add_warning("define_oracles not implemented (placeholder)")
            except Exception as e:
                result.add_error(f"define_oracles method failed: {e}")

            # Set functionality status
            result.functionality_test = len(result.errors) == 0

            if result.functionality_test:
                logger.debug(
                    f"Functionality validation passed for plugin: {result.plugin_name}"
                )
            else:
                logger.warning(
                    f"Functionality validation failed for plugin: {result.plugin_name}"
                )
                self._validation_stats["functionality_failures"] += 1

        except Exception as e:
            logger.exception(
                f"Functionality validation error for plugin {result.plugin_name}"
            )
            result.add_error(f"Functionality validation process failed: {e}")
            self._validation_stats["functionality_failures"] += 1
            return result
        else:
            return result
        finally:
            result.validation_time_ms = (time.time() - start_time) * 1000

    def validate_metadata(
        self, plugin: ApplicationPlugin, expected_app_type: str
    ) -> PluginValidationResult:
        """
        Validate plugin metadata consistency.

        Args:
            plugin: Plugin instance to validate
            expected_app_type: Expected application type name

        Returns:
            Validation result with metadata consistency details
        """
        start_time = time.time()

        try:
            plugin_name = plugin.name if hasattr(plugin, "name") else "unknown"
        except Exception:
            plugin_name = "unknown"

        result = PluginValidationResult(plugin_name=plugin_name, is_valid=True)

        try:
            logger.debug(
                f"Validating metadata consistency for plugin: {result.plugin_name}"
            )

            # Check name consistency
            try:
                plugin_name = plugin.name
                if plugin_name != expected_app_type:
                    result.add_warning(
                        f"Plugin name '{plugin_name}' != expected '{expected_app_type}'"
                    )
                    self._validation_stats["metadata_inconsistencies"] += 1

                result.set_detail("name_consistency", plugin_name == expected_app_type)
                result.set_detail("expected_name", expected_app_type)
                result.set_detail("actual_name", plugin_name)

            except Exception as e:
                result.add_error(f"Failed to validate plugin name: {e}")

            # Check class naming conventions
            class_name = plugin.__class__.__name__
            expected_patterns = [
                f"{expected_app_type.title()}Plugin",
                f"{expected_app_type.upper()}Plugin",
                f"{expected_app_type}Plugin",
            ]

            name_follows_convention = any(
                pattern.lower() == class_name.lower() for pattern in expected_patterns
            )

            if not name_follows_convention:
                result.add_warning(
                    f"Class name '{class_name}' doesn't follow naming convention. "
                    f"Expected patterns: {expected_patterns}"
                )

            result.set_detail("class_name", class_name)
            result.set_detail("follows_naming_convention", name_follows_convention)

            # Set metadata consistency status
            result.metadata_consistency = len(result.errors) == 0

            if result.metadata_consistency:
                logger.debug(
                    f"Metadata validation passed for plugin: {result.plugin_name}"
                )
            else:
                logger.warning(
                    f"Metadata validation failed for plugin: {result.plugin_name}"
                )

        except Exception as e:
            logger.exception(
                f"Metadata validation error for plugin {result.plugin_name}"
            )
            result.add_error(f"Metadata validation process failed: {e}")
            return result
        else:
            return result
        finally:
            result.validation_time_ms = (time.time() - start_time) * 1000

    def validate_comprehensive(
        self, plugin: ApplicationPlugin, expected_app_type: str
    ) -> PluginValidationResult:
        """
        Perform comprehensive validation including all checks.

        Args:
            plugin: Plugin instance to validate
            expected_app_type: Expected application type name

        Returns:
            Combined validation result from all checks
        """
        start_time = time.time()

        logger.info(
            f"Performing comprehensive validation for plugin: {expected_app_type}"
        )

        # Run all validation checks
        interface_result = self.validate_interface(plugin)
        functionality_result = self.validate_functionality(plugin)
        metadata_result = self.validate_metadata(plugin, expected_app_type)

        # Combine results
        combined_result = PluginValidationResult(
            plugin_name=interface_result.plugin_name,
            is_valid=True,
            interface_compliance=interface_result.interface_compliance,
            functionality_test=functionality_result.functionality_test,
            metadata_consistency=metadata_result.metadata_consistency,
        )

        # Combine errors and warnings
        combined_result.errors.extend(interface_result.errors)
        combined_result.errors.extend(functionality_result.errors)
        combined_result.errors.extend(metadata_result.errors)

        combined_result.warnings.extend(interface_result.warnings)
        combined_result.warnings.extend(functionality_result.warnings)
        combined_result.warnings.extend(metadata_result.warnings)

        # Combine validation details
        combined_result.validation_details.update(interface_result.validation_details)
        combined_result.validation_details.update(
            functionality_result.validation_details
        )
        combined_result.validation_details.update(metadata_result.validation_details)

        # Set overall validity
        combined_result.is_valid = (
            combined_result.interface_compliance
            and combined_result.functionality_test
            and combined_result.metadata_consistency
            and len(combined_result.errors) == 0
        )

        combined_result.validation_time_ms = (time.time() - start_time) * 1000

        # Update statistics
        self._validation_stats["validations_performed"] += 1
        if combined_result.is_valid:
            self._validation_stats["validations_passed"] += 1
        else:
            self._validation_stats["validations_failed"] += 1

        logger.info(
            f"Comprehensive validation completed for {expected_app_type}: "
            f"{'PASSED' if combined_result.is_valid else 'FAILED'}"
        )

        return combined_result

    def _validate_method_signatures(self, plugin: ApplicationPlugin) -> List[str]:
        """Validate method signatures match expected interface."""
        errors = []

        try:
            # Check detect_requirements signature
            detect_sig = inspect.signature(plugin.detect_requirements)
            if len(detect_sig.parameters) != 1:
                errors.append(
                    "detect_requirements should take exactly 1 parameter (prd_text)"
                )

            # Check generate_scaffold signature
            scaffold_sig = inspect.signature(plugin.generate_scaffold)
            if len(scaffold_sig.parameters) != 1:
                errors.append(
                    "generate_scaffold should take exactly 1 parameter (requirements)"
                )

            # Check define_oracles signature
            oracles_sig = inspect.signature(plugin.define_oracles)
            if len(oracles_sig.parameters) != 1:
                errors.append(
                    "define_oracles should take exactly 1 parameter (project)"
                )

            # Check get_quality_gates signature
            gates_sig = inspect.signature(plugin.get_quality_gates)
            if len(gates_sig.parameters) != 0:
                errors.append("get_quality_gates should take no parameters")

        except Exception as e:
            errors.append(f"Signature validation failed: {e}")

        return errors

    def get_validation_stats(self) -> Dict[str, int]:
        """Get plugin validation statistics."""
        return dict(self._validation_stats)

    def clear_validation_stats(self) -> None:
        """Clear validation statistics."""
        self._validation_stats = {
            "validations_performed": 0,
            "validations_passed": 0,
            "validations_failed": 0,
            "interface_violations": 0,
            "functionality_failures": 0,
            "metadata_inconsistencies": 0,
        }

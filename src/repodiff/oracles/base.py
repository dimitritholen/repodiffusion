"""
Base oracle implementation.
"""

import time
from abc import abstractmethod
from typing import Any, Dict

from repodiff.core import Oracle, ProjectStructure, ValidationResult


class BaseOracle(Oracle):
    """Base implementation providing common oracle functionality."""

    def __init__(self, name: str) -> None:
        self._name = name

    @property
    def name(self) -> str:
        """Name of the oracle."""
        return self._name

    def validate(self, project: ProjectStructure) -> ValidationResult:
        """Run validation and return results."""
        start_time = time.time()

        try:
            passed, errors, warnings, details = self._execute_validation(project)
            execution_time = time.time() - start_time

            return ValidationResult(
                oracle_name=self.name,
                passed=passed,
                errors=errors,
                warnings=warnings,
                execution_time=execution_time,
                details=details,
            )
        except Exception as e:
            execution_time = time.time() - start_time
            return ValidationResult(
                oracle_name=self.name,
                passed=False,
                errors=[f"Oracle execution failed: {e!s}"],
                warnings=[],
                execution_time=execution_time,
                details={"exception": str(e)},
            )

    @abstractmethod
    def _execute_validation(
        self, project: ProjectStructure
    ) -> tuple[bool, list[str], list[str], Dict[str, Any]]:
        """
        Execute the actual validation logic.

        Returns:
            tuple of (passed, errors, warnings, details)
        """
        pass

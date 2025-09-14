"""
Base application plugin implementation.
"""

from abc import abstractmethod
from typing import List

from repodiff.core import (
    ApplicationPlugin,
    Oracle,
    ProjectStructure,
    QualityGate,
    Requirements,
)


class BaseApplicationPlugin(ApplicationPlugin):
    """Base implementation providing common plugin functionality."""

    def __init__(self) -> None:
        super().__init__()

    @property
    @abstractmethod
    def name(self) -> str:
        """Application type name (e.g., 'webapp', 'cli', 'game')."""
        pass

    @abstractmethod
    def detect_requirements(self, prd_text: str) -> bool:
        """Return True if PRD describes this application type."""
        pass

    @abstractmethod
    def generate_scaffold(self, requirements: Requirements) -> ProjectStructure:
        """Create initial project structure and files."""
        pass

    @abstractmethod
    def define_oracles(self, project: ProjectStructure) -> List[Oracle]:
        """Define validation checks for this application type."""
        pass

    @abstractmethod
    def get_quality_gates(self) -> List[QualityGate]:
        """Return required quality standards."""
        pass

    def _extract_keywords(self, text: str, keywords: List[str]) -> bool:
        """Helper method to check if text contains any of the given keywords."""
        text_lower = text.lower()
        return any(keyword.lower() in text_lower for keyword in keywords)

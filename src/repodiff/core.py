"""
Core data structures and interfaces for Repo Diffusion.

This module defines the fundamental types and abstract interfaces used
throughout the application generation system.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Union


@dataclass
class Requirements:
    """Represents parsed application requirements from PRD."""

    text: str
    application_type: Optional[str] = None
    features: List[str] = field(default_factory=list)
    constraints: List[str] = field(default_factory=list)


@dataclass
class ProjectStructure:
    """Represents the complete structure of a generated project."""

    root_path: Union[str, Path]
    files: Dict[str, str]  # Relative path -> file content
    directories: List[str]
    dependencies: List[str]

    def __post_init__(self) -> None:
        # Convert string paths to Path objects
        if isinstance(self.root_path, str):
            object.__setattr__(self, "root_path", Path(self.root_path))


@dataclass
class ValidationResult:
    """Result of oracle validation."""

    oracle_name: str
    passed: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    execution_time: float = 0.0
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class QualityGate:
    """Defines a quality threshold that must be met."""

    name: str
    description: str
    threshold: float
    metric_type: str  # e.g., "coverage", "score", "count"
    required: bool = True


class Oracle(ABC):
    """Abstract base class for validation oracles."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Name of the oracle."""
        pass

    @abstractmethod
    def validate(self, project: ProjectStructure) -> ValidationResult:
        """Run validation and return results."""
        pass


class ApplicationPlugin(ABC):
    """Abstract interface for different application types."""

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

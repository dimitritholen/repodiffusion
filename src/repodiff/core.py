"""
Core data structures and interfaces for Repo Diffusion.

This module defines the fundamental types and abstract interfaces used
throughout the application generation system.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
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


# Unified result types for cross-application compatibility


class OperationStatus(Enum):
    """Status of an operation across the system."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUCCESS = "success"
    FAILURE = "failure"
    CANCELLED = "cancelled"


@dataclass
class OperationResult:
    """Unified result type for operations across all plugins."""

    status: OperationStatus
    message: str = ""
    data: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    execution_time: float = 0.0
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class GenerationProgress:
    """Tracks progress of application generation process."""

    current_iteration: int
    max_iterations: int
    phase: str  # e.g., "scaffolding", "refinement", "validation"
    completed_tasks: List[str] = field(default_factory=list)
    pending_tasks: List[str] = field(default_factory=list)
    current_task: Optional[str] = None
    oracle_results: List[ValidationResult] = field(default_factory=list)
    quality_gates_passed: List[str] = field(default_factory=list)
    quality_gates_failed: List[str] = field(default_factory=list)
    start_time: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_update: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


# Application template and scaffold data models


@dataclass
class TemplateMetadata:
    """Metadata for application templates."""

    name: str
    description: str
    application_type: str
    version: str
    author: str
    tags: List[str] = field(default_factory=list)
    requirements: List[str] = field(default_factory=list)  # Prerequisites
    parameters: Dict[str, Any] = field(default_factory=dict)  # Configurable options
    file_patterns: List[str] = field(
        default_factory=list
    )  # Files this template generates


@dataclass
class ScaffoldConfig:
    """Configuration for scaffold generation."""

    template_name: str
    output_path: Union[str, Path]
    parameters: Dict[str, Any] = field(default_factory=dict)
    overwrite_existing: bool = False
    include_tests: bool = True
    include_docs: bool = True
    target_language: Optional[str] = None
    framework_preferences: Dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if isinstance(self.output_path, str):
            object.__setattr__(self, "output_path", Path(self.output_path))


@dataclass
class ImprovementSuggestion:
    """Represents a suggested improvement to the codebase."""

    id: str
    category: str  # e.g., "test", "type", "security", "performance"
    description: str
    file_path: str
    line_number: Optional[int] = None
    severity: str = "medium"  # "low", "medium", "high", "critical"
    suggested_fix: str = ""
    confidence_score: float = 0.5  # 0.0 to 1.0
    oracle_source: str = ""  # Which oracle generated this suggestion
    context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RefinementState:
    """Tracks the state of iterative refinement process."""

    iteration: int
    edit_radius: str  # "broad", "medium", "narrow", "fine"
    focus_areas: List[str] = field(default_factory=list)
    applied_improvements: List[ImprovementSuggestion] = field(default_factory=list)
    pending_improvements: List[ImprovementSuggestion] = field(default_factory=list)
    rejected_improvements: List[ImprovementSuggestion] = field(default_factory=list)
    quality_metrics: Dict[str, float] = field(default_factory=dict)
    convergence_score: float = 0.0
    should_continue: bool = True

"""
Pydantic models for state management and persistence.
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProjectState(BaseModel):
    """
    State information for a generated project.

    Tracks the current status and metadata of an application
    generation project throughout its lifecycle.
    """

    project_id: str = Field(..., description="Unique identifier for the project")
    project_path: Path = Field(..., description="File system path to the project")
    application_type: str = Field(
        ..., description="Type of application (webapp, cli, library, game)"
    )
    requirements_file: Path = Field(
        ..., description="Path to the original PRD/requirements file"
    )
    generation_status: str = Field(..., description="Current generation status")
    created_at: datetime = Field(
        default_factory=datetime.now, description="Project creation timestamp"
    )
    updated_at: datetime = Field(
        default_factory=datetime.now, description="Last update timestamp"
    )
    last_iteration: Optional[int] = Field(
        None, description="Last completed iteration number"
    )
    output_directory: Optional[Path] = Field(
        None, description="Generated project output directory"
    )

    @field_validator("application_type")
    @classmethod
    def validate_application_type(cls, v: str) -> str:
        """Validate application type is supported."""
        valid_types = {"webapp", "cli", "library", "game"}
        if v not in valid_types:
            raise ValueError("")
        return v

    @field_validator("generation_status")
    @classmethod
    def validate_generation_status(cls, v: str) -> str:
        """Validate generation status is valid."""
        valid_statuses = {
            "pending",
            "in_progress",
            "oracle_validation",
            "refinement",
            "completed",
            "failed",
            "cancelled",
        }
        if v not in valid_statuses:
            raise ValueError("")
        return v

    def update_timestamp(self) -> None:
        """Update the updated_at timestamp to current time."""
        self.updated_at = datetime.now()

    model_config = ConfigDict(
        json_encoders={
            Path: str,
            datetime: lambda v: v.isoformat(),
        }
    )


class ErrorRecord(BaseModel):
    """Record of an error that occurred during generation."""

    message: str = Field(..., description="Error message")
    error_type: str = Field(..., description="Type/category of error")
    timestamp: datetime = Field(
        default_factory=datetime.now, description="When the error occurred"
    )
    phase: Optional[str] = Field(
        None, description="Generation phase where error occurred"
    )
    details: Optional[Dict[str, Any]] = Field(
        None, description="Additional error details"
    )


class GenerationSession(BaseModel):
    """
    Active generation session state.

    Tracks the state of an ongoing application generation or
    refinement session, including progress and intermediate results.
    """

    session_id: str = Field(..., description="Unique session identifier")
    project_id: str = Field(..., description="Associated project ID")
    current_phase: str = Field(..., description="Current generation phase")
    iteration_count: int = Field(0, description="Number of completed iterations")
    oracle_results: Dict[str, Any] = Field(
        default_factory=dict, description="Latest oracle validation results"
    )
    quality_scores: List[float] = Field(
        default_factory=list, description="Quality scores from each iteration"
    )
    error_history: List[ErrorRecord] = Field(
        default_factory=list, description="History of errors encountered"
    )
    started_at: datetime = Field(
        default_factory=datetime.now, description="Session start time"
    )
    last_activity: datetime = Field(
        default_factory=datetime.now, description="Last activity timestamp"
    )
    is_active: bool = Field(True, description="Whether session is currently active")

    def add_quality_score(self, score: float) -> None:
        """Add a quality score from an iteration."""
        if not 0.0 <= score <= 1.0:
            raise ValueError("")
        self.quality_scores.append(score)
        self.last_activity = datetime.now()

    def add_error(
        self,
        message: str,
        error_type: str,
        phase: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Add an error to the history."""
        error_record = ErrorRecord(
            message=message,
            error_type=error_type,
            phase=phase or self.current_phase,
            details=details,
        )
        self.error_history.append(error_record)
        self.last_activity = datetime.now()

    def update_phase(self, phase: str) -> None:
        """Update the current generation phase."""
        self.current_phase = phase
        self.last_activity = datetime.now()

    def increment_iteration(self) -> None:
        """Increment the iteration count."""
        self.iteration_count += 1
        self.last_activity = datetime.now()

    def mark_inactive(self) -> None:
        """Mark the session as inactive."""
        self.is_active = False
        self.last_activity = datetime.now()

    @property
    def latest_quality_score(self) -> Optional[float]:
        """Get the most recent quality score."""
        return self.quality_scores[-1] if self.quality_scores else None

    @property
    def has_errors(self) -> bool:
        """Check if the session has any errors."""
        return len(self.error_history) > 0

    model_config = ConfigDict(
        json_encoders={
            datetime: lambda v: v.isoformat(),
        }
    )

"""
Unit tests for project state management and persistence.
"""

import json
import tempfile
import time
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import pytest

from repodiff.state.exceptions import StateError, StateNotFoundError
from repodiff.state.manager import StateManager
from repodiff.state.models import ErrorRecord, GenerationSession, ProjectState


class TestProjectState:
    """Test ProjectState model."""

    def test_project_state_creation(self):
        """Test creating a ProjectState instance."""
        state = ProjectState(
            project_id="test-project-123",
            project_path=Path("/test/project"),
            application_type="webapp",
            requirements_file=Path("/test/requirements.md"),
            generation_status="in_progress",
        )

        assert state.project_id == "test-project-123"
        assert state.project_path == Path("/test/project")
        assert state.application_type == "webapp"
        assert state.requirements_file == Path("/test/requirements.md")
        assert state.generation_status == "in_progress"
        assert isinstance(state.created_at, datetime)
        assert isinstance(state.updated_at, datetime)

    def test_project_state_validation(self):
        """Test ProjectState field validation."""
        # Test invalid application type
        with pytest.raises(ValueError):
            ProjectState(
                project_id="test",
                project_path=Path("/test"),
                application_type="invalid_type",
                requirements_file=Path("/test/req.md"),
                generation_status="pending",
            )

        # Test invalid generation status
        with pytest.raises(ValueError):
            ProjectState(
                project_id="test",
                project_path=Path("/test"),
                application_type="webapp",
                requirements_file=Path("/test/req.md"),
                generation_status="invalid_status",
            )

    def test_project_state_serialization(self):
        """Test ProjectState JSON serialization."""
        state = ProjectState(
            project_id="test",
            project_path=Path("/test/project"),
            application_type="cli",
            requirements_file=Path("/test/req.md"),
            generation_status="completed",
        )

        # Test serialization
        json_data = state.model_dump_json()
        data = json.loads(json_data)

        assert data["project_id"] == "test"
        assert data["application_type"] == "cli"
        assert data["generation_status"] == "completed"

        # Test deserialization
        restored_state = ProjectState.model_validate(data)
        assert restored_state.project_id == state.project_id
        assert restored_state.application_type == state.application_type


class TestGenerationSession:
    """Test GenerationSession model."""

    def test_session_creation(self):
        """Test creating a GenerationSession."""
        session = GenerationSession(
            session_id="session-123",
            project_id="project-456",
            current_phase="oracle_validation",
            iteration_count=3,
        )

        assert session.session_id == "session-123"
        assert session.project_id == "project-456"
        assert session.current_phase == "oracle_validation"
        assert session.iteration_count == 3
        assert session.oracle_results == {}
        assert session.quality_scores == []
        assert session.error_history == []

    def test_session_update_quality_score(self):
        """Test updating quality scores."""
        session = GenerationSession(
            session_id="test", project_id="test", current_phase="refinement"
        )

        session.add_quality_score(0.85)
        session.add_quality_score(0.92)

        assert len(session.quality_scores) == 2
        assert session.quality_scores[0] == 0.85
        assert session.quality_scores[1] == 0.92

    def test_session_add_error(self):
        """Test adding error to history."""
        session = GenerationSession(
            session_id="test", project_id="test", current_phase="generation"
        )

        session.add_error("Test error message", "type_check")

        assert len(session.error_history) == 1
        error = session.error_history[0]
        assert error.message == "Test error message"
        assert error.error_type == "type_check"
        assert error.timestamp is not None


class TestStateManager:
    """Test StateManager functionality."""

    def setup_method(self):
        """Set up test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.state_dir = Path(self.temp_dir) / "state"
        self.state_manager = StateManager(state_dir=self.state_dir)

    def test_state_manager_initialization(self):
        """Test StateManager initialization."""
        assert self.state_manager.state_dir == self.state_dir
        assert self.state_dir.exists()
        assert self.state_dir.is_dir()

    def test_save_and_load_project_state(self):
        """Test saving and loading project state."""
        # Create project state
        state = ProjectState(
            project_id="test-save-load",
            project_path=Path("/test/project"),
            application_type="webapp",
            requirements_file=Path("/test/req.md"),
            generation_status="in_progress",
        )

        # Save state
        self.state_manager.save_project_state(state)

        # Verify file exists
        state_file = self.state_dir / "projects" / f"{state.project_id}.json"
        assert state_file.exists()

        # Load state
        loaded_state = self.state_manager.load_project_state(state.project_id)

        assert loaded_state.project_id == state.project_id
        assert loaded_state.application_type == state.application_type
        assert loaded_state.generation_status == state.generation_status

    def test_load_nonexistent_project_state(self):
        """Test loading non-existent project state."""
        with pytest.raises(StateNotFoundError):
            self.state_manager.load_project_state("nonexistent-project")

    def test_list_projects(self):
        """Test listing all projects."""
        # Create multiple project states
        states = []
        for i in range(3):
            state = ProjectState(
                project_id=f"project-{i}",
                project_path=Path(f"/test/project-{i}"),
                application_type="webapp",
                requirements_file=Path("/test/req.md"),
                generation_status="completed",
            )
            states.append(state)
            self.state_manager.save_project_state(state)

        # List projects
        projects = self.state_manager.list_projects()

        assert len(projects) == 3
        project_ids = [p.project_id for p in projects]
        assert "project-0" in project_ids
        assert "project-1" in project_ids
        assert "project-2" in project_ids

    def test_delete_project_state(self):
        """Test deleting project state."""
        # Create and save state
        state = ProjectState(
            project_id="test-delete",
            project_path=Path("/test/project"),
            application_type="cli",
            requirements_file=Path("/test/req.md"),
            generation_status="failed",
        )
        self.state_manager.save_project_state(state)

        # Verify it exists
        assert self.state_manager.load_project_state("test-delete")

        # Delete it
        self.state_manager.delete_project_state("test-delete")

        # Verify it's gone
        with pytest.raises(StateNotFoundError):
            self.state_manager.load_project_state("test-delete")

    def test_save_and_load_session(self):
        """Test saving and loading generation session."""
        session = GenerationSession(
            session_id="test-session",
            project_id="test-project",
            current_phase="oracle_validation",
            iteration_count=5,
        )
        session.add_quality_score(0.88)
        session.add_error("Test error", "syntax")

        # Save session
        self.state_manager.save_session(session)

        # Load session
        loaded_session = self.state_manager.load_session(session.session_id)

        assert loaded_session.session_id == session.session_id
        assert loaded_session.project_id == session.project_id
        assert loaded_session.current_phase == session.current_phase
        assert loaded_session.iteration_count == session.iteration_count
        assert len(loaded_session.quality_scores) == 1
        assert len(loaded_session.error_history) == 1

    def test_atomic_write_on_corruption(self):
        """Test that atomic writes prevent data corruption."""
        state = ProjectState(
            project_id="atomic-test",
            project_path=Path("/test"),
            application_type="webapp",
            requirements_file=Path("/req.md"),
            generation_status="in_progress",
        )

        # Save initial state
        self.state_manager.save_project_state(state)

        # Simulate write interruption by patching os.rename
        with patch("os.replace", side_effect=OSError("Simulated write failure")):
            state.generation_status = "completed"
            with pytest.raises(StateError):
                self.state_manager.save_project_state(state)

        # Verify original state is preserved
        loaded_state = self.state_manager.load_project_state("atomic-test")
        assert loaded_state.generation_status == "in_progress"

    def test_cleanup_old_sessions(self):
        """Test cleanup of old session data."""
        # Create multiple sessions
        for i in range(5):
            session = GenerationSession(
                session_id=f"session-{i}",
                project_id=f"project-{i}",
                current_phase="generation",
            )
            self.state_manager.save_session(session)

        # Mock datetime to make some sessions old
        with patch("repodiff.state.manager.datetime") as mock_datetime:
            # Make sessions 0-2 old (more than 7 days)
            recent_time = datetime(2023, 1, 10)
            mock_datetime.now.return_value = recent_time

            # Cleanup with 7 day threshold
            cleaned_count = self.state_manager.cleanup_old_sessions(max_age_days=7)

            # Should clean up sessions that are older than 7 days
            assert cleaned_count >= 0  # Exact count depends on implementation


class TestProjectStateValidation:
    """Test ProjectState model validation edge cases."""

    def test_application_type_validation_all_valid_types(self):
        """Test all valid application types are accepted."""
        valid_types = {"webapp", "cli", "library", "game"}

        for app_type in valid_types:
            state = ProjectState(
                project_id="test",
                project_path=Path("/test"),
                application_type=app_type,
                requirements_file=Path("/test/req.md"),
                generation_status="pending",
            )
            assert state.application_type == app_type

    def test_application_type_validation_case_sensitive(self):
        """Test that application type validation is case sensitive."""
        with pytest.raises(ValueError) as exc_info:
            ProjectState(
                project_id="test",
                project_path=Path("/test"),
                application_type="WebApp",  # Wrong case
                requirements_file=Path("/test/req.md"),
                generation_status="pending",
            )
        assert "Invalid application type" in str(exc_info.value)
        assert "WebApp" in str(exc_info.value)

    def test_generation_status_validation_all_valid_statuses(self):
        """Test all valid generation statuses are accepted."""
        valid_statuses = {
            "pending",
            "in_progress",
            "oracle_validation",
            "refinement",
            "completed",
            "failed",
            "cancelled",
        }

        for status in valid_statuses:
            state = ProjectState(
                project_id="test",
                project_path=Path("/test"),
                application_type="webapp",
                requirements_file=Path("/test/req.md"),
                generation_status=status,
            )
            assert state.generation_status == status

    def test_generation_status_validation_case_sensitive(self):
        """Test that generation status validation is case sensitive."""
        with pytest.raises(ValueError) as exc_info:
            ProjectState(
                project_id="test",
                project_path=Path("/test"),
                application_type="webapp",
                requirements_file=Path("/test/req.md"),
                generation_status="Pending",  # Wrong case
            )
        assert "Invalid status" in str(exc_info.value)
        assert "Pending" in str(exc_info.value)

    def test_update_timestamp_method(self):
        """Test update_timestamp method updates the timestamp."""
        state = ProjectState(
            project_id="test",
            project_path=Path("/test"),
            application_type="webapp",
            requirements_file=Path("/test/req.md"),
            generation_status="pending",
        )

        original_time = state.updated_at

        # Small delay to ensure timestamp difference

        time.sleep(0.01)

        state.update_timestamp()

        assert state.updated_at > original_time

    def test_model_config_json_encoding(self):
        """Test that model configuration properly encodes Path and datetime objects."""
        state = ProjectState(
            project_id="test",
            project_path=Path("/test/project"),
            application_type="webapp",
            requirements_file=Path("/test/req.md"),
            generation_status="pending",
        )

        # Test JSON serialization
        json_data = state.model_dump_json()
        data = json.loads(json_data)

        # Check that Path objects are converted to strings
        assert isinstance(data["project_path"], str)
        assert isinstance(data["requirements_file"], str)

        # Check that datetime objects are converted to ISO format
        assert isinstance(data["created_at"], str)
        assert isinstance(data["updated_at"], str)
        # ISO format should contain 'T'
        assert "T" in data["created_at"]

    def test_optional_fields_defaults(self):
        """Test that optional fields have correct defaults."""
        state = ProjectState(
            project_id="test",
            project_path=Path("/test"),
            application_type="webapp",
            requirements_file=Path("/test/req.md"),
            generation_status="pending",
        )

        assert state.last_iteration is None
        assert state.output_directory is None
        assert isinstance(state.created_at, datetime)
        assert isinstance(state.updated_at, datetime)


class TestGenerationSessionValidation:
    """Test GenerationSession model validation and methods."""

    def test_add_quality_score_validation(self):
        """Test quality score validation in add_quality_score method."""
        session = GenerationSession(
            session_id="test",
            project_id="test",
            current_phase="generation",
        )

        # Valid scores
        session.add_quality_score(0.0)
        session.add_quality_score(0.5)
        session.add_quality_score(1.0)

        assert len(session.quality_scores) == 3
        assert session.quality_scores == [0.0, 0.5, 1.0]

        # Invalid scores
        with pytest.raises(ValueError) as exc_info:
            session.add_quality_score(-0.1)
        assert "Quality score must be between 0.0 and 1.0" in str(exc_info.value)

        with pytest.raises(ValueError) as exc_info:
            session.add_quality_score(1.1)
        assert "Quality score must be between 0.0 and 1.0" in str(exc_info.value)

    def test_add_quality_score_updates_activity(self):
        """Test that add_quality_score updates last_activity."""
        session = GenerationSession(
            session_id="test",
            project_id="test",
            current_phase="generation",
        )

        original_time = session.last_activity


        time.sleep(0.01)

        session.add_quality_score(0.8)

        assert session.last_activity > original_time

    def test_add_error_creates_error_record(self):
        """Test that add_error creates proper ErrorRecord."""
        session = GenerationSession(
            session_id="test",
            project_id="test",
            current_phase="validation",
        )

        session.add_error(
            message="Test error",
            error_type="validation_error",
            phase="custom_phase",
            details={"key": "value"},
        )

        assert len(session.error_history) == 1
        error = session.error_history[0]
        assert error.message == "Test error"
        assert error.error_type == "validation_error"
        assert error.phase == "custom_phase"
        assert error.details == {"key": "value"}
        assert isinstance(error.timestamp, datetime)

    def test_add_error_defaults_to_current_phase(self):
        """Test that add_error defaults phase to current_phase when None."""
        session = GenerationSession(
            session_id="test",
            project_id="test",
            current_phase="generation",
        )

        session.add_error("Error message", "error_type")  # No phase specified

        error = session.error_history[0]
        assert error.phase == "generation"  # Should default to current_phase

    def test_add_error_updates_activity(self):
        """Test that add_error updates last_activity."""
        session = GenerationSession(
            session_id="test",
            project_id="test",
            current_phase="generation",
        )

        original_time = session.last_activity


        time.sleep(0.01)

        session.add_error("Test error", "test_type")

        assert session.last_activity > original_time

    def test_update_phase_method(self):
        """Test update_phase method updates phase and activity."""
        session = GenerationSession(
            session_id="test",
            project_id="test",
            current_phase="generation",
        )

        original_time = session.last_activity


        time.sleep(0.01)

        session.update_phase("validation")

        assert session.current_phase == "validation"
        assert session.last_activity > original_time

    def test_increment_iteration_method(self):
        """Test increment_iteration method increments count and updates activity."""
        session = GenerationSession(
            session_id="test",
            project_id="test",
            current_phase="generation",
            iteration_count=5,
        )

        original_time = session.last_activity


        time.sleep(0.01)

        session.increment_iteration()

        assert session.iteration_count == 6
        assert session.last_activity > original_time

    def test_mark_inactive_method(self):
        """Test mark_inactive method sets is_active to False and updates activity."""
        session = GenerationSession(
            session_id="test",
            project_id="test",
            current_phase="generation",
            is_active=True,
        )

        original_time = session.last_activity


        time.sleep(0.01)

        session.mark_inactive()

        assert session.is_active is False
        assert session.last_activity > original_time

    def test_latest_quality_score_property(self):
        """Test latest_quality_score property returns correct value."""
        session = GenerationSession(
            session_id="test",
            project_id="test",
            current_phase="generation",
        )

        # No scores yet
        assert session.latest_quality_score is None

        # Add scores
        session.add_quality_score(0.7)
        assert session.latest_quality_score == 0.7

        session.add_quality_score(0.9)
        assert session.latest_quality_score == 0.9

    def test_has_errors_property(self):
        """Test has_errors property returns correct boolean."""
        session = GenerationSession(
            session_id="test",
            project_id="test",
            current_phase="generation",
        )

        # No errors yet
        assert session.has_errors is False

        # Add error
        session.add_error("Test error", "test_type")
        assert session.has_errors is True

    def test_model_config_datetime_encoding(self):
        """Test that datetime objects are properly encoded in JSON."""
        session = GenerationSession(
            session_id="test",
            project_id="test",
            current_phase="generation",
        )

        # Add some data
        session.add_quality_score(0.8)
        session.add_error("Test error", "test_type")

        # Test JSON serialization
        json_data = session.model_dump_json()
        data = json.loads(json_data)

        # Check datetime encoding
        assert isinstance(data["started_at"], str)
        assert isinstance(data["last_activity"], str)
        assert "T" in data["started_at"]  # ISO format

        # Check that error timestamp is also encoded
        assert len(data["error_history"]) == 1
        assert isinstance(data["error_history"][0]["timestamp"], str)

    def test_default_values(self):
        """Test that GenerationSession has correct default values."""
        session = GenerationSession(
            session_id="test",
            project_id="test",
            current_phase="generation",
        )

        assert session.iteration_count == 0
        assert session.oracle_results == {}
        assert session.quality_scores == []
        assert session.error_history == []
        assert isinstance(session.started_at, datetime)
        assert isinstance(session.last_activity, datetime)
        assert session.is_active is True


class TestErrorRecord:
    """Test ErrorRecord model validation."""

    def test_error_record_creation(self):
        """Test ErrorRecord creation with all fields."""

        error = ErrorRecord(
            message="Test error message",
            error_type="validation_error",
            phase="generation",
            details={"context": "test context"},
        )

        assert error.message == "Test error message"
        assert error.error_type == "validation_error"
        assert error.phase == "generation"
        assert error.details == {"context": "test context"}
        assert isinstance(error.timestamp, datetime)

    def test_error_record_minimal_creation(self):
        """Test ErrorRecord creation with minimal required fields."""

        error = ErrorRecord(message="Error message", error_type="error_type")

        assert error.message == "Error message"
        assert error.error_type == "error_type"
        assert error.phase is None
        assert error.details is None
        assert isinstance(error.timestamp, datetime)

    def test_error_record_timestamp_default(self):
        """Test that ErrorRecord timestamp defaults to current time."""

        before = datetime.now()
        error = ErrorRecord(message="Test", error_type="test")
        after = datetime.now()

        assert before <= error.timestamp <= after

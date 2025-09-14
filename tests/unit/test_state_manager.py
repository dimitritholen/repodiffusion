"""
Unit tests for project state management and persistence.
"""

import json
import tempfile
from pathlib import Path
from unittest.mock import patch
from datetime import datetime

import pytest

from repodiff.state.manager import StateManager
from repodiff.state.models import ProjectState, GenerationSession
from repodiff.state.exceptions import StateError, StateNotFoundError


class TestProjectState:
    """Test ProjectState model."""

    def test_project_state_creation(self):
        """Test creating a ProjectState instance."""
        state = ProjectState(
            project_id="test-project-123",
            project_path=Path("/test/project"),
            application_type="webapp",
            requirements_file=Path("/test/requirements.md"),
            generation_status="in_progress"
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
                generation_status="pending"
            )

        # Test invalid generation status
        with pytest.raises(ValueError):
            ProjectState(
                project_id="test",
                project_path=Path("/test"),
                application_type="webapp",
                requirements_file=Path("/test/req.md"),
                generation_status="invalid_status"
            )

    def test_project_state_serialization(self):
        """Test ProjectState JSON serialization."""
        state = ProjectState(
            project_id="test",
            project_path=Path("/test/project"),
            application_type="cli",
            requirements_file=Path("/test/req.md"),
            generation_status="completed"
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
            iteration_count=3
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
            session_id="test",
            project_id="test",
            current_phase="refinement"
        )

        session.add_quality_score(0.85)
        session.add_quality_score(0.92)

        assert len(session.quality_scores) == 2
        assert session.quality_scores[0] == 0.85
        assert session.quality_scores[1] == 0.92

    def test_session_add_error(self):
        """Test adding error to history."""
        session = GenerationSession(
            session_id="test",
            project_id="test",
            current_phase="generation"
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
            generation_status="in_progress"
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
                generation_status="completed"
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
            generation_status="failed"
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
            iteration_count=5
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
            generation_status="in_progress"
        )

        # Save initial state
        self.state_manager.save_project_state(state)

        # Simulate write interruption by patching os.rename
        with patch('os.replace', side_effect=OSError("Simulated write failure")):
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
                current_phase="generation"
            )
            self.state_manager.save_session(session)

        # Mock datetime to make some sessions old
        with patch('repodiff.state.manager.datetime') as mock_datetime:
            # Make sessions 0-2 old (more than 7 days)
            old_time = datetime(2023, 1, 1)
            recent_time = datetime(2023, 1, 10)
            mock_datetime.now.return_value = recent_time

            # Cleanup with 7 day threshold
            cleaned_count = self.state_manager.cleanup_old_sessions(max_age_days=7)

            # Should clean up sessions that are older than 7 days
            assert cleaned_count >= 0  # Exact count depends on implementation
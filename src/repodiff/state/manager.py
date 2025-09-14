"""
State management and persistence implementation.

Provides local-first state management with JSON-based persistence,
atomic writes, and thread-safe operations.
"""

import json
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional

from .exceptions import StateError, StateNotFoundError, StatePersistenceError
from .models import GenerationSession, ProjectState


class StateManager:
    """
    Manages project state and session persistence.

    Provides CRUD operations for project states and generation sessions
    with atomic writes and local file-based storage.
    """

    def __init__(self, state_dir: Optional[Path] = None):
        """
        Initialize the state manager.

        Args:
            state_dir: Directory for state storage. If None, uses ~/.repodiff/state
        """
        if state_dir is None:
            home_dir = Path.home()
            state_dir = home_dir / ".repodiff" / "state"

        self.state_dir = Path(state_dir)
        self.projects_dir = self.state_dir / "projects"
        self.sessions_dir = self.state_dir / "sessions"

        # Create directories if they don't exist
        self._ensure_directories()

    def _ensure_directories(self) -> None:
        """Ensure all required directories exist."""
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.projects_dir.mkdir(exist_ok=True)
        self.sessions_dir.mkdir(exist_ok=True)

    def _atomic_write(self, file_path: Path, data: str) -> None:
        """
        Write data to file atomically.

        Uses a temporary file and atomic rename to prevent corruption
        in case of interruption during write.
        """
        try:
            # Write to temporary file first
            with tempfile.NamedTemporaryFile(
                mode='w',
                suffix='.tmp',
                dir=file_path.parent,
                delete=False,
                encoding='utf-8'
            ) as tmp_file:
                tmp_file.write(data)
                tmp_path = Path(tmp_file.name)

            # Atomic rename (replace on Windows)
            tmp_path.replace(file_path)

        except OSError as e:
            # Clean up temporary file if it exists
            try:
                if 'tmp_path' in locals():
                    tmp_path.unlink(missing_ok=True)
            except OSError:
                pass
            raise StatePersistenceError(
                f"Failed to write state file {file_path}: {e}"
            ) from e

    def save_project_state(self, state: ProjectState) -> None:
        """
        Save project state to persistent storage.

        Args:
            state: ProjectState to save

        Raises:
            StatePersistenceError: If save operation fails
        """
        # Update timestamp
        state.update_timestamp()

        state_file = self.projects_dir / f"{state.project_id}.json"

        try:
            # Serialize to JSON with proper encoding
            json_data = state.model_dump_json(indent=2)
            self._atomic_write(state_file, json_data)

        except Exception as e:
            raise StatePersistenceError(f"Failed to save project state: {e}") from e

    def load_project_state(self, project_id: str) -> ProjectState:
        """
        Load project state from persistent storage.

        Args:
            project_id: ID of project to load

        Returns:
            ProjectState instance

        Raises:
            StateNotFoundError: If project state not found
            StateValidationError: If state data is invalid
        """
        state_file = self.projects_dir / f"{project_id}.json"

        if not state_file.exists():
            raise StateNotFoundError(f"Project state not found: {project_id}")

        try:
            with state_file.open('r', encoding='utf-8') as f:
                data = json.load(f)
            return ProjectState.model_validate(data)

        except (OSError, json.JSONDecodeError) as e:
            raise StateError(f"Failed to load project state {project_id}: {e}") from e

    def list_projects(self) -> List[ProjectState]:
        """
        List all stored project states.

        Returns:
            List of ProjectState instances, sorted by updated_at descending
        """
        projects = []

        try:
            for state_file in self.projects_dir.glob("*.json"):
                project_id = state_file.stem
                try:
                    project_state = self.load_project_state(project_id)
                    projects.append(project_state)
                except StateError:
                    # Skip corrupted state files
                    continue

            # Sort by most recently updated first
            projects.sort(key=lambda p: p.updated_at, reverse=True)
            return projects

        except OSError as e:
            raise StateError(f"Failed to list projects: {e}") from e

    def delete_project_state(self, project_id: str) -> None:
        """
        Delete project state from persistent storage.

        Args:
            project_id: ID of project to delete

        Raises:
            StateNotFoundError: If project state not found
        """
        state_file = self.projects_dir / f"{project_id}.json"

        if not state_file.exists():
            raise StateNotFoundError(f"Project state not found: {project_id}")

        try:
            state_file.unlink()
        except OSError as e:
            raise StatePersistenceError(f"Failed to delete project state: {e}") from e

    def save_session(self, session: GenerationSession) -> None:
        """
        Save generation session to persistent storage.

        Args:
            session: GenerationSession to save

        Raises:
            StatePersistenceError: If save operation fails
        """
        session_file = self.sessions_dir / f"{session.session_id}.json"

        try:
            json_data = session.model_dump_json(indent=2)
            self._atomic_write(session_file, json_data)

        except Exception as e:
            raise StatePersistenceError(f"Failed to save session: {e}") from e

    def load_session(self, session_id: str) -> GenerationSession:
        """
        Load generation session from persistent storage.

        Args:
            session_id: ID of session to load

        Returns:
            GenerationSession instance

        Raises:
            StateNotFoundError: If session not found
        """
        session_file = self.sessions_dir / f"{session_id}.json"

        if not session_file.exists():
            raise StateNotFoundError(f"Session not found: {session_id}")

        try:
            with session_file.open('r', encoding='utf-8') as f:
                data = json.load(f)
            return GenerationSession.model_validate(data)

        except (OSError, json.JSONDecodeError) as e:
            raise StateError(f"Failed to load session {session_id}: {e}") from e

    def list_sessions(
        self, project_id: Optional[str] = None
    ) -> List[GenerationSession]:
        """
        List generation sessions, optionally filtered by project.

        Args:
            project_id: Optional project ID to filter by

        Returns:
            List of GenerationSession instances
        """
        sessions = []

        try:
            for session_file in self.sessions_dir.glob("*.json"):
                session_id = session_file.stem
                try:
                    session = self.load_session(session_id)
                    if project_id is None or session.project_id == project_id:
                        sessions.append(session)
                except StateError:
                    # Skip corrupted session files
                    continue

            # Sort by most recent activity first
            sessions.sort(key=lambda s: s.last_activity, reverse=True)
            return sessions

        except OSError as e:
            raise StateError(f"Failed to list sessions: {e}") from e

    def delete_session(self, session_id: str) -> None:
        """
        Delete generation session from persistent storage.

        Args:
            session_id: ID of session to delete

        Raises:
            StateNotFoundError: If session not found
        """
        session_file = self.sessions_dir / f"{session_id}.json"

        if not session_file.exists():
            raise StateNotFoundError(f"Session not found: {session_id}")

        try:
            session_file.unlink()
        except OSError as e:
            raise StatePersistenceError(f"Failed to delete session: {e}") from e

    def cleanup_old_sessions(self, max_age_days: int = 30) -> int:
        """
        Clean up old inactive sessions.

        Args:
            max_age_days: Maximum age in days for inactive sessions

        Returns:
            Number of sessions cleaned up
        """
        if max_age_days <= 0:
            raise ValueError("max_age_days must be positive")

        cutoff_time = datetime.now() - timedelta(days=max_age_days)
        cleaned_count = 0

        try:
            sessions = self.list_sessions()
            for session in sessions:
                # Delete inactive sessions older than cutoff
                if not session.is_active and session.last_activity < cutoff_time:
                    try:
                        self.delete_session(session.session_id)
                        cleaned_count += 1
                    except StateError:
                        # Continue cleaning even if individual deletes fail
                        continue

            return cleaned_count

        except StateError as e:
            raise StateError(f"Failed to cleanup old sessions: {e}") from e

    def get_project_sessions(self, project_id: str) -> List[GenerationSession]:
        """
        Get all sessions for a specific project.

        Args:
            project_id: ID of project to get sessions for

        Returns:
            List of GenerationSession instances for the project
        """
        return self.list_sessions(project_id=project_id)


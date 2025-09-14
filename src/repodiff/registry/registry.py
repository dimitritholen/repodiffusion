"""
Application type registry implementation.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Set

from .exceptions import (
    ApplicationTypeAlreadyRegisteredError,
    ApplicationTypeNotFoundError,
    InvalidApplicationTypeError,
)


class ApplicationStatus(Enum):
    """Status of application type availability."""

    AVAILABLE = "available"
    PLANNED = "planned"
    EXPERIMENTAL = "experimental"
    DEPRECATED = "deprecated"
    FUTURE = "future"


@dataclass
class ApplicationTypeInfo:
    """Information about an application type."""

    name: str
    display_name: str
    description: str
    status: ApplicationStatus
    features: List[str]
    keywords: List[str]
    supported_languages: Optional[List[str]] = None
    plugin_class: Optional[str] = None

    def __post_init__(self) -> None:
        """Validate application type info after initialization."""
        if not self.name:
            raise InvalidApplicationTypeError("")

        if not self.name.isalnum() and "_" not in self.name:
            raise InvalidApplicationTypeError("")

        if not self.display_name:
            self.display_name = self.name.title()

        if not self.description:
            raise InvalidApplicationTypeError("")

        if self.supported_languages is None:
            self.supported_languages = []

        # Normalize keywords to lowercase
        self.keywords = [keyword.lower() for keyword in self.keywords]


class ApplicationTypeRegistry:
    """Registry for managing application types."""

    def __init__(self) -> None:
        """Initialize the registry with built-in application types."""
        self._types: Dict[str, ApplicationTypeInfo] = {}
        self._initialize_builtin_types()

    def _initialize_builtin_types(self) -> None:
        """Initialize registry with built-in application types."""
        builtin_types = [
            ApplicationTypeInfo(
                name="webapp",
                display_name="Web Application",
                description="React + TypeScript frontend with FastAPI + Python backend",
                status=ApplicationStatus.PLANNED,
                features=[
                    "React frontend with responsive design",
                    "REST API backend",
                    "SQLite database with SQLAlchemy",
                    "User authentication and authorization",
                    "CRUD operations",
                    "Docker deployment configuration",
                    "Frontend routing and state management",
                ],
                keywords=[
                    "web",
                    "website",
                    "frontend",
                    "backend",
                    "api",
                    "rest",
                    "http",
                    "database",
                    "authentication",
                    "responsive",
                    "browser",
                    "server",
                ],
                supported_languages=["TypeScript", "Python"],
                plugin_class="repodiff.plugins.webapp.WebAppPlugin",
            ),
            ApplicationTypeInfo(
                name="cli",
                display_name="CLI Application",
                description="Click/Typer-based command-line applications",
                status=ApplicationStatus.PLANNED,
                features=[
                    "Click/Typer command structure",
                    "Argument parsing and validation",
                    "Configuration file handling (YAML, TOML, JSON)",
                    "Logging and error handling",
                    "Cross-platform compatibility",
                    "Help documentation generation",
                    "Shell completion support",
                ],
                keywords=[
                    "command",
                    "terminal",
                    "cli",
                    "script",
                    "console",
                    "shell",
                    "arguments",
                    "flags",
                    "configuration",
                    "executable",
                    "cross-platform",
                ],
                supported_languages=["Python"],
                plugin_class="repodiff.plugins.cli.CLIPlugin",
            ),
            ApplicationTypeInfo(
                name="library",
                display_name="Library/Package",
                description="Standard library project structure with documentation",
                status=ApplicationStatus.PLANNED,
                features=[
                    "Standard library project structure",
                    "Package setup and distribution",
                    "API documentation generation",
                    "Example code and usage documentation",
                    "Version management and release automation",
                    "Unit testing framework",
                    "CI/CD integration",
                ],
                keywords=[
                    "library",
                    "package",
                    "sdk",
                    "api",
                    "module",
                    "framework",
                    "reusable",
                    "import",
                    "distribution",
                    "versioning",
                    "documentation",
                ],
                supported_languages=["Python", "TypeScript", "JavaScript"],
                plugin_class="repodiff.plugins.library.LibraryPlugin",
            ),
            ApplicationTypeInfo(
                name="game",
                display_name="Game Application",
                description="Pygame/Phaser-based game development framework",
                status=ApplicationStatus.FUTURE,
                features=[
                    "Game loop and basic systems",
                    "Asset management and loading",
                    "Input handling and controls",
                    "Game state management",
                    "2D graphics rendering",
                    "Sound and music integration",
                    "Level/scene management",
                ],
                keywords=[
                    "game",
                    "player",
                    "graphics",
                    "animation",
                    "gameplay",
                    "levels",
                    "score",
                    "2d",
                    "3d",
                    "assets",
                    "input",
                ],
                supported_languages=["Python", "JavaScript"],
                plugin_class="repodiff.plugins.game.GamePlugin",
            ),
        ]

        for app_type in builtin_types:
            self._types[app_type.name] = app_type

    def register(self, app_type: ApplicationTypeInfo) -> None:
        """
        Register a new application type.

        Args:
            app_type: Application type information

        Raises:
            ApplicationTypeAlreadyRegisteredError: If type already exists
            InvalidApplicationTypeError: If type info is invalid
        """
        if app_type.name in self._types:
            raise ApplicationTypeAlreadyRegisteredError("")

        self._types[app_type.name] = app_type

    def unregister(self, name: str) -> None:
        """
        Unregister an application type.

        Args:
            name: Application type name to unregister

        Raises:
            ApplicationTypeNotFoundError: If type is not found
        """
        if name not in self._types:
            raise ApplicationTypeNotFoundError("")

        del self._types[name]

    def get(self, name: str) -> ApplicationTypeInfo:
        """
        Get application type information.

        Args:
            name: Application type name

        Returns:
            Application type information

        Raises:
            ApplicationTypeNotFoundError: If type is not found
        """
        if name not in self._types:
            raise ApplicationTypeNotFoundError("")

        return self._types[name]

    def list_all(self) -> List[ApplicationTypeInfo]:
        """
        List all registered application types.

        Returns:
            List of all application type information, sorted by name
        """
        return sorted(self._types.values(), key=lambda x: x.name)

    def list_by_status(self, status: ApplicationStatus) -> List[ApplicationTypeInfo]:
        """
        List application types by status.

        Args:
            status: Status to filter by

        Returns:
            List of application types with the specified status
        """
        return [
            app_type for app_type in self._types.values() if app_type.status == status
        ]

    def get_available_types(self) -> List[str]:
        """
        Get names of all available application types.

        Returns:
            List of available application type names
        """
        return [
            app_type.name
            for app_type in self._types.values()
            if app_type.status == ApplicationStatus.AVAILABLE
        ]

    def get_all_type_names(self) -> List[str]:
        """
        Get names of all registered application types.

        Returns:
            List of all application type names, sorted
        """
        return sorted(self._types.keys())

    def is_valid_type(self, name: str) -> bool:
        """
        Check if an application type is valid/registered.

        Args:
            name: Application type name to check

        Returns:
            True if the type is registered, False otherwise
        """
        return name in self._types

    def search_by_keyword(self, keyword: str) -> List[ApplicationTypeInfo]:
        """
        Search application types by keyword.

        Args:
            keyword: Keyword to search for

        Returns:
            List of application types matching the keyword
        """
        keyword = keyword.lower()
        results = []

        for app_type in self._types.values():
            # Search in keywords
            if (
                keyword in app_type.keywords
                or keyword in app_type.description.lower()
                or any(keyword in feature.lower() for feature in app_type.features)
            ):
                results.append(app_type)

        return results

    def get_supported_languages(self) -> Set[str]:
        """
        Get all supported programming languages across all application types.

        Returns:
            Set of supported programming languages
        """
        languages: Set[str] = set()
        for app_type in self._types.values():
            if app_type.supported_languages:
                languages.update(app_type.supported_languages)
        return languages


# Global registry instance
_registry: Optional[ApplicationTypeRegistry] = None


def get_registry() -> ApplicationTypeRegistry:
    """Get the global application type registry instance."""
    global _registry
    if _registry is None:
        _registry = ApplicationTypeRegistry()
    return _registry

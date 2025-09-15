"""
Tests for application type registry.
"""

import pytest

from repodiff.registry import (
    ApplicationStatus,
    ApplicationTypeAlreadyRegisteredError,
    ApplicationTypeInfo,
    ApplicationTypeNotFoundError,
    ApplicationTypeRegistry,
    InvalidApplicationTypeError,
)
from repodiff.registry.registry import get_registry


class TestApplicationTypeInfo:
    """Test cases for ApplicationTypeInfo."""

    def test_create_valid_application_type_info(self):
        """Test creating valid application type info."""
        app_info = ApplicationTypeInfo(
            name="test_app",
            display_name="Test Application",
            description="A test application type",
            status=ApplicationStatus.AVAILABLE,
            features=["feature1", "feature2"],
            keywords=["test", "example"],
        )

        assert app_info.name == "test_app"
        assert app_info.display_name == "Test Application"
        assert app_info.description == "A test application type"
        assert app_info.status == ApplicationStatus.AVAILABLE
        assert app_info.features == ["feature1", "feature2"]
        assert app_info.keywords == ["test", "example"]
        assert app_info.supported_languages == []

    def test_auto_generate_display_name(self):
        """Test auto-generation of display name from name."""
        app_info = ApplicationTypeInfo(
            name="webapp",
            display_name="",
            description="Web application",
            status=ApplicationStatus.AVAILABLE,
            features=[],
            keywords=[],
        )

        assert app_info.display_name == "Webapp"

    def test_normalize_keywords_to_lowercase(self):
        """Test that keywords are normalized to lowercase."""
        app_info = ApplicationTypeInfo(
            name="test_app",
            display_name="Test App",
            description="Test application",
            status=ApplicationStatus.AVAILABLE,
            features=[],
            keywords=["TEST", "Example", "KEYWORD"],
        )

        assert app_info.keywords == ["test", "example", "keyword"]

    def test_invalid_empty_name(self):
        """Test that empty name raises InvalidApplicationTypeError."""
        with pytest.raises(InvalidApplicationTypeError, match="name cannot be empty"):
            ApplicationTypeInfo(
                name="",
                display_name="Test",
                description="Test application",
                status=ApplicationStatus.AVAILABLE,
                features=[],
                keywords=[],
            )

    def test_invalid_name_with_special_chars(self):
        """Test that name with invalid characters raises error."""
        with pytest.raises(
            InvalidApplicationTypeError, match="must contain only alphanumeric"
        ):
            ApplicationTypeInfo(
                name="test-app",
                display_name="Test",
                description="Test application",
                status=ApplicationStatus.AVAILABLE,
                features=[],
                keywords=[],
            )

    def test_invalid_empty_description(self):
        """Test that empty description raises InvalidApplicationTypeError."""
        with pytest.raises(
            InvalidApplicationTypeError, match="description cannot be empty"
        ):
            ApplicationTypeInfo(
                name="test_app",
                display_name="Test App",
                description="",
                status=ApplicationStatus.AVAILABLE,
                features=[],
                keywords=[],
            )


class TestApplicationTypeRegistry:
    """Test cases for ApplicationTypeRegistry."""

    def setup_method(self):
        """Set up test fixtures."""
        self.registry = ApplicationTypeRegistry()

    def test_registry_initializes_with_builtin_types(self):
        """Test that registry initializes with built-in application types."""
        all_types = self.registry.list_all()
        type_names = [t.name for t in all_types]

        assert "webapp" in type_names
        assert "cli" in type_names
        assert "library" in type_names
        assert "game" in type_names
        assert len(all_types) == 4

    def test_get_existing_application_type(self):
        """Test getting existing application type info."""
        webapp = self.registry.get("webapp")

        assert webapp.name == "webapp"
        assert webapp.display_name == "Web Application"
        assert "React" in webapp.description
        assert webapp.status == ApplicationStatus.PLANNED
        assert "web" in webapp.keywords

    def test_get_nonexistent_application_type_raises_error(self):
        """Test that getting non-existent type raises ApplicationTypeNotFoundError."""
        with pytest.raises(
            ApplicationTypeNotFoundError, match=r"nonexistent.*not found"
        ):
            self.registry.get("nonexistent")

    def test_register_new_application_type(self):
        """Test registering a new application type."""
        new_type = ApplicationTypeInfo(
            name="custom_app",
            display_name="Custom Application",
            description="Custom application type",
            status=ApplicationStatus.EXPERIMENTAL,
            features=["custom feature"],
            keywords=["custom"],
        )

        self.registry.register(new_type)

        # Should be able to retrieve it
        retrieved = self.registry.get("custom_app")
        assert retrieved.name == "custom_app"
        assert retrieved.display_name == "Custom Application"

    def test_register_duplicate_type_raises_error(self):
        """Test that registering duplicate type raises error."""
        with pytest.raises(
            ApplicationTypeAlreadyRegisteredError, match="already registered"
        ):
            duplicate = ApplicationTypeInfo(
                name="webapp",
                display_name="Duplicate",
                description="Duplicate type",
                status=ApplicationStatus.AVAILABLE,
                features=[],
                keywords=[],
            )
            self.registry.register(duplicate)

    def test_unregister_existing_type(self):
        """Test unregistering an existing application type."""
        # First register a custom type
        custom_type = ApplicationTypeInfo(
            name="temp_app",
            display_name="Temporary",
            description="Temporary type",
            status=ApplicationStatus.EXPERIMENTAL,
            features=[],
            keywords=[],
        )
        self.registry.register(custom_type)

        # Verify it exists
        assert self.registry.is_valid_type("temp_app")

        # Unregister it
        self.registry.unregister("temp_app")

        # Should no longer exist
        assert not self.registry.is_valid_type("temp_app")

    def test_unregister_nonexistent_type_raises_error(self):
        """Test that unregistering non-existent type raises error."""
        with pytest.raises(
            ApplicationTypeNotFoundError, match=r"nonexistent.*not found"
        ):
            self.registry.unregister("nonexistent")

    def test_list_all_returns_sorted_list(self):
        """Test that list_all returns sorted list of all types."""
        all_types = self.registry.list_all()
        type_names = [t.name for t in all_types]

        assert type_names == sorted(type_names)
        assert len(type_names) >= 4  # At least the built-in types

    def test_list_by_status(self):
        """Test listing application types by status."""
        planned_types = self.registry.list_by_status(ApplicationStatus.PLANNED)
        future_types = self.registry.list_by_status(ApplicationStatus.FUTURE)

        # Check that we get expected types
        planned_names = [t.name for t in planned_types]
        future_names = [t.name for t in future_types]

        assert "webapp" in planned_names
        assert "cli" in planned_names
        assert "library" in planned_names
        assert "game" in future_names

    def test_get_available_types_empty_initially(self):
        """Test that get_available_types returns empty list initially."""
        available = self.registry.get_available_types()
        assert available == []

    def test_get_all_type_names(self):
        """Test getting all type names."""
        names = self.registry.get_all_type_names()

        assert "webapp" in names
        assert "cli" in names
        assert "library" in names
        assert "game" in names
        assert names == sorted(names)

    def test_is_valid_type(self):
        """Test checking if type is valid."""
        assert self.registry.is_valid_type("webapp")
        assert self.registry.is_valid_type("cli")
        assert not self.registry.is_valid_type("nonexistent")

    def test_search_by_keyword(self):
        """Test searching application types by keyword."""
        # Search for web-related types
        web_results = self.registry.search_by_keyword("web")
        web_names = [r.name for r in web_results]
        assert "webapp" in web_names

        # Search for command-line related types
        cli_results = self.registry.search_by_keyword("command")
        cli_names = [r.name for r in cli_results]
        assert "cli" in cli_names

        # Search for library-related types
        lib_results = self.registry.search_by_keyword("library")
        lib_names = [r.name for r in lib_results]
        assert "library" in lib_names

    def test_search_by_keyword_case_insensitive(self):
        """Test that keyword search is case-insensitive."""
        results1 = self.registry.search_by_keyword("WEB")
        results2 = self.registry.search_by_keyword("web")
        results3 = self.registry.search_by_keyword("Web")

        # All should return the same results
        names1 = [r.name for r in results1]
        names2 = [r.name for r in results2]
        names3 = [r.name for r in results3]

        assert names1 == names2 == names3
        assert "webapp" in names1

    def test_get_supported_languages(self):
        """Test getting all supported programming languages."""
        languages = self.registry.get_supported_languages()

        assert "Python" in languages
        assert "TypeScript" in languages
        assert isinstance(languages, set)

    def test_webapp_type_has_expected_properties(self):
        """Test that webapp type has expected properties."""
        webapp = self.registry.get("webapp")

        assert webapp.name == "webapp"
        assert webapp.display_name == "Web Application"
        assert "React" in webapp.description
        assert "FastAPI" in webapp.description
        assert webapp.status == ApplicationStatus.PLANNED
        assert "TypeScript" in webapp.supported_languages
        assert "Python" in webapp.supported_languages
        assert "web" in webapp.keywords
        assert "api" in webapp.keywords
        assert len(webapp.features) > 0

    def test_cli_type_has_expected_properties(self):
        """Test that CLI type has expected properties."""
        cli = self.registry.get("cli")

        assert cli.name == "cli"
        assert cli.display_name == "CLI Application"
        assert "Click" in cli.description or "Typer" in cli.description
        assert cli.status == ApplicationStatus.PLANNED
        assert "Python" in cli.supported_languages
        assert "command" in cli.keywords
        assert "cli" in cli.keywords

    def test_library_type_has_expected_properties(self):
        """Test that library type has expected properties."""
        library = self.registry.get("library")

        assert library.name == "library"
        assert library.display_name == "Library/Package"
        assert "library" in library.description.lower()
        assert library.status == ApplicationStatus.PLANNED
        assert "library" in library.keywords
        assert "package" in library.keywords

    def test_game_type_has_expected_properties(self):
        """Test that game type has expected properties."""
        game = self.registry.get("game")

        assert game.name == "game"
        assert game.display_name == "Game Application"
        assert "game" in game.description.lower()
        assert game.status == ApplicationStatus.FUTURE
        assert "game" in game.keywords
        assert "player" in game.keywords


class TestGlobalRegistry:
    """Test cases for global registry instance."""

    def test_get_registry_returns_singleton(self):
        """Test that get_registry returns the same instance."""

        registry1 = get_registry()
        registry2 = get_registry()

        assert registry1 is registry2

    def test_global_registry_has_builtin_types(self):
        """Test that global registry has built-in types."""

        registry = get_registry()
        all_types = registry.list_all()

        assert len(all_types) >= 4
        assert any(t.name == "webapp" for t in all_types)
        assert any(t.name == "cli" for t in all_types)

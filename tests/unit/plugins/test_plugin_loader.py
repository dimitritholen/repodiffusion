"""
Tests for plugin loader functionality.

Tests the PluginLoader class for loading and instantiating plugins,
including error handling and interface validation.
"""

from unittest.mock import MagicMock, patch

import pytest

from repodiff.core import ApplicationPlugin
from repodiff.plugins.discovery import PluginInfo
from repodiff.plugins.exceptions import PluginInterfaceError, PluginLoadError
from repodiff.plugins.loader import PluginLoader


# Test plugin classes for testing
class ValidTestPlugin(ApplicationPlugin):
    """Valid plugin implementation for testing."""

    @property
    def name(self) -> str:
        return "test_plugin"

    def detect_requirements(self, prd_text: str) -> bool:
        return "test" in prd_text.lower()

    def generate_scaffold(self, requirements):
        # Mock implementation
        pass

    def define_oracles(self, project):
        return []

    def get_quality_gates(self):
        return []


class AbstractTestPlugin(ApplicationPlugin):
    """Abstract plugin (missing implementations) for testing."""

    @property
    def name(self) -> str:
        return "abstract_plugin"

    # Missing required method implementations


class NotAPlugin:
    """Class that doesn't inherit from ApplicationPlugin."""

    def __init__(self):
        self.name = "not_a_plugin"


class TestPluginLoader:
    """Test PluginLoader class functionality."""

    def setup_method(self):
        """Set up test fixtures."""
        self.loader = PluginLoader()

    def test_initialization(self):
        """Test PluginLoader initialization."""
        stats = self.loader.get_load_stats()
        assert stats["successful_loads"] == 0
        assert stats["failed_loads"] == 0
        assert stats["interface_violations"] == 0
        assert stats["total_attempts"] == 0

    def test_clear_load_stats(self):
        """Test clearing load statistics."""
        # Add some stats to test clearing
        self.loader._load_stats["successful_loads"] = 5
        self.loader._load_stats["failed_loads"] = 2

        self.loader.clear_load_stats()

        stats = self.loader.get_load_stats()
        assert stats["successful_loads"] == 0
        assert stats["failed_loads"] == 0
        assert stats["interface_violations"] == 0

    @patch("importlib.import_module")
    def test_import_plugin_class_success(self, mock_import):
        """Test successful plugin class import."""
        # Mock module with plugin class
        mock_module = MagicMock()
        mock_module.TestPlugin = ValidTestPlugin
        mock_import.return_value = mock_module

        plugin_class = self.loader.import_plugin_class("test.module.TestPlugin")

        assert plugin_class == ValidTestPlugin
        mock_import.assert_called_once_with("test.module")

    def test_import_plugin_class_invalid_format(self):
        """Test import with invalid class path format."""
        with pytest.raises(PluginLoadError, match="Invalid class path format"):
            self.loader.import_plugin_class("InvalidFormat")

    @patch("importlib.import_module")
    def test_import_plugin_class_module_not_found(self, mock_import):
        """Test import with non-existent module."""
        mock_import.side_effect = ImportError("No module named 'nonexistent'")

        with pytest.raises(PluginLoadError, match="Failed to import module"):
            self.loader.import_plugin_class("nonexistent.module.Plugin")

    @patch("importlib.import_module")
    def test_import_plugin_class_class_not_found(self, mock_import):
        """Test import with non-existent class."""
        mock_module = MagicMock()
        del mock_module.NonExistentClass  # Ensure class doesn't exist
        mock_import.return_value = mock_module

        with pytest.raises(PluginLoadError, match="Class 'NonExistentClass' not found"):
            self.loader.import_plugin_class("test.module.NonExistentClass")

    @patch("importlib.import_module")
    def test_import_plugin_class_not_a_class(self, mock_import):
        """Test import when target is not a class."""
        mock_module = MagicMock()
        mock_module.NotAClass = "this is a string, not a class"
        mock_import.return_value = mock_module

        with pytest.raises(PluginLoadError, match="'NotAClass' is not a class"):
            self.loader.import_plugin_class("test.module.NotAClass")

    def test_instantiate_plugin_success(self):
        """Test successful plugin instantiation."""
        plugin = self.loader.instantiate_plugin(ValidTestPlugin)

        assert isinstance(plugin, ValidTestPlugin)
        assert isinstance(plugin, ApplicationPlugin)
        assert plugin.name == "test_plugin"

    def test_instantiate_plugin_not_application_plugin(self):
        """Test instantiation of class that doesn't inherit from ApplicationPlugin."""
        with pytest.raises(
            PluginLoadError, match="is not an ApplicationPlugin instance"
        ):
            self.loader.instantiate_plugin(NotAPlugin)

    def test_validate_plugin_class_valid(self):
        """Test validation of valid plugin class."""
        # Should not raise any exception
        self.loader._validate_plugin_class(ValidTestPlugin, "test.ValidTestPlugin")

        # Stats should not show interface violations
        stats = self.loader.get_load_stats()
        assert stats["interface_violations"] == 0

    def test_validate_plugin_class_not_subclass(self):
        """Test validation of class that doesn't inherit from ApplicationPlugin."""
        with pytest.raises(
            PluginInterfaceError, match="does not inherit from ApplicationPlugin"
        ):
            self.loader._validate_plugin_class(NotAPlugin, "test.NotAPlugin")

        stats = self.loader.get_load_stats()
        assert stats["interface_violations"] == 1

    def test_validate_plugin_class_abstract(self):
        """Test validation of abstract plugin class."""
        with pytest.raises(PluginInterfaceError, match="is abstract, missing methods"):
            self.loader._validate_plugin_class(
                AbstractTestPlugin, "test.AbstractTestPlugin"
            )

        stats = self.loader.get_load_stats()
        assert stats["interface_violations"] == 1

    @patch.object(PluginLoader, "import_plugin_class")
    @patch.object(PluginLoader, "instantiate_plugin")
    def test_load_plugin_success(self, mock_instantiate, mock_import):
        """Test successful plugin loading."""
        # Setup mocks
        mock_import.return_value = ValidTestPlugin
        mock_plugin = ValidTestPlugin()
        mock_instantiate.return_value = mock_plugin

        plugin_info = PluginInfo(
            app_type="test_plugin",
            plugin_class_path="test.module.ValidTestPlugin",
            source_type="registry",
        )

        result = self.loader.load_plugin(plugin_info)

        assert result == mock_plugin
        mock_import.assert_called_once_with("test.module.ValidTestPlugin")
        mock_instantiate.assert_called_once_with(ValidTestPlugin)

        stats = self.loader.get_load_stats()
        assert stats["successful_loads"] == 1
        assert stats["failed_loads"] == 0

    @patch.object(PluginLoader, "import_plugin_class")
    def test_load_plugin_import_error(self, mock_import):
        """Test plugin loading with import error."""
        mock_import.side_effect = PluginLoadError("Import failed")

        plugin_info = PluginInfo(
            app_type="test_plugin",
            plugin_class_path="test.module.FailingPlugin",
            source_type="registry",
        )

        with pytest.raises(PluginLoadError, match="Import failed"):
            self.loader.load_plugin(plugin_info)

        stats = self.loader.get_load_stats()
        assert stats["successful_loads"] == 0
        assert stats["failed_loads"] == 1

    @patch.object(PluginLoader, "import_plugin_class")
    @patch.object(PluginLoader, "instantiate_plugin")
    def test_load_plugin_name_mismatch_warning(self, mock_instantiate, mock_import):
        """Test plugin loading with name mismatch (should warn but succeed)."""
        mock_import.return_value = ValidTestPlugin
        mock_plugin = ValidTestPlugin()
        mock_instantiate.return_value = mock_plugin

        # Plugin info expects different name than plugin provides
        plugin_info = PluginInfo(
            app_type="different_name",  # Doesn't match plugin's actual name
            plugin_class_path="test.module.ValidTestPlugin",
            source_type="registry",
        )

        with patch("repodiff.plugins.loader.logger") as mock_logger:
            result = self.loader.load_plugin(plugin_info)

            # Should still succeed but log warning
            assert result == mock_plugin
            mock_logger.warning.assert_called_once()

        stats = self.loader.get_load_stats()
        assert stats["successful_loads"] == 1

    @patch.object(PluginLoader, "import_plugin_class")
    def test_load_plugin_unexpected_error(self, mock_import):
        """Test plugin loading with unexpected error."""
        mock_import.side_effect = RuntimeError("Unexpected error")

        plugin_info = PluginInfo(
            app_type="test_plugin",
            plugin_class_path="test.module.FailingPlugin",
            source_type="registry",
        )

        with pytest.raises(PluginLoadError, match="Unexpected error loading plugin"):
            self.loader.load_plugin(plugin_info)

        stats = self.loader.get_load_stats()
        assert stats["failed_loads"] == 1

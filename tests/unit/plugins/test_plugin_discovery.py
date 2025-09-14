"""
Tests for plugin discovery functionality.

Tests the PluginDiscovery class and PluginInfo dataclass,
covering registry-based, directory-based, and package-based discovery.
"""

import importlib
import tempfile
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from repodiff.plugins.discovery import PluginDiscovery, PluginInfo
from repodiff.plugins.exceptions import PluginDiscoveryError
from repodiff.registry.registry import ApplicationTypeRegistry, ApplicationTypeInfo, ApplicationStatus


class TestPluginInfo:
    """Test PluginInfo dataclass validation and functionality."""

    def test_plugin_info_creation(self):
        """Test successful PluginInfo creation with valid data."""
        info = PluginInfo(
            app_type="webapp",
            plugin_class_path="repodiff.plugins.webapp.WebAppPlugin",
            source_type="registry"
        )

        assert info.app_type == "webapp"
        assert info.plugin_class_path == "repodiff.plugins.webapp.WebAppPlugin"
        assert info.source_type == "registry"
        assert info.file_path is None
        assert info.module_name is None
        assert info.discovered_from is None

    def test_plugin_info_with_optional_fields(self):
        """Test PluginInfo creation with all fields populated."""
        file_path = Path("/path/to/plugin.py")
        info = PluginInfo(
            app_type="cli",
            plugin_class_path="my.package.CLIPlugin",
            source_type="directory",
            file_path=file_path,
            module_name="my.package",
            discovered_from="/path/to"
        )

        assert info.app_type == "cli"
        assert info.plugin_class_path == "my.package.CLIPlugin"
        assert info.source_type == "directory"
        assert info.file_path == file_path
        assert info.module_name == "my.package"
        assert info.discovered_from == "/path/to"

    def test_plugin_info_empty_app_type_raises_error(self):
        """Test that empty app_type raises ValueError."""
        with pytest.raises(ValueError, match="app_type cannot be empty"):
            PluginInfo(
                app_type="",
                plugin_class_path="test.Plugin",
                source_type="registry"
            )

    def test_plugin_info_empty_class_path_raises_error(self):
        """Test that empty plugin_class_path raises ValueError."""
        with pytest.raises(ValueError, match="plugin_class_path cannot be empty"):
            PluginInfo(
                app_type="webapp",
                plugin_class_path="",
                source_type="registry"
            )

    def test_plugin_info_invalid_source_type_raises_error(self):
        """Test that invalid source_type raises ValueError."""
        with pytest.raises(ValueError, match="Invalid source_type: invalid"):
            PluginInfo(
                app_type="webapp",
                plugin_class_path="test.Plugin",
                source_type="invalid"
            )


class TestPluginDiscovery:
    """Test PluginDiscovery class functionality."""

    def setup_method(self):
        """Set up test fixtures."""
        self.discovery = PluginDiscovery()

    def test_initialization(self):
        """Test PluginDiscovery initialization."""
        assert len(self.discovery._discovered_plugins) == 0
        stats = self.discovery.get_discovery_stats()
        assert stats["registry_discoveries"] == 0
        assert stats["directory_discoveries"] == 0
        assert stats["package_discoveries"] == 0
        assert stats["discovery_errors"] == 0
        assert stats["total_discovered"] == 0

    def test_clear_discovery_cache(self):
        """Test clearing discovery cache."""
        # Add something to cache to test clearing
        self.discovery._discovered_plugins.add("test.Plugin")
        self.discovery._discovery_stats["registry_discoveries"] = 1

        self.discovery.clear_discovery_cache()

        assert len(self.discovery._discovered_plugins) == 0
        stats = self.discovery.get_discovery_stats()
        assert stats["registry_discoveries"] == 0
        assert stats["total_discovered"] == 0

    def test_discover_from_registry_success(self):
        """Test successful registry-based plugin discovery."""
        # Create mock registry with plugin entries
        mock_registry = Mock(spec=ApplicationTypeRegistry)

        mock_app_type = Mock()
        mock_app_type.name = "webapp"
        mock_app_type.plugin_class = "repodiff.plugins.webapp.WebAppPlugin"

        mock_registry.list_all.return_value = [mock_app_type]

        # Discover plugins
        plugins = self.discovery.discover_from_registry(mock_registry)

        # Verify results
        assert len(plugins) == 1
        plugin = plugins[0]
        assert plugin.app_type == "webapp"
        assert plugin.plugin_class_path == "repodiff.plugins.webapp.WebAppPlugin"
        assert plugin.source_type == "registry"
        assert plugin.discovered_from == "registry"

        # Verify statistics
        stats = self.discovery.get_discovery_stats()
        assert stats["registry_discoveries"] == 1
        assert stats["total_discovered"] == 1

    def test_discover_from_registry_no_plugins(self):
        """Test registry discovery with no plugin entries."""
        mock_registry = Mock(spec=ApplicationTypeRegistry)

        # Create app type without plugin_class
        mock_app_type = Mock()
        mock_app_type.name = "webapp"
        mock_app_type.plugin_class = None

        mock_registry.list_all.return_value = [mock_app_type]

        plugins = self.discovery.discover_from_registry(mock_registry)

        assert len(plugins) == 0
        stats = self.discovery.get_discovery_stats()
        assert stats["registry_discoveries"] == 0

    def test_discover_from_registry_duplicate_prevention(self):
        """Test that duplicate plugins are not discovered twice."""
        mock_registry = Mock(spec=ApplicationTypeRegistry)

        mock_app_type = Mock()
        mock_app_type.name = "webapp"
        mock_app_type.plugin_class = "repodiff.plugins.webapp.WebAppPlugin"

        mock_registry.list_all.return_value = [mock_app_type]

        # Discover twice
        plugins1 = self.discovery.discover_from_registry(mock_registry)
        plugins2 = self.discovery.discover_from_registry(mock_registry)

        # First discovery should find the plugin
        assert len(plugins1) == 1
        # Second discovery should not find duplicates
        assert len(plugins2) == 0

        stats = self.discovery.get_discovery_stats()
        assert stats["total_discovered"] == 1

    def test_discover_from_registry_error_handling(self):
        """Test registry discovery error handling."""
        mock_registry = Mock(spec=ApplicationTypeRegistry)
        mock_registry.list_all.side_effect = Exception("Registry access failed")

        with pytest.raises(PluginDiscoveryError, match="Failed to discover plugins from registry"):
            self.discovery.discover_from_registry(mock_registry)

    def test_discover_from_directories_nonexistent_directory(self):
        """Test directory discovery with non-existent directories."""
        nonexistent_dir = Path("/nonexistent/directory")

        plugins = self.discovery.discover_from_directories([nonexistent_dir])

        # Should return empty list, not fail
        assert len(plugins) == 0

    def test_discover_from_directories_empty_directory(self):
        """Test directory discovery with empty directory."""
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)

            plugins = self.discovery.discover_from_directories([temp_path])

            assert len(plugins) == 0

    def test_discover_from_packages_missing_package(self):
        """Test package discovery with non-existent package."""
        plugins = self.discovery.discover_from_packages(["nonexistent_package"])

        # Should return empty list, not fail
        assert len(plugins) == 0

    @patch('importlib.import_module')
    def test_discover_from_packages_success(self, mock_import):
        """Test successful package discovery."""
        # Mock package with __path__ attribute
        mock_package = Mock()
        mock_package.__path__ = ["/fake/package/path"]
        mock_import.return_value = mock_package

        # Mock the directory scanning to return no plugins
        with patch.object(self.discovery, '_scan_directory', return_value=[]):
            plugins = self.discovery.discover_from_packages(["fake_package"])

        assert len(plugins) == 0  # No plugins in mocked directory
        mock_import.assert_called_once_with("fake_package")

    def test_file_path_to_module_name(self):
        """Test file path to module name conversion."""
        # Test valid Python file
        py_file = Path("test_plugin.py")
        module_name = self.discovery._file_path_to_module_name(py_file)
        assert module_name == "test_plugin"

        # Test non-Python file
        txt_file = Path("readme.txt")
        module_name = self.discovery._file_path_to_module_name(txt_file)
        assert module_name is None

    def test_discovery_stats_tracking(self):
        """Test that discovery statistics are properly tracked."""
        initial_stats = self.discovery.get_discovery_stats()
        assert all(value == 0 for value in initial_stats.values())

        # Test error tracking
        self.discovery._discovery_stats["discovery_errors"] += 1
        stats = self.discovery.get_discovery_stats()
        assert stats["discovery_errors"] == 1

        # Test discovery tracking
        self.discovery._discovered_plugins.add("test.plugin")
        stats = self.discovery.get_discovery_stats()
        assert stats["total_discovered"] == 1
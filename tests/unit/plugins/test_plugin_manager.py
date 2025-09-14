"""
Tests for the main plugin manager functionality.

Tests the PluginManager class integration with discovery, loading,
validation, and caching components.
"""

from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from repodiff.core import ApplicationPlugin
from repodiff.plugins.discovery import PluginInfo
from repodiff.plugins.exceptions import (
    PluginLoadError,
    PluginManagerError,
    PluginNotFoundError,
)
from repodiff.plugins.manager import PluginManager
from repodiff.registry.registry import (
    ApplicationTypeRegistry,
)


class MockPlugin(ApplicationPlugin):
    """Mock plugin for testing."""

    def __init__(self, name: str = "mock_plugin"):
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    def detect_requirements(self, prd_text: str) -> bool:
        return "mock" in prd_text.lower()

    def generate_scaffold(self, requirements):
        return Mock()  # Mock ProjectStructure

    def define_oracles(self, project):
        return [Mock()]  # Mock Oracle list

    def get_quality_gates(self):
        return [Mock()]  # Mock QualityGate list


class TestPluginManager:
    """Test PluginManager class functionality."""

    def setup_method(self):
        """Set up test fixtures."""
        # Create mock registry
        self.mock_registry = Mock(spec=ApplicationTypeRegistry)

        # Initialize plugin manager
        self.manager = PluginManager(
            registry=self.mock_registry,
            cache_size=5,
            auto_validate=False,  # Disable auto-validation for simpler tests
        )

    def test_initialization(self):
        """Test PluginManager initialization."""
        assert self.manager.registry is self.mock_registry
        assert self.manager.auto_validate is False

        # Check components are initialized
        assert self.manager.discovery is not None
        assert self.manager.loader is not None
        assert self.manager.validator is not None
        assert self.manager.cache is not None
        assert self.manager.cache.max_size == 5

        # Check initial state
        assert len(self.manager._discovered_plugins) == 0
        assert len(self.manager._loaded_plugins) == 0
        assert len(self.manager._failed_plugins) == 0

        # Check initial stats
        stats = self.manager.get_manager_stats()
        assert stats["discoveries_performed"] == 0
        assert stats["plugins_loaded"] == 0
        assert stats["plugins_failed"] == 0
        assert stats["discovered_count"] == 0
        assert stats["loaded_count"] == 0

    def test_discover_plugins_success(self):
        """Test successful plugin discovery."""
        # Mock registry discovery
        mock_plugin_info = PluginInfo(
            app_type="webapp",
            plugin_class_path="test.WebAppPlugin",
            source_type="registry",
        )

        with patch.object(
            self.manager.discovery, "discover_from_registry"
        ) as mock_discover:
            mock_discover.return_value = [mock_plugin_info]

            count = self.manager.discover_plugins()

            assert count == 1
            assert "webapp" in self.manager._discovered_plugins
            assert self.manager._discovered_plugins["webapp"] == mock_plugin_info

            stats = self.manager.get_manager_stats()
            assert stats["discoveries_performed"] == 1
            assert stats["discovered_count"] == 1

    def test_discover_plugins_with_directories(self):
        """Test plugin discovery with directories."""
        directories = [Path("/test/plugins")]

        registry_plugin = PluginInfo(
            app_type="webapp",
            plugin_class_path="registry.WebAppPlugin",
            source_type="registry",
        )

        directory_plugin = PluginInfo(
            app_type="cli",
            plugin_class_path="directory.CLIPlugin",
            source_type="directory",
        )

        with patch.object(
            self.manager.discovery, "discover_from_registry"
        ) as mock_registry, patch.object(
            self.manager.discovery, "discover_from_directories"
        ) as mock_directories:

            mock_registry.return_value = [registry_plugin]
            mock_directories.return_value = [directory_plugin]

            count = self.manager.discover_plugins(directories)

            assert count == 2
            assert "webapp" in self.manager._discovered_plugins
            assert "cli" in self.manager._discovered_plugins

            mock_directories.assert_called_once_with(directories)

    def test_discover_plugins_registry_failure_graceful(self):
        """Test discovery continues gracefully when registry fails."""
        with patch.object(
            self.manager.discovery, "discover_from_registry"
        ) as mock_discover:
            mock_discover.side_effect = Exception("Registry access failed")

            # Should not raise exception, but log warning
            count = self.manager.discover_plugins()

            assert count == 0
            assert len(self.manager._discovered_plugins) == 0

    def test_get_plugin_from_cache(self):
        """Test getting plugin from cache."""
        plugin = MockPlugin("cached_plugin")
        self.manager.cache.cache_plugin("test", plugin)

        result = self.manager.get_plugin("test")

        assert result is plugin

        stats = self.manager.get_manager_stats()
        assert stats["cache_hits"] == 1
        assert stats["cache_misses"] == 0

    def test_get_plugin_load_success(self):
        """Test successful plugin loading."""
        # Setup discovery
        plugin_info = PluginInfo(
            app_type="test", plugin_class_path="test.MockPlugin", source_type="registry"
        )
        self.manager._discovered_plugins["test"] = plugin_info

        # Mock loader
        mock_plugin = MockPlugin("test")
        with patch.object(self.manager.loader, "load_plugin") as mock_load:
            mock_load.return_value = mock_plugin

            result = self.manager.get_plugin("test")

            assert result is mock_plugin
            assert "test" in self.manager._loaded_plugins
            assert self.manager.cache.is_cached("test")

            mock_load.assert_called_once_with(plugin_info)

            stats = self.manager.get_manager_stats()
            assert stats["plugins_loaded"] == 1
            assert stats["cache_misses"] == 1

    def test_get_plugin_not_discovered_auto_discover(self):
        """Test auto-discovery when plugin not found."""
        plugin_info = PluginInfo(
            app_type="auto_discovered",
            plugin_class_path="test.AutoPlugin",
            source_type="registry",
        )
        mock_plugin = MockPlugin("auto_discovered")

        with patch.object(
            self.manager.discovery, "discover_from_registry"
        ) as mock_discover, patch.object(
            self.manager.loader, "load_plugin"
        ) as mock_load:

            mock_discover.return_value = [plugin_info]
            mock_load.return_value = mock_plugin

            result = self.manager.get_plugin("auto_discovered")

            assert result is mock_plugin
            mock_discover.assert_called_once()

    def test_get_plugin_not_found(self):
        """Test getting non-existent plugin."""
        # Setup some discovered plugins for available list
        self.manager._discovered_plugins["webapp"] = PluginInfo(
            app_type="webapp", plugin_class_path="test.WebApp", source_type="registry"
        )

        with pytest.raises(PluginNotFoundError) as exc_info:
            self.manager.get_plugin("nonexistent")

        assert "Plugin 'nonexistent' not found" in str(exc_info.value)
        assert "webapp" in str(exc_info.value)  # Should list available plugins

    def test_get_plugin_load_failure(self):
        """Test plugin loading failure."""
        plugin_info = PluginInfo(
            app_type="failing",
            plugin_class_path="test.FailingPlugin",
            source_type="registry",
        )
        self.manager._discovered_plugins["failing"] = plugin_info


        with patch.object(self.manager.loader, "load_plugin") as mock_load:
            mock_load.side_effect = PluginLoadError(
                "Load failed", plugin_class_path="test.FailingPlugin"
            )

            with pytest.raises(PluginManagerError) as exc_info:
                self.manager.get_plugin("failing")

            assert "Failed to load plugin 'failing'" in str(exc_info.value)
            assert "failing" in self.manager._failed_plugins

            stats = self.manager.get_manager_stats()
            assert stats["plugins_failed"] == 1

    def test_get_plugin_previously_failed(self):
        """Test getting plugin that previously failed."""
        self.manager._failed_plugins.add("previously_failed")

        with pytest.raises(PluginNotFoundError) as exc_info:
            self.manager.get_plugin("previously_failed")

        assert "previously failed to load" in str(exc_info.value)

    def test_get_plugin_with_auto_validation(self):
        """Test plugin loading with auto-validation enabled."""
        manager_with_validation = PluginManager(
            registry=self.mock_registry, auto_validate=True
        )

        plugin_info = PluginInfo(
            app_type="validated",
            plugin_class_path="test.ValidatedPlugin",
            source_type="registry",
        )
        manager_with_validation._discovered_plugins["validated"] = plugin_info

        mock_plugin = MockPlugin("validated")
        mock_validation_result = Mock()
        mock_validation_result.is_valid = True
        mock_validation_result.errors = []

        with patch.object(
            manager_with_validation.loader, "load_plugin"
        ) as mock_load, patch.object(
            manager_with_validation.validator, "validate_comprehensive"
        ) as mock_validate:

            mock_load.return_value = mock_plugin
            mock_validate.return_value = mock_validation_result

            result = manager_with_validation.get_plugin("validated")

            assert result is mock_plugin
            mock_validate.assert_called_once_with(mock_plugin, "validated")

    def test_list_methods(self):
        """Test plugin listing methods."""
        # Setup test data
        self.manager._discovered_plugins["discovered"] = Mock()
        self.manager._loaded_plugins.add("loaded")
        self.manager._failed_plugins.add("failed")

        assert self.manager.list_available_plugins() == ["discovered"]
        assert self.manager.list_loaded_plugins() == ["loaded"]
        assert self.manager.list_failed_plugins() == ["failed"]

    def test_validate_plugin(self):
        """Test explicit plugin validation."""
        plugin = MockPlugin("test_validate")
        self.manager.cache.cache_plugin("test_validate", plugin)

        mock_validation_result = Mock()
        mock_validation_result.is_valid = True

        with patch.object(
            self.manager.validator, "validate_comprehensive"
        ) as mock_validate:
            mock_validate.return_value = mock_validation_result

            result = self.manager.validate_plugin("test_validate")

            assert result is mock_validation_result
            assert "test_validate" in self.manager._validation_results
            mock_validate.assert_called_once_with(plugin, "test_validate")

    def test_get_validation_result(self):
        """Test getting cached validation result."""
        mock_result = Mock()
        self.manager._validation_results["test"] = mock_result

        result = self.manager.get_validation_result("test")
        assert result is mock_result

        result = self.manager.get_validation_result("nonexistent")
        assert result is None

    def test_reload_plugin(self):
        """Test plugin reloading."""
        # Setup initial state
        plugin = MockPlugin("reload_test")
        self.manager.cache.cache_plugin("reload_test", plugin)
        self.manager._loaded_plugins.add("reload_test")
        self.manager._validation_results["reload_test"] = Mock()

        plugin_info = PluginInfo(
            app_type="reload_test",
            plugin_class_path="test.ReloadPlugin",
            source_type="registry",
        )
        self.manager._discovered_plugins["reload_test"] = plugin_info

        new_plugin = MockPlugin("reload_test_new")

        with patch.object(self.manager.loader, "load_plugin") as mock_load:
            mock_load.return_value = new_plugin

            result = self.manager.reload_plugin("reload_test")

            assert result is True
            # Should clear cache and state, then reload
            assert (
                not self.manager.cache.is_cached("reload_test")
                or self.manager.cache.get_cached_plugin("reload_test") is new_plugin
            )

    def test_health_check(self):
        """Test plugin system health check."""
        # Setup test state
        plugin_info = PluginInfo(
            app_type="webapp", plugin_class_path="test.WebApp", source_type="registry"
        )
        self.manager._discovered_plugins["webapp"] = plugin_info
        self.manager._loaded_plugins.add("webapp")

        # Create a proper validation result mock
        validation_result = Mock()
        validation_result.is_valid = True
        validation_result.interface_compliance = True
        validation_result.functionality_test = True
        validation_result.metadata_consistency = True
        validation_result.errors = []
        validation_result.warnings = []
        self.manager._validation_results["webapp"] = validation_result

        health = self.manager.health_check()

        assert health["status"] == "healthy"
        assert health["discovered_plugins"] == 1
        assert health["loaded_plugins"] == 1
        assert health["failed_plugins"] == 0
        assert "manager_stats" in health
        assert "component_stats" in health
        assert "plugins" in health

        # Check plugin-specific health
        webapp_health = health["plugins"]["webapp"]
        assert webapp_health["discovered"] is True
        assert webapp_health["loaded"] is True
        assert webapp_health["failed"] is False
        assert webapp_health["validated"] is True

    def test_health_check_degraded_with_failures(self):
        """Test health check with failed plugins."""
        self.manager._failed_plugins.add("failing_plugin")

        health = self.manager.health_check()

        assert health["status"] == "degraded"
        assert "issues" in health
        assert "Failed plugins" in health["issues"][0]

    def test_health_check_exception_handling(self):
        """Test health check handles exceptions gracefully."""
        # Force an exception by patching a method that's called in health_check
        with patch.object(
            self.manager.cache,
            "get_cache_size",
            side_effect=Exception("Health check error"),
        ):
            health = self.manager.health_check()

            assert health["status"] == "unhealthy"
            assert "error" in health

    def test_clear_cache(self):
        """Test clearing all caches and state."""
        # Setup state
        self.manager._loaded_plugins.add("test")
        self.manager._failed_plugins.add("failed")
        self.manager._validation_results["test"] = Mock()
        self.manager._stats["plugins_loaded"] = 5

        self.manager.clear_cache()

        assert len(self.manager._loaded_plugins) == 0
        assert len(self.manager._failed_plugins) == 0
        assert len(self.manager._validation_results) == 0
        assert self.manager._stats["plugins_loaded"] == 0

    def test_shutdown(self):
        """Test plugin manager shutdown."""
        # Setup state
        self.manager._discovered_plugins["test"] = Mock()
        self.manager._loaded_plugins.add("test")

        self.manager.shutdown()

        # Should clear everything
        assert len(self.manager._discovered_plugins) == 0
        assert len(self.manager._loaded_plugins) == 0

    def test_manager_stats_comprehensive(self):
        """Test comprehensive manager statistics."""
        # Setup various states
        self.manager._discovered_plugins["webapp"] = Mock()
        self.manager._loaded_plugins.add("webapp")
        self.manager._failed_plugins.add("failed")
        self.manager._validation_results["webapp"] = Mock()
        self.manager._stats["discoveries_performed"] = 2
        self.manager._stats["plugins_loaded"] = 3
        self.manager.cache.cache_plugin("webapp", MockPlugin())

        stats = self.manager.get_manager_stats()

        assert stats["discoveries_performed"] == 2
        assert stats["plugins_loaded"] == 3
        assert stats["discovered_count"] == 1
        assert stats["loaded_count"] == 1
        assert stats["failed_count"] == 1
        assert stats["cached_count"] == 1
        assert stats["validated_count"] == 1

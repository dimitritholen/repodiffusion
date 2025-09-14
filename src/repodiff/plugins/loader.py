"""
Plugin loading and instantiation system.

This module provides safe loading of ApplicationPlugin implementations
from class paths, with proper error handling and instance management.
"""

import importlib
import inspect
import logging
from typing import Any, Dict, Optional, Type

from repodiff.core import ApplicationPlugin

from .discovery import PluginInfo
from .exceptions import PluginLoadError, PluginInterfaceError

logger = logging.getLogger(__name__)


class PluginLoader:
    """
    Loads and instantiates plugin classes safely.

    Provides robust plugin loading with comprehensive error handling,
    interface validation, and proper resource management.
    """

    def __init__(self) -> None:
        """Initialize plugin loader."""
        self._load_stats = {
            "successful_loads": 0,
            "failed_loads": 0,
            "interface_violations": 0
        }

    def load_plugin(self, plugin_info: PluginInfo) -> ApplicationPlugin:
        """
        Import module and instantiate plugin class.

        Args:
            plugin_info: Information about plugin to load

        Returns:
            Instantiated plugin instance

        Raises:
            PluginLoadError: If loading fails
            PluginInterfaceError: If plugin doesn't implement interface
        """
        try:
            logger.info(f"Loading plugin: {plugin_info.app_type} from {plugin_info.plugin_class_path}")

            # Import plugin class
            plugin_class = self.import_plugin_class(plugin_info.plugin_class_path)

            # Validate interface compliance before instantiation
            self._validate_plugin_class(plugin_class, plugin_info.plugin_class_path)

            # Instantiate plugin
            plugin_instance = self.instantiate_plugin(plugin_class)

            # Verify the plugin name matches expected app_type
            if hasattr(plugin_instance, 'name'):
                actual_name = plugin_instance.name
                if actual_name != plugin_info.app_type:
                    logger.warning(
                        f"Plugin name mismatch: expected '{plugin_info.app_type}', "
                        f"got '{actual_name}'"
                    )

            self._load_stats["successful_loads"] += 1
            logger.info(f"Successfully loaded plugin: {plugin_info.app_type}")
            return plugin_instance

        except (PluginLoadError, PluginInterfaceError):
            self._load_stats["failed_loads"] += 1
            raise
        except Exception as e:
            self._load_stats["failed_loads"] += 1
            logger.error(f"Unexpected error loading plugin {plugin_info.app_type}: {e}")
            raise PluginLoadError(
                f"Unexpected error loading plugin {plugin_info.app_type}",
                plugin_class_path=plugin_info.plugin_class_path,
                original_error=e
            ) from e

    def import_plugin_class(self, class_path: str) -> Type[ApplicationPlugin]:
        """
        Import plugin class from module path.

        Args:
            class_path: Full class path (e.g., 'module.submodule.ClassName')

        Returns:
            Imported plugin class

        Raises:
            PluginLoadError: If import fails
        """
        try:
            # Split module path and class name
            if '.' not in class_path:
                raise PluginLoadError(
                    f"Invalid class path format: {class_path}",
                    plugin_class_path=class_path
                )

            module_path, class_name = class_path.rsplit('.', 1)

            # Import module
            logger.debug(f"Importing module: {module_path}")
            module = importlib.import_module(module_path)

            # Get class from module
            if not hasattr(module, class_name):
                raise PluginLoadError(
                    f"Class '{class_name}' not found in module '{module_path}'",
                    plugin_class_path=class_path,
                    module_name=module_path
                )

            plugin_class = getattr(module, class_name)

            # Verify it's a class
            if not inspect.isclass(plugin_class):
                raise PluginLoadError(
                    f"'{class_name}' is not a class",
                    plugin_class_path=class_path
                )

            logger.debug(f"Successfully imported class: {class_path}")
            return plugin_class

        except ImportError as e:
            logger.error(f"Failed to import module {module_path}: {e}")
            raise PluginLoadError(
                f"Failed to import module '{module_path}': {e}",
                plugin_class_path=class_path,
                module_name=module_path,
                original_error=e
            ) from e
        except PluginLoadError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error importing {class_path}: {e}")
            raise PluginLoadError(
                f"Unexpected error importing class {class_path}",
                plugin_class_path=class_path,
                original_error=e
            ) from e

    def instantiate_plugin(self, plugin_class: Type[ApplicationPlugin]) -> ApplicationPlugin:
        """
        Create plugin instance with error handling.

        Args:
            plugin_class: Plugin class to instantiate

        Returns:
            Plugin instance

        Raises:
            PluginLoadError: If instantiation fails
        """
        try:
            logger.debug(f"Instantiating plugin class: {plugin_class.__name__}")

            # Try to instantiate with no arguments first
            plugin_instance = plugin_class()

            # Verify it's an ApplicationPlugin instance
            if not isinstance(plugin_instance, ApplicationPlugin):
                raise PluginLoadError(
                    f"Plugin {plugin_class.__name__} is not an ApplicationPlugin instance",
                    plugin_class_path=f"{plugin_class.__module__}.{plugin_class.__name__}"
                )

            logger.debug(f"Successfully instantiated plugin: {plugin_class.__name__}")
            return plugin_instance

        except Exception as e:
            logger.error(f"Failed to instantiate plugin {plugin_class.__name__}: {e}")
            raise PluginLoadError(
                f"Failed to instantiate plugin {plugin_class.__name__}: {e}",
                plugin_class_path=f"{plugin_class.__module__}.{plugin_class.__name__}",
                original_error=e
            ) from e

    def _validate_plugin_class(self, plugin_class: Type[Any], class_path: str) -> None:
        """
        Validate plugin class implements ApplicationPlugin interface.

        Args:
            plugin_class: Class to validate
            class_path: Full class path for error reporting

        Raises:
            PluginInterfaceError: If interface validation fails
        """
        # Check if it's a subclass of ApplicationPlugin
        if not issubclass(plugin_class, ApplicationPlugin):
            self._load_stats["interface_violations"] += 1
            raise PluginInterfaceError(
                f"Plugin class {plugin_class.__name__} does not inherit from ApplicationPlugin",
                plugin_class_path=class_path
            )

        # Check if it's not abstract (all abstract methods implemented)
        if inspect.isabstract(plugin_class):
            # Get missing abstract methods
            missing_methods = []
            for name, method in inspect.getmembers(plugin_class, predicate=inspect.isfunction):
                if getattr(method, '__isabstractmethod__', False):
                    missing_methods.append(name)

            self._load_stats["interface_violations"] += 1
            raise PluginInterfaceError(
                f"Plugin class {plugin_class.__name__} is abstract, missing methods: {missing_methods}",
                plugin_class_path=class_path,
                missing_methods=missing_methods
            )

        logger.debug(f"Plugin class {plugin_class.__name__} passed interface validation")

    def get_load_stats(self) -> Dict[str, int]:
        """Get plugin loading statistics."""
        return {
            **self._load_stats,
            "total_attempts": self._load_stats["successful_loads"] + self._load_stats["failed_loads"]
        }

    def clear_load_stats(self) -> None:
        """Clear loading statistics."""
        self._load_stats = {
            "successful_loads": 0,
            "failed_loads": 0,
            "interface_violations": 0
        }
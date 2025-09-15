"""
Plugin loading and instantiation system.

This module provides safe loading of ApplicationPlugin implementations
from class paths, with proper error handling and instance management.
"""

import importlib
import inspect
import logging
from typing import Any, Dict, Type

from repodiff.core import ApplicationPlugin

from .discovery import PluginInfo
from .exceptions import PluginInterfaceError, PluginLoadError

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
            "interface_violations": 0,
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
            logger.info(
                f"Load: {plugin_info.app_type} from {plugin_info.plugin_class_path}"
            )

            # Import plugin class
            plugin_class = self.import_plugin_class(plugin_info.plugin_class_path)

            # Validate interface compliance before instantiation
            self._validate_plugin_class(plugin_class, plugin_info.plugin_class_path)

            # Instantiate plugin
            plugin_instance = self.instantiate_plugin(plugin_class)

            # Verify the plugin name matches expected app_type
            if hasattr(plugin_instance, "name"):
                actual_name = plugin_instance.name
                if actual_name != plugin_info.app_type:
                    logger.warning(
                        f"Plugin name mismatch: expected '{plugin_info.app_type}', "
                        f"got '{actual_name}'"
                    )

        except (PluginLoadError, PluginInterfaceError):
            self._load_stats["failed_loads"] += 1
            raise
        except Exception as e:
            self._load_stats["failed_loads"] += 1
            logger.exception(f"Unexpected error loading plugin {plugin_info.app_type}")
            raise PluginLoadError(
                "",
                plugin_class_path=plugin_info.plugin_class_path,
                original_error=e,
            ) from e
        else:
            self._load_stats["successful_loads"] += 1
            logger.info(f"Successfully loaded plugin: {plugin_info.app_type}")
            return plugin_instance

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
            if "." not in class_path:
                raise PluginLoadError(  # noqa: TRY301
                    "",
                    plugin_class_path=class_path,
                )

            module_path, class_name = class_path.rsplit(".", 1)

            # Import module
            logger.debug(f"Importing module: {module_path}")
            module = importlib.import_module(module_path)

            # Get class from module
            if not hasattr(module, class_name):
                raise PluginLoadError(  # noqa: TRY301
                    "",
                    plugin_class_path=class_path,
                    module_name=module_path,
                )

            plugin_class = getattr(module, class_name)

            # Verify it's a class
            if not inspect.isclass(plugin_class):
                raise PluginLoadError("", plugin_class_path=class_path)  # noqa: TRY301

        except ImportError as e:
            logger.exception(f"Failed to import module {module_path}")
            raise PluginLoadError(
                "",
                plugin_class_path=class_path,
                module_name=module_path,
                original_error=e,
            ) from e
        except PluginLoadError:
            raise
        except Exception as e:
            logger.exception(f"Unexpected error importing {class_path}")
            raise PluginLoadError(
                "",
                plugin_class_path=class_path,
                original_error=e,
            ) from e
        else:
            logger.debug(f"Successfully imported class: {class_path}")
            return plugin_class

    def instantiate_plugin(
        self, plugin_class: Type[ApplicationPlugin]
    ) -> ApplicationPlugin:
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
                raise PluginLoadError(  # noqa: TRY301
                    "",
                    plugin_class_path=f"{plugin_class.__module__}.{plugin_class.__name__}",
                )

        except Exception as e:
            logger.exception(f"Failed to instantiate plugin {plugin_class.__name__}")
            raise PluginLoadError(
                "",
                plugin_class_path=f"{plugin_class.__module__}.{plugin_class.__name__}",
                original_error=e,
            ) from e
        else:
            logger.debug(f"Successfully instantiated plugin: {plugin_class.__name__}")
            return plugin_instance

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
                "",
                plugin_class_path=class_path,
            )

        # Check if it's not abstract (all abstract methods implemented)
        if inspect.isabstract(plugin_class):
            # Get missing abstract methods
            missing_methods = []
            for name, method in inspect.getmembers(
                plugin_class, predicate=inspect.isfunction
            ):
                if getattr(method, "__isabstractmethod__", False):
                    missing_methods.append(name)

            self._load_stats["interface_violations"] += 1
            raise PluginInterfaceError(
                "",
                plugin_class_path=class_path,
                missing_methods=missing_methods,
            )

        logger.debug(
            f"Plugin class {plugin_class.__name__} passed interface validation"
        )

    def get_load_stats(self) -> Dict[str, int]:
        """Get plugin loading statistics."""
        return {
            **self._load_stats,
            "total_attempts": self._load_stats["successful_loads"]
            + self._load_stats["failed_loads"],
        }

    def clear_load_stats(self) -> None:
        """Clear loading statistics."""
        self._load_stats = {
            "successful_loads": 0,
            "failed_loads": 0,
            "interface_violations": 0,
        }

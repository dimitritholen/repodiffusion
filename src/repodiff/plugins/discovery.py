"""
Plugin discovery system for finding ApplicationPlugin implementations.

This module provides comprehensive plugin discovery from multiple sources:
- Registry-based discovery using plugin_class paths
- Filesystem directory scanning
- Package-based discovery
"""

import importlib
import importlib.util
import inspect
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from repodiff.core import ApplicationPlugin
from repodiff.registry.registry import ApplicationTypeRegistry

from .exceptions import PluginDiscoveryError

logger = logging.getLogger(__name__)


@dataclass
class PluginInfo:
    """
    Information about a discovered plugin.

    Contains metadata needed to load and validate plugins,
    including source location and discovery context.
    """

    app_type: str
    plugin_class_path: str
    source_type: str  # "registry", "directory", "package"
    file_path: Optional[Path] = None
    module_name: Optional[str] = None
    discovered_from: Optional[str] = None  # Directory path or package name

    def __post_init__(self) -> None:
        """Validate plugin info after initialization."""
        if not self.app_type:
            raise ValueError("app_type cannot be empty")
        if not self.plugin_class_path:
            raise ValueError("plugin_class_path cannot be empty")
        if self.source_type not in ["registry", "directory", "package"]:
            raise ValueError(f"Invalid source_type: {self.source_type}")


class PluginDiscovery:
    """
    Discovers plugins from various sources.

    Provides multiple discovery strategies to find ApplicationPlugin
    implementations in registry paths, filesystem directories,
    and installed packages.
    """

    def __init__(self) -> None:
        """Initialize plugin discovery system."""
        self._discovered_plugins: Set[str] = set()
        self._discovery_stats = {
            "registry_discoveries": 0,
            "directory_discoveries": 0,
            "package_discoveries": 0,
            "discovery_errors": 0
        }

    def discover_from_registry(
        self, registry: ApplicationTypeRegistry
    ) -> List[PluginInfo]:
        """
        Discover plugins from application type registry.

        Args:
            registry: Application type registry containing plugin_class paths

        Returns:
            List of discovered plugin information

        Raises:
            PluginDiscoveryError: If registry access fails
        """
        discovered = []

        try:
            app_types = registry.list_all()
            logger.info(f"Discovering plugins from {len(app_types)} registry entries")

            for app_type in app_types:
                if app_type.plugin_class:
                    try:
                        plugin_info = PluginInfo(
                            app_type=app_type.name,
                            plugin_class_path=app_type.plugin_class,
                            source_type="registry",
                            discovered_from="registry"
                        )

                        # Avoid duplicate discoveries
                        if plugin_info.plugin_class_path not in self._discovered_plugins:
                            discovered.append(plugin_info)
                            self._discovered_plugins.add(plugin_info.plugin_class_path)
                            self._discovery_stats["registry_discoveries"] += 1

                            logger.debug(
                                f"Discovered plugin: {app_type.name} -> {app_type.plugin_class}"
                            )

                    except Exception as e:
                        logger.warning(
                            f"Failed to process registry entry {app_type.name}: {e}"
                        )
                        self._discovery_stats["discovery_errors"] += 1

            logger.info(
                f"Registry discovery completed: {len(discovered)} plugins found"
            )
            return discovered

        except Exception as e:
            logger.error(f"Registry discovery failed: {e}")
            raise PluginDiscoveryError(
                "Failed to discover plugins from registry",
                discovery_type="registry",
                original_error=e
            ) from e

    def discover_from_directories(self, directories: List[Path]) -> List[PluginInfo]:
        """
        Discover plugins by scanning filesystem directories.

        Args:
            directories: List of directories to scan for plugins

        Returns:
            List of discovered plugin information

        Raises:
            PluginDiscoveryError: If directory scanning fails
        """
        discovered = []
        failed_paths = []

        try:
            for directory in directories:
                try:
                    plugins_in_dir = self._scan_directory(directory)
                    discovered.extend(plugins_in_dir)
                except Exception as e:
                    logger.warning(f"Failed to scan directory {directory}: {e}")
                    failed_paths.append(str(directory))
                    self._discovery_stats["discovery_errors"] += 1

            if failed_paths and not discovered:
                raise PluginDiscoveryError(
                    "All directory scans failed",
                    discovery_type="directory",
                    failed_paths=failed_paths
                )

            logger.info(
                f"Directory discovery completed: {len(discovered)} plugins found"
            )
            return discovered

        except PluginDiscoveryError:
            raise
        except Exception as e:
            logger.error(f"Directory discovery failed: {e}")
            raise PluginDiscoveryError(
                "Directory discovery failed",
                discovery_type="directory",
                failed_paths=failed_paths,
                original_error=e
            ) from e

    def discover_from_packages(self, package_names: List[str]) -> List[PluginInfo]:
        """
        Discover plugins from installed packages.

        Args:
            package_names: List of package names to search

        Returns:
            List of discovered plugin information

        Raises:
            PluginDiscoveryError: If package discovery fails
        """
        discovered = []
        failed_packages = []

        try:
            for package_name in package_names:
                try:
                    plugins_in_package = self._scan_package(package_name)
                    discovered.extend(plugins_in_package)
                except Exception as e:
                    logger.warning(f"Failed to scan package {package_name}: {e}")
                    failed_packages.append(package_name)
                    self._discovery_stats["discovery_errors"] += 1

            logger.info(
                f"Package discovery completed: {len(discovered)} plugins found"
            )
            return discovered

        except Exception as e:
            logger.error(f"Package discovery failed: {e}")
            raise PluginDiscoveryError(
                "Package discovery failed",
                discovery_type="package",
                failed_paths=failed_packages,
                original_error=e
            ) from e

    def _scan_directory(self, directory: Path) -> List[PluginInfo]:
        """Scan directory for plugin implementations."""
        discovered: List[PluginInfo] = []

        if not directory.exists():
            logger.warning(f"Directory does not exist: {directory}")
            return discovered

        if not directory.is_dir():
            logger.warning(f"Path is not a directory: {directory}")
            return discovered

        logger.debug(f"Scanning directory: {directory}")

        # Look for Python files
        for py_file in directory.rglob("*.py"):
            if py_file.name.startswith("__"):
                continue  # Skip __init__.py, __pycache__, etc.

            try:
                plugins = self._extract_plugins_from_file(py_file)
                discovered.extend(plugins)
            except Exception as e:
                logger.debug(f"Failed to scan file {py_file}: {e}")

        self._discovery_stats["directory_discoveries"] += len(discovered)
        return discovered

    def _scan_package(self, package_name: str) -> List[PluginInfo]:
        """Scan package for plugin implementations."""
        discovered = []

        try:
            # Import package to access its modules
            package = importlib.import_module(package_name)

            # Get package path
            if hasattr(package, "__path__"):
                for path in package.__path__:
                    path_obj = Path(path)
                    plugins = self._scan_directory(path_obj)
                    # Update source info for package discovery
                    for plugin in plugins:
                        plugin.source_type = "package"
                        plugin.discovered_from = package_name
                    discovered.extend(plugins)

            self._discovery_stats["package_discoveries"] += len(discovered)
            return discovered

        except ImportError as e:
            logger.debug(f"Package {package_name} not found or not importable: {e}")
            return discovered

    def _extract_plugins_from_file(self, file_path: Path) -> List[PluginInfo]:
        """Extract plugin classes from Python file."""
        discovered: List[PluginInfo] = []

        try:
            # Convert file path to module name
            # This is a simplified approach - a full implementation
            # would need more robust path-to-module conversion
            module_name = self._file_path_to_module_name(file_path)
            if not module_name:
                return discovered

            # Import module
            spec = importlib.util.spec_from_file_location(module_name, file_path)
            if not spec or not spec.loader:
                return discovered

            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # Find ApplicationPlugin subclasses
            for name, obj in inspect.getmembers(module, inspect.isclass):
                if (obj != ApplicationPlugin and
                    issubclass(obj, ApplicationPlugin) and
                    not inspect.isabstract(obj)):

                    # Try to get plugin name
                    try:
                        plugin_instance = obj()
                        app_type = plugin_instance.name
                        class_path = f"{module_name}.{name}"

                        if class_path not in self._discovered_plugins:
                            plugin_info = PluginInfo(
                                app_type=app_type,
                                plugin_class_path=class_path,
                                source_type="directory",
                                file_path=file_path,
                                module_name=module_name,
                                discovered_from=str(file_path.parent)
                            )
                            discovered.append(plugin_info)
                            self._discovered_plugins.add(class_path)

                            logger.debug(
                                f"Discovered plugin from file: {app_type} -> {class_path}"
                            )

                    except Exception as e:
                        logger.debug(f"Failed to instantiate plugin {name}: {e}")

        except Exception as e:
            logger.debug(f"Failed to extract plugins from {file_path}: {e}")

        return discovered

    def _file_path_to_module_name(self, file_path: Path) -> Optional[str]:
        """Convert file path to importable module name."""
        # Simplified implementation - in practice this would need
        # to handle package structures and sys.path correctly
        if file_path.suffix != ".py":
            return None
        return file_path.stem

    def get_discovery_stats(self) -> Dict[str, Any]:
        """Get plugin discovery statistics."""
        return {
            **self._discovery_stats,
            "total_discovered": len(self._discovered_plugins)
        }

    def clear_discovery_cache(self) -> None:
        """Clear discovery cache for fresh discovery."""
        self._discovered_plugins.clear()
        self._discovery_stats = {
            "registry_discoveries": 0,
            "directory_discoveries": 0,
            "package_discoveries": 0,
            "discovery_errors": 0
        }

"""
Main plugin manager for comprehensive plugin management.

This module provides the primary interface for plugin operations,
orchestrating discovery, loading, validation, and caching of ApplicationPlugin instances.
"""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from repodiff.core import ApplicationPlugin
from repodiff.registry.registry import ApplicationTypeRegistry

from .cache import PluginCache
from .discovery import PluginDiscovery, PluginInfo
from .exceptions import PluginManagerError, PluginNotFoundError
from .loader import PluginLoader
from .validator import PluginValidationResult, PluginValidator

logger = logging.getLogger(__name__)


class PluginManager:
    """
    Main coordinator for plugin operations.

    Provides high-level interface for plugin management, orchestrating
    discovery, loading, validation, and caching of ApplicationPlugin instances.
    """

    def __init__(
        self,
        registry: ApplicationTypeRegistry,
        cache_size: int = 50,
        auto_validate: bool = True
    ) -> None:
        """
        Initialize plugin manager with registry and configuration.

        Args:
            registry: Application type registry containing plugin metadata
            cache_size: Maximum number of plugins to cache (default: 50)
            auto_validate: Whether to automatically validate plugins on load (default: True)
        """
        self.registry = registry
        self.auto_validate = auto_validate

        # Initialize components
        self.discovery = PluginDiscovery()
        self.loader = PluginLoader()
        self.validator = PluginValidator()
        self.cache = PluginCache(max_size=cache_size)

        # Plugin management state
        self._discovered_plugins: Dict[str, PluginInfo] = {}
        self._loaded_plugins: Set[str] = set()
        self._failed_plugins: Set[str] = set()
        self._validation_results: Dict[str, PluginValidationResult] = {}

        # Manager statistics
        self._stats = {
            "discoveries_performed": 0,
            "plugins_loaded": 0,
            "plugins_failed": 0,
            "validations_performed": 0,
            "cache_hits": 0,
            "cache_misses": 0
        }

        logger.info(f"Initialized PluginManager with cache_size={cache_size}, auto_validate={auto_validate}")

    def discover_plugins(self, directories: Optional[List[Path]] = None) -> int:
        """
        Discover plugins from registry and optional directories.

        Args:
            directories: Optional list of directories to scan for plugins

        Returns:
            Number of plugins discovered

        Raises:
            PluginManagerError: If discovery fails
        """
        try:
            logger.info("Starting plugin discovery")
            discovered_count = 0

            # Clear previous discovery state
            self._discovered_plugins.clear()
            self.discovery.clear_discovery_cache()

            # Discover from registry
            try:
                registry_plugins = self.discovery.discover_from_registry(self.registry)
                for plugin_info in registry_plugins:
                    self._discovered_plugins[plugin_info.app_type] = plugin_info
                    discovered_count += 1

                logger.info(f"Discovered {len(registry_plugins)} plugins from registry")

            except Exception as e:
                logger.warning(f"Registry discovery failed: {e}")

            # Discover from directories if provided
            if directories:
                try:
                    directory_plugins = self.discovery.discover_from_directories(directories)
                    for plugin_info in directory_plugins:
                        # Registry plugins take precedence over directory plugins
                        if plugin_info.app_type not in self._discovered_plugins:
                            self._discovered_plugins[plugin_info.app_type] = plugin_info
                            discovered_count += 1

                    logger.info(f"Discovered {len(directory_plugins)} plugins from directories")

                except Exception as e:
                    logger.warning(f"Directory discovery failed: {e}")

            self._stats["discoveries_performed"] += 1
            logger.info(f"Plugin discovery completed: {discovered_count} plugins found")

            return discovered_count

        except Exception as e:
            logger.error(f"Plugin discovery failed: {e}")
            raise PluginManagerError(
                f"Plugin discovery failed: {e}"
            ) from e

    def get_plugin(self, app_type: str) -> ApplicationPlugin:
        """
        Get loaded plugin instance for application type.

        Args:
            app_type: Application type name

        Returns:
            Loaded plugin instance

        Raises:
            PluginNotFoundError: If plugin is not found or available
            PluginManagerError: If plugin loading fails
        """
        try:
            # Check cache first
            cached_plugin = self.cache.get_cached_plugin(app_type)
            if cached_plugin:
                self._stats["cache_hits"] += 1
                logger.debug(f"Retrieved plugin from cache: {app_type}")
                return cached_plugin

            self._stats["cache_misses"] += 1

            # Check if plugin is known but failed previously
            if app_type in self._failed_plugins:
                raise PluginNotFoundError(
                    f"Plugin '{app_type}' previously failed to load",
                    available_plugins=self.list_available_plugins()
                )

            # Check if plugin is discovered
            if app_type not in self._discovered_plugins:
                # Auto-discover if not already discovered
                if not self._discovered_plugins:
                    logger.info("No plugins discovered yet, running discovery")
                    self.discover_plugins()

                if app_type not in self._discovered_plugins:
                    raise PluginNotFoundError(
                        f"Plugin '{app_type}' not found",
                        available_plugins=self.list_available_plugins()
                    )

            # Load the plugin
            plugin_info = self._discovered_plugins[app_type]
            logger.info(f"Loading plugin: {app_type}")

            try:
                plugin = self.loader.load_plugin(plugin_info)
                self._loaded_plugins.add(app_type)
                self._stats["plugins_loaded"] += 1

                # Validate plugin if auto-validation is enabled
                if self.auto_validate:
                    validation_result = self.validator.validate_comprehensive(plugin, app_type)
                    self._validation_results[app_type] = validation_result
                    self._stats["validations_performed"] += 1

                    if not validation_result.is_valid:
                        logger.warning(
                            f"Plugin {app_type} loaded but failed validation: "
                            f"{len(validation_result.errors)} errors"
                        )
                        # Still cache and return the plugin, but log the issues
                        for error in validation_result.errors:
                            logger.warning(f"Validation error for {app_type}: {error}")

                # Cache the plugin
                self.cache.cache_plugin(app_type, plugin)

                logger.info(f"Successfully loaded and cached plugin: {app_type}")
                return plugin

            except Exception as e:
                self._failed_plugins.add(app_type)
                self._stats["plugins_failed"] += 1
                logger.error(f"Failed to load plugin {app_type}: {e}")
                raise PluginManagerError(
                    f"Failed to load plugin '{app_type}': {e}"
                ) from e

        except (PluginNotFoundError, PluginManagerError):
            raise
        except Exception as e:
            logger.error(f"Unexpected error getting plugin {app_type}: {e}")
            raise PluginManagerError(
                f"Unexpected error getting plugin '{app_type}': {e}"
            ) from e

    def list_available_plugins(self) -> List[str]:
        """
        List names of discovered plugins.

        Returns:
            List of available plugin names
        """
        return list(self._discovered_plugins.keys())

    def list_loaded_plugins(self) -> List[str]:
        """
        List names of successfully loaded plugins.

        Returns:
            List of loaded plugin names
        """
        return list(self._loaded_plugins)

    def list_failed_plugins(self) -> List[str]:
        """
        List names of plugins that failed to load.

        Returns:
            List of failed plugin names
        """
        return list(self._failed_plugins)

    def validate_plugin(self, app_type: str) -> PluginValidationResult:
        """
        Validate specific plugin functionality.

        Args:
            app_type: Application type name to validate

        Returns:
            Validation result

        Raises:
            PluginNotFoundError: If plugin is not found or loaded
            PluginManagerError: If validation fails
        """
        try:
            # Get the plugin (this will load it if not already loaded)
            plugin = self.get_plugin(app_type)

            # Perform validation
            logger.info(f"Validating plugin: {app_type}")
            validation_result = self.validator.validate_comprehensive(plugin, app_type)
            self._validation_results[app_type] = validation_result
            self._stats["validations_performed"] += 1

            logger.info(
                f"Plugin validation completed for {app_type}: "
                f"{'PASSED' if validation_result.is_valid else 'FAILED'}"
            )

            return validation_result

        except Exception as e:
            logger.error(f"Plugin validation failed for {app_type}: {e}")
            raise PluginManagerError(
                f"Plugin validation failed for '{app_type}': {e}"
            ) from e

    def get_validation_result(self, app_type: str) -> Optional[PluginValidationResult]:
        """
        Get cached validation result for plugin.

        Args:
            app_type: Application type name

        Returns:
            Validation result or None if not validated
        """
        return self._validation_results.get(app_type)

    def reload_plugin(self, app_type: str) -> bool:
        """
        Reload plugin from source (development use).

        Args:
            app_type: Application type name to reload

        Returns:
            True if reload successful, False otherwise

        Raises:
            PluginNotFoundError: If plugin is not found
            PluginManagerError: If reload fails
        """
        try:
            logger.info(f"Reloading plugin: {app_type}")

            # Clear from cache and loaded state
            self.cache.invalidate_cache(app_type)
            self._loaded_plugins.discard(app_type)
            self._failed_plugins.discard(app_type)
            self._validation_results.pop(app_type, None)

            # Reload the plugin
            plugin = self.get_plugin(app_type)

            logger.info(f"Successfully reloaded plugin: {app_type}")
            return True

        except Exception as e:
            logger.error(f"Failed to reload plugin {app_type}: {e}")
            raise PluginManagerError(
                f"Failed to reload plugin '{app_type}': {e}"
            ) from e

    def health_check(self) -> Dict[str, Any]:
        """
        Check health of plugin system and all plugins.

        Returns:
            Health status information
        """
        try:
            logger.debug("Performing plugin system health check")

            # Basic system health
            health_info = {
                "status": "healthy",
                "discovered_plugins": len(self._discovered_plugins),
                "loaded_plugins": len(self._loaded_plugins),
                "failed_plugins": len(self._failed_plugins),
                "cached_plugins": self.cache.get_cache_size(),
                "validation_results": len(self._validation_results),
                "manager_stats": dict(self._stats)
            }

            # Component health
            health_info["component_stats"] = {
                "discovery": self.discovery.get_discovery_stats(),
                "loader": self.loader.get_load_stats(),
                "validator": self.validator.get_validation_stats(),
                "cache": self.cache.get_cache_stats()
            }

            # Plugin-specific health
            plugin_health: Dict[str, Any] = {}
            for app_type in self._discovered_plugins:
                plugin_status: Dict[str, Any] = {
                    "discovered": True,
                    "loaded": app_type in self._loaded_plugins,
                    "failed": app_type in self._failed_plugins,
                    "cached": self.cache.is_cached(app_type),
                    "validated": app_type in self._validation_results
                }

                if app_type in self._validation_results:
                    validation = self._validation_results[app_type]
                    plugin_status["validation_status"] = {
                        "valid": validation.is_valid,
                        "interface_compliance": validation.interface_compliance,
                        "functionality_test": validation.functionality_test,
                        "metadata_consistency": validation.metadata_consistency,
                        "errors": len(validation.errors),
                        "warnings": len(validation.warnings)
                    }

                plugin_health[app_type] = plugin_status

            health_info["plugins"] = plugin_health

            # Overall health determination
            if self._failed_plugins:
                health_info["status"] = "degraded"
                health_info["issues"] = [f"Failed plugins: {list(self._failed_plugins)}"]

            logger.debug("Plugin system health check completed")
            return health_info

        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e),
                "discovered_plugins": len(self._discovered_plugins),
                "loaded_plugins": len(self._loaded_plugins),
                "failed_plugins": len(self._failed_plugins)
            }

    def get_manager_stats(self) -> Dict[str, Any]:
        """Get comprehensive plugin manager statistics."""
        return {
            **self._stats,
            "discovered_count": len(self._discovered_plugins),
            "loaded_count": len(self._loaded_plugins),
            "failed_count": len(self._failed_plugins),
            "cached_count": self.cache.get_cache_size(),
            "validated_count": len(self._validation_results)
        }

    def clear_cache(self) -> None:
        """Clear all plugin caches and reset state."""
        logger.info("Clearing plugin manager caches")

        self.cache.invalidate_cache()
        self.discovery.clear_discovery_cache()
        self.loader.clear_load_stats()
        self.validator.clear_validation_stats()

        # Clear internal state
        self._loaded_plugins.clear()
        self._failed_plugins.clear()
        self._validation_results.clear()

        # Reset stats
        self._stats = {
            "discoveries_performed": 0,
            "plugins_loaded": 0,
            "plugins_failed": 0,
            "validations_performed": 0,
            "cache_hits": 0,
            "cache_misses": 0
        }

        logger.info("Plugin manager caches cleared")

    def shutdown(self) -> None:
        """Shutdown plugin manager and clean up resources."""
        logger.info("Shutting down plugin manager")

        self.clear_cache()
        self._discovered_plugins.clear()

        logger.info("Plugin manager shutdown completed")

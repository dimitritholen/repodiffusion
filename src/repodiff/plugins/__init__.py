"""
Application type plugins for Repo Diffusion.

This module provides comprehensive plugin management including:
- Plugin discovery from registry and filesystem
- Plugin loading and instantiation with error handling
- Plugin validation and interface compliance checking
- Plugin caching for performance optimization
- Main PluginManager orchestrating all operations

Plugin types supported:
- Web applications (React + FastAPI)
- CLI applications (Click/Typer)
- Libraries (standard Python package)
- Games (Pygame/Phaser)
"""

from repodiff.plugins.base import BaseApplicationPlugin
from repodiff.plugins.manager import PluginManager
from repodiff.plugins.discovery import PluginDiscovery, PluginInfo
from repodiff.plugins.loader import PluginLoader
from repodiff.plugins.validator import PluginValidator, PluginValidationResult
from repodiff.plugins.cache import PluginCache
from repodiff.plugins.exceptions import (
    PluginManagerError,
    PluginDiscoveryError,
    PluginLoadError,
    PluginValidationError,
    PluginNotFoundError,
    PluginInterfaceError,
    PluginCacheError
)

__all__ = [
    "BaseApplicationPlugin",
    "PluginManager",
    "PluginDiscovery",
    "PluginInfo",
    "PluginLoader",
    "PluginValidator",
    "PluginValidationResult",
    "PluginCache",
    "PluginManagerError",
    "PluginDiscoveryError",
    "PluginLoadError",
    "PluginValidationError",
    "PluginNotFoundError",
    "PluginInterfaceError",
    "PluginCacheError"
]

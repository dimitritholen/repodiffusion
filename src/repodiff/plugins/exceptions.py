"""
Plugin manager exceptions.

This module defines exceptions for plugin management operations,
following the same patterns as the LLM exception hierarchy.
"""

from typing import Any, Dict, List, Optional


class PluginManagerError(Exception):
    """
    Base exception for all plugin manager errors.

    Provides foundation for plugin-specific exceptions with
    optional error context information.
    """

    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> None:
        """Initialize plugin manager exception."""
        super().__init__(message)
        self.error_code = error_code
        self.context = context or {}

    def __str__(self) -> str:
        """String representation with optional error code."""
        if self.error_code:
            return f"[{self.error_code}] {super().__str__()}"
        return super().__str__()


class PluginDiscoveryError(PluginManagerError):
    """
    Exception raised when plugin discovery fails.

    This includes filesystem scanning errors, import path issues,
    and module discovery problems.
    """

    def __init__(
        self,
        message: str,
        discovery_type: Optional[str] = None,
        failed_paths: Optional[List[str]] = None,
        original_error: Optional[Exception] = None
    ) -> None:
        """Initialize plugin discovery error."""
        context = {
            "discovery_type": discovery_type,
            "failed_paths": failed_paths or [],
            "original_error": str(original_error) if original_error else None
        }
        super().__init__(message, "PLUGIN_DISCOVERY_ERROR", context)
        self.discovery_type = discovery_type
        self.failed_paths = failed_paths or []
        self.original_error = original_error


class PluginLoadError(PluginManagerError):
    """
    Exception raised when plugin loading or import fails.

    This includes module import failures, class instantiation errors,
    and plugin initialization problems.
    """

    def __init__(
        self,
        message: str,
        plugin_class_path: Optional[str] = None,
        module_name: Optional[str] = None,
        original_error: Optional[Exception] = None
    ) -> None:
        """Initialize plugin load error."""
        context = {
            "plugin_class_path": plugin_class_path,
            "module_name": module_name,
            "original_error": str(original_error) if original_error else None
        }
        super().__init__(message, "PLUGIN_LOAD_ERROR", context)
        self.plugin_class_path = plugin_class_path
        self.module_name = module_name
        self.original_error = original_error


class PluginValidationError(PluginManagerError):
    """
    Exception raised when plugin validation fails.

    This includes interface compliance failures, functional test errors,
    and metadata validation issues.
    """

    def __init__(
        self,
        message: str,
        plugin_name: Optional[str] = None,
        validation_type: Optional[str] = None,
        failed_checks: Optional[List[str]] = None
    ) -> None:
        """Initialize plugin validation error."""
        context = {
            "plugin_name": plugin_name,
            "validation_type": validation_type,
            "failed_checks": failed_checks or []
        }
        super().__init__(message, "PLUGIN_VALIDATION_ERROR", context)
        self.plugin_name = plugin_name
        self.validation_type = validation_type
        self.failed_checks = failed_checks or []


class PluginNotFoundError(PluginManagerError):
    """
    Exception raised when requested plugin is not found.

    This occurs when trying to access a plugin that hasn't been
    discovered, loaded, or registered.
    """

    def __init__(
        self,
        plugin_name: str,
        available_plugins: Optional[List[str]] = None
    ) -> None:
        """Initialize plugin not found error."""
        message = f"Plugin '{plugin_name}' not found"
        if available_plugins:
            message += f". Available plugins: {', '.join(available_plugins)}"

        context = {
            "requested_plugin": plugin_name,
            "available_plugins": available_plugins or []
        }
        super().__init__(message, "PLUGIN_NOT_FOUND", context)
        self.plugin_name = plugin_name
        self.available_plugins = available_plugins or []


class PluginInterfaceError(PluginManagerError):
    """
    Exception raised when plugin doesn't implement required interface.

    This occurs when a plugin class doesn't properly inherit from
    ApplicationPlugin or is missing required methods.
    """

    def __init__(
        self,
        message: str,
        plugin_class_path: Optional[str] = None,
        missing_methods: Optional[List[str]] = None,
        interface_name: str = "ApplicationPlugin"
    ) -> None:
        """Initialize plugin interface error."""
        context = {
            "plugin_class_path": plugin_class_path,
            "missing_methods": missing_methods or [],
            "interface_name": interface_name
        }
        super().__init__(message, "PLUGIN_INTERFACE_ERROR", context)
        self.plugin_class_path = plugin_class_path
        self.missing_methods = missing_methods or []
        self.interface_name = interface_name


class PluginCacheError(PluginManagerError):
    """
    Exception raised when plugin caching operations fail.

    This includes cache corruption, memory issues, and
    cache consistency problems.
    """

    def __init__(
        self,
        message: str,
        operation: Optional[str] = None,
        plugin_name: Optional[str] = None
    ) -> None:
        """Initialize plugin cache error."""
        context = {
            "operation": operation,
            "plugin_name": plugin_name
        }
        super().__init__(message, "PLUGIN_CACHE_ERROR", context)
        self.operation = operation
        self.plugin_name = plugin_name

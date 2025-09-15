# Plugin Manager Design Specification

## Overview

The ApplicationPlugin Manager provides a comprehensive system for discovering, loading, validating, and managing application type plugins in the Repo Diffusion system.

## Core Components

### 1. PluginManager (Main Orchestrator)

```python
class PluginManager:
    """
    Main coordinator for plugin operations.
    Provides high-level interface for plugin management.
    """

    def __init__(self, registry: ApplicationTypeRegistry) -> None:
        """Initialize with application type registry."""

    def discover_plugins(self, directories: List[Path] = None) -> int:
        """Discover plugins from directories and registry paths."""

    def get_plugin(self, app_type: str) -> ApplicationPlugin:
        """Get loaded plugin instance for application type."""

    def list_available_plugins(self) -> List[str]:
        """List names of successfully loaded plugins."""

    def validate_plugin(self, app_type: str) -> ValidationResult:
        """Validate specific plugin functionality."""

    def reload_plugin(self, app_type: str) -> bool:
        """Reload plugin from source (development use)."""

    def health_check(self) -> Dict[str, Any]:
        """Check health of all plugins."""
```

### 2. PluginDiscovery (Plugin Finding)

```python
class PluginDiscovery:
    """
    Discovers plugins from filesystem and package paths.
    """

    def discover_from_registry(self, registry: ApplicationTypeRegistry) -> List[PluginInfo]:
        """Discover plugins from registry plugin_class paths."""

    def discover_from_directories(self, directories: List[Path]) -> List[PluginInfo]:
        """Discover plugins by scanning filesystem directories."""

    def discover_from_packages(self, package_names: List[str]) -> List[PluginInfo]:
        """Discover plugins from installed packages."""

@dataclass
class PluginInfo:
    """Information about a discovered plugin."""
    app_type: str
    plugin_class_path: str
    source_type: str  # "registry", "directory", "package"
    file_path: Optional[Path] = None
    module_name: Optional[str] = None
```

### 3. PluginLoader (Plugin Import & Instantiation)

```python
class PluginLoader:
    """
    Loads and instantiates plugin classes safely.
    """

    def load_plugin(self, plugin_info: PluginInfo) -> ApplicationPlugin:
        """Import module and instantiate plugin class."""

    def import_plugin_class(self, class_path: str) -> type:
        """Import plugin class from module path."""

    def instantiate_plugin(self, plugin_class: type) -> ApplicationPlugin:
        """Create plugin instance with error handling."""

    def unload_plugin(self, app_type: str) -> None:
        """Unload plugin and clear from cache."""
```

### 4. PluginValidator (Interface Compliance)

```python
class PluginValidator:
    """
    Validates plugin implementations for compliance.
    """

    def validate_interface(self, plugin: ApplicationPlugin) -> ValidationResult:
        """Validate plugin implements ApplicationPlugin interface correctly."""

    def validate_functionality(self, plugin: ApplicationPlugin) -> ValidationResult:
        """Test basic plugin functionality."""

    def validate_metadata(self, plugin: ApplicationPlugin, app_type: str) -> ValidationResult:
        """Validate plugin metadata consistency."""

@dataclass
class PluginValidationResult:
    """Result of plugin validation."""
    plugin_name: str
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    interface_compliance: bool
    functionality_test: bool
    metadata_consistency: bool
```

### 5. PluginCache (Performance Optimization)

```python
class PluginCache:
    """
    Caches loaded plugins for performance.
    """

    def get_cached_plugin(self, app_type: str) -> Optional[ApplicationPlugin]:
        """Retrieve cached plugin instance."""

    def cache_plugin(self, app_type: str, plugin: ApplicationPlugin) -> None:
        """Store plugin in cache."""

    def invalidate_cache(self, app_type: str = None) -> None:
        """Clear cache for specific plugin or all plugins."""

    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache performance statistics."""
```

## Error Handling

### Exception Hierarchy

```python
class PluginManagerError(Exception):
    """Base exception for plugin manager errors."""

class PluginDiscoveryError(PluginManagerError):
    """Plugin discovery failed."""

class PluginLoadError(PluginManagerError):
    """Plugin loading/import failed."""

class PluginValidationError(PluginManagerError):
    """Plugin validation failed."""

class PluginNotFoundError(PluginManagerError):
    """Requested plugin not found."""

class PluginInterfaceError(PluginManagerError):
    """Plugin doesn't implement required interface."""
```

## Discovery Strategy

### 1. Registry-Based Discovery
- Read `plugin_class` paths from ApplicationTypeRegistry
- Attempt to import each class path
- Handle missing modules gracefully

### 2. Directory-Based Discovery
- Scan specified directories for Python files
- Look for classes inheriting from ApplicationPlugin
- Auto-detect application type from plugin.name property

### 3. Package-Based Discovery
- Use entry points or naming conventions
- Support external plugin packages
- Enable community plugin ecosystem

## Loading Strategy

### 1. Lazy Loading
- Plugins loaded only when first requested
- Improves startup performance
- Reduces memory usage

### 2. Error Isolation
- Plugin import errors don't break system
- Failed plugins logged but system continues
- Graceful degradation for missing plugins

### 3. Caching
- Successful loads cached for performance
- Cache invalidation for development workflows
- Memory-efficient plugin storage

## Validation Strategy

### 1. Interface Compliance
- Verify all abstract methods implemented
- Check method signatures match interface
- Test basic method functionality

### 2. Functional Testing
- Test `detect_requirements()` with sample inputs
- Verify `name` property returns expected value
- Validate `get_quality_gates()` returns valid gates

### 3. Integration Testing
- Test plugin with DiffusionEngine
- Verify compatibility with registry
- Check oracle integration

## Integration Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  DiffusionEngine │───▶│  PluginManager  │───▶│ApplicationPlugin│
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │                        │
                                ▼                        ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│      CLI        │───▶│PluginDiscovery  │    │  Plugin Cache   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │                        │
                                ▼                        ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ TypeRegistry    │───▶│  PluginLoader   │    │PluginValidator  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## File Structure

```
src/repodiff/plugins/
├── __init__.py              # Exports PluginManager
├── manager.py               # PluginManager main class
├── discovery.py             # PluginDiscovery implementation
├── loader.py                # PluginLoader implementation
├── validator.py             # PluginValidator implementation
├── cache.py                 # PluginCache implementation
├── exceptions.py            # Plugin-specific exceptions
└── base.py                  # Existing BaseApplicationPlugin
```

## Usage Examples

### Basic Plugin Management

```python
from repodiff.plugins import PluginManager
from repodiff.registry import get_registry

# Initialize plugin manager
registry = get_registry()
manager = PluginManager(registry)

# Discover plugins
plugin_count = manager.discover_plugins()

# Get a plugin instance
webapp_plugin = manager.get_plugin("webapp")

# Use with diffusion engine
engine = DiffusionEngine()
success, project = engine.generate_application(requirements, webapp_plugin)
```

### Development Workflow

```python
# Reload plugin during development
manager.reload_plugin("webapp")

# Validate plugin after changes
result = manager.validate_plugin("webapp")
if not result.is_valid:
    print("Plugin validation errors:", result.errors)

# Check plugin health
health = manager.health_check()
print(f"Loaded plugins: {health['loaded_count']}")
```

This design follows SOLID principles, provides comprehensive error handling, and integrates cleanly with the existing architecture while enabling extensible plugin development.

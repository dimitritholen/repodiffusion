"""
Plugin caching system for performance optimization.

This module provides efficient caching of loaded plugin instances
to avoid repeated loading and improve system performance.
"""

import logging
import time
from typing import Any, Dict, Optional

from repodiff.core import ApplicationPlugin

from .exceptions import PluginCacheError

logger = logging.getLogger(__name__)


class PluginCache:
    """
    Caches loaded plugins for performance.

    Provides efficient storage and retrieval of plugin instances
    with statistics tracking and cache management capabilities.
    """

    def __init__(self, max_size: int = 100) -> None:
        """
        Initialize plugin cache.

        Args:
            max_size: Maximum number of plugins to cache
        """
        self.max_size = max_size
        self._cache: Dict[str, ApplicationPlugin] = {}
        self._access_times: Dict[str, float] = {}
        self._stats = {
            "cache_hits": 0,
            "cache_misses": 0,
            "cache_stores": 0,
            "cache_evictions": 0,
            "cache_invalidations": 0
        }

    def get_cached_plugin(self, app_type: str) -> Optional[ApplicationPlugin]:
        """
        Retrieve cached plugin instance.

        Args:
            app_type: Application type name

        Returns:
            Cached plugin instance or None if not found

        Raises:
            PluginCacheError: If cache access fails
        """
        try:
            if app_type in self._cache:
                # Update access time for LRU tracking
                self._access_times[app_type] = time.time()
                self._stats["cache_hits"] += 1

                plugin = self._cache[app_type]
                logger.debug(f"Cache hit for plugin: {app_type}")
                return plugin
            else:
                self._stats["cache_misses"] += 1
                logger.debug(f"Cache miss for plugin: {app_type}")
                return None

        except Exception as e:
            logger.error(f"Cache access error for plugin {app_type}: {e}")
            raise PluginCacheError(
                f"Failed to access cache for plugin {app_type}",
                operation="get",
                plugin_name=app_type
            ) from e

    def cache_plugin(self, app_type: str, plugin: ApplicationPlugin) -> None:
        """
        Store plugin in cache.

        Args:
            app_type: Application type name
            plugin: Plugin instance to cache

        Raises:
            PluginCacheError: If caching fails
        """
        try:
            # If max_size is 0, don't cache anything
            if self.max_size == 0:
                self._stats["cache_stores"] += 1
                logger.debug(f"Cache disabled (max_size=0), not storing plugin: {app_type}")
                return

            # Check if we need to evict plugins
            if len(self._cache) >= self.max_size and app_type not in self._cache:
                self._evict_least_recently_used()

            # Store plugin and update access time
            self._cache[app_type] = plugin
            self._access_times[app_type] = time.time()
            self._stats["cache_stores"] += 1

            logger.debug(f"Cached plugin: {app_type}")

        except Exception as e:
            logger.error(f"Cache storage error for plugin {app_type}: {e}")
            raise PluginCacheError(
                f"Failed to cache plugin {app_type}",
                operation="store",
                plugin_name=app_type
            ) from e

    def invalidate_cache(self, app_type: Optional[str] = None) -> None:
        """
        Clear cache for specific plugin or all plugins.

        Args:
            app_type: Plugin to remove from cache, or None for all plugins

        Raises:
            PluginCacheError: If cache invalidation fails
        """
        try:
            if app_type is None:
                # Clear entire cache
                cleared_count = len(self._cache)
                self._cache.clear()
                self._access_times.clear()
                self._stats["cache_invalidations"] += cleared_count
                logger.info(f"Cleared entire plugin cache ({cleared_count} plugins)")
            else:
                # Clear specific plugin
                if app_type in self._cache:
                    del self._cache[app_type]
                    del self._access_times[app_type]
                    self._stats["cache_invalidations"] += 1
                    logger.debug(f"Invalidated cache for plugin: {app_type}")

        except Exception as e:
            logger.error(f"Cache invalidation error: {e}")
            raise PluginCacheError(
                f"Failed to invalidate cache",
                operation="invalidate",
                plugin_name=app_type
            ) from e

    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache performance statistics."""
        total_requests = self._stats["cache_hits"] + self._stats["cache_misses"]
        hit_rate = (self._stats["cache_hits"] / total_requests * 100) if total_requests > 0 else 0

        return {
            **self._stats,
            "cache_size": len(self._cache),
            "max_cache_size": self.max_size,
            "hit_rate_percent": round(hit_rate, 2),
            "total_requests": total_requests,
            "cached_plugins": list(self._cache.keys())
        }

    def is_cached(self, app_type: str) -> bool:
        """
        Check if plugin is cached.

        Args:
            app_type: Application type name

        Returns:
            True if plugin is cached, False otherwise
        """
        return app_type in self._cache

    def get_cache_size(self) -> int:
        """Get current cache size."""
        return len(self._cache)

    def _evict_least_recently_used(self) -> None:
        """Evict least recently used plugin from cache."""
        if not self._access_times:
            return

        # Find plugin with oldest access time
        lru_plugin = min(self._access_times.keys(), key=lambda k: self._access_times[k])

        # Remove from cache
        del self._cache[lru_plugin]
        del self._access_times[lru_plugin]
        self._stats["cache_evictions"] += 1

        logger.debug(f"Evicted least recently used plugin: {lru_plugin}")

    def clear_stats(self) -> None:
        """Clear cache statistics."""
        self._stats = {
            "cache_hits": 0,
            "cache_misses": 0,
            "cache_stores": 0,
            "cache_evictions": 0,
            "cache_invalidations": 0
        }
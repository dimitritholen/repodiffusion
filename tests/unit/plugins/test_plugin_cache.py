"""
Tests for plugin cache functionality.

Tests the PluginCache class for caching plugin instances,
including LRU eviction, statistics, and error handling.
"""

import time
import pytest
from unittest.mock import Mock

from repodiff.core import ApplicationPlugin
from repodiff.plugins.cache import PluginCache
from repodiff.plugins.exceptions import PluginCacheError


class MockPlugin(ApplicationPlugin):
    """Mock plugin for testing."""

    def __init__(self, name: str):
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    def detect_requirements(self, prd_text: str) -> bool:
        return True

    def generate_scaffold(self, requirements):
        pass

    def define_oracles(self, project):
        return []

    def get_quality_gates(self):
        return []


class TestPluginCache:
    """Test PluginCache class functionality."""

    def setup_method(self):
        """Set up test fixtures."""
        self.cache = PluginCache(max_size=3)  # Small cache for testing

    def test_initialization(self):
        """Test PluginCache initialization."""
        assert self.cache.max_size == 3
        assert self.cache.get_cache_size() == 0

        stats = self.cache.get_cache_stats()
        assert stats["cache_hits"] == 0
        assert stats["cache_misses"] == 0
        assert stats["cache_stores"] == 0
        assert stats["cache_evictions"] == 0
        assert stats["cache_invalidations"] == 0
        assert stats["cache_size"] == 0
        assert stats["max_cache_size"] == 3
        assert stats["hit_rate_percent"] == 0
        assert stats["total_requests"] == 0
        assert stats["cached_plugins"] == []

    def test_cache_plugin_and_retrieve(self):
        """Test basic caching and retrieval."""
        plugin = MockPlugin("test_plugin")

        # Cache plugin
        self.cache.cache_plugin("test", plugin)

        # Verify it's cached
        assert self.cache.is_cached("test")
        assert self.cache.get_cache_size() == 1

        # Retrieve from cache
        cached_plugin = self.cache.get_cached_plugin("test")
        assert cached_plugin is plugin

        # Check stats
        stats = self.cache.get_cache_stats()
        assert stats["cache_stores"] == 1
        assert stats["cache_hits"] == 1
        assert stats["cache_misses"] == 0
        assert stats["hit_rate_percent"] == 100.0

    def test_cache_miss(self):
        """Test cache miss for non-existent plugin."""
        result = self.cache.get_cached_plugin("nonexistent")

        assert result is None
        assert not self.cache.is_cached("nonexistent")

        stats = self.cache.get_cache_stats()
        assert stats["cache_hits"] == 0
        assert stats["cache_misses"] == 1
        assert stats["hit_rate_percent"] == 0.0

    def test_cache_multiple_plugins(self):
        """Test caching multiple plugins."""
        plugin1 = MockPlugin("plugin1")
        plugin2 = MockPlugin("plugin2")

        self.cache.cache_plugin("p1", plugin1)
        self.cache.cache_plugin("p2", plugin2)

        assert self.cache.get_cache_size() == 2
        assert self.cache.is_cached("p1")
        assert self.cache.is_cached("p2")

        # Retrieve both
        assert self.cache.get_cached_plugin("p1") is plugin1
        assert self.cache.get_cached_plugin("p2") is plugin2

    def test_cache_eviction_lru(self):
        """Test LRU eviction when cache exceeds max size."""
        # Fill cache to max capacity
        plugins = [MockPlugin(f"plugin{i}") for i in range(3)]
        for i, plugin in enumerate(plugins):
            self.cache.cache_plugin(f"p{i}", plugin)

        assert self.cache.get_cache_size() == 3

        # Access p1 to make it more recently used
        self.cache.get_cached_plugin("p1")

        # Add one more plugin - should evict p0 (least recently used)
        new_plugin = MockPlugin("new_plugin")
        self.cache.cache_plugin("new", new_plugin)

        # Cache size should still be max
        assert self.cache.get_cache_size() == 3

        # p0 should be evicted, others should remain
        assert not self.cache.is_cached("p0")
        assert self.cache.is_cached("p1")
        assert self.cache.is_cached("p2")
        assert self.cache.is_cached("new")

        stats = self.cache.get_cache_stats()
        assert stats["cache_evictions"] == 1

    def test_cache_update_existing(self):
        """Test updating existing cache entry."""
        plugin1 = MockPlugin("plugin1")
        plugin2 = MockPlugin("plugin1_updated")

        # Cache initial plugin
        self.cache.cache_plugin("test", plugin1)
        assert self.cache.get_cache_size() == 1

        # Update with new plugin
        self.cache.cache_plugin("test", plugin2)
        assert self.cache.get_cache_size() == 1

        # Should get updated plugin
        cached = self.cache.get_cached_plugin("test")
        assert cached is plugin2

        stats = self.cache.get_cache_stats()
        assert stats["cache_stores"] == 2

    def test_invalidate_specific_plugin(self):
        """Test invalidating specific plugin from cache."""
        plugin1 = MockPlugin("plugin1")
        plugin2 = MockPlugin("plugin2")

        self.cache.cache_plugin("p1", plugin1)
        self.cache.cache_plugin("p2", plugin2)
        assert self.cache.get_cache_size() == 2

        # Invalidate specific plugin
        self.cache.invalidate_cache("p1")

        assert not self.cache.is_cached("p1")
        assert self.cache.is_cached("p2")
        assert self.cache.get_cache_size() == 1

        stats = self.cache.get_cache_stats()
        assert stats["cache_invalidations"] == 1

    def test_invalidate_entire_cache(self):
        """Test invalidating entire cache."""
        plugin1 = MockPlugin("plugin1")
        plugin2 = MockPlugin("plugin2")

        self.cache.cache_plugin("p1", plugin1)
        self.cache.cache_plugin("p2", plugin2)
        assert self.cache.get_cache_size() == 2

        # Invalidate entire cache
        self.cache.invalidate_cache()

        assert self.cache.get_cache_size() == 0
        assert not self.cache.is_cached("p1")
        assert not self.cache.is_cached("p2")

        stats = self.cache.get_cache_stats()
        assert stats["cache_invalidations"] == 2

    def test_invalidate_nonexistent_plugin(self):
        """Test invalidating plugin that's not in cache."""
        # Should not raise error
        self.cache.invalidate_cache("nonexistent")

        stats = self.cache.get_cache_stats()
        assert stats["cache_invalidations"] == 0

    def test_hit_rate_calculation(self):
        """Test cache hit rate calculation."""
        plugin = MockPlugin("test")
        self.cache.cache_plugin("test", plugin)

        # 1 hit, 0 misses = 100%
        self.cache.get_cached_plugin("test")
        stats = self.cache.get_cache_stats()
        assert stats["hit_rate_percent"] == 100.0

        # 1 hit, 1 miss = 50%
        self.cache.get_cached_plugin("nonexistent")
        stats = self.cache.get_cache_stats()
        assert stats["hit_rate_percent"] == 50.0

        # 2 hits, 1 miss = 66.67%
        self.cache.get_cached_plugin("test")
        stats = self.cache.get_cache_stats()
        assert stats["hit_rate_percent"] == 66.67

    def test_cache_stats_comprehensive(self):
        """Test comprehensive cache statistics."""
        plugin1 = MockPlugin("plugin1")
        plugin2 = MockPlugin("plugin2")

        # Store plugins
        self.cache.cache_plugin("p1", plugin1)
        self.cache.cache_plugin("p2", plugin2)

        # Access patterns
        self.cache.get_cached_plugin("p1")  # hit
        self.cache.get_cached_plugin("nonexistent")  # miss
        self.cache.get_cached_plugin("p2")  # hit

        # Invalidate one
        self.cache.invalidate_cache("p1")

        stats = self.cache.get_cache_stats()
        assert stats["cache_hits"] == 2
        assert stats["cache_misses"] == 1
        assert stats["cache_stores"] == 2
        assert stats["cache_evictions"] == 0
        assert stats["cache_invalidations"] == 1
        assert stats["total_requests"] == 3
        assert stats["hit_rate_percent"] == 66.67
        assert stats["cached_plugins"] == ["p2"]

    def test_clear_stats(self):
        """Test clearing cache statistics."""
        plugin = MockPlugin("test")
        self.cache.cache_plugin("test", plugin)
        self.cache.get_cached_plugin("test")

        # Verify stats exist
        stats = self.cache.get_cache_stats()
        assert stats["cache_hits"] > 0

        # Clear stats
        self.cache.clear_stats()

        # Verify stats are cleared
        stats = self.cache.get_cache_stats()
        assert stats["cache_hits"] == 0
        assert stats["cache_misses"] == 0
        assert stats["cache_stores"] == 0

        # Cache contents should remain
        assert self.cache.is_cached("test")

    def test_lru_access_time_update(self):
        """Test that access times are updated properly for LRU."""
        plugins = [MockPlugin(f"plugin{i}") for i in range(3)]

        # Fill cache
        for i, plugin in enumerate(plugins):
            self.cache.cache_plugin(f"p{i}", plugin)
            time.sleep(0.01)  # Small delay to ensure different timestamps

        # Access p0 to make it most recently used
        self.cache.get_cached_plugin("p0")

        # Add new plugin - should evict p1 (now oldest)
        new_plugin = MockPlugin("new")
        self.cache.cache_plugin("new", new_plugin)

        # p1 should be evicted
        assert not self.cache.is_cached("p1")
        assert self.cache.is_cached("p0")  # Was accessed, so kept
        assert self.cache.is_cached("p2")
        assert self.cache.is_cached("new")

    def test_cache_with_max_size_zero(self):
        """Test cache behavior with max_size of 0."""
        zero_cache = PluginCache(max_size=0)
        plugin = MockPlugin("test")

        # Should not store anything
        zero_cache.cache_plugin("test", plugin)
        assert zero_cache.get_cache_size() == 0
        assert not zero_cache.is_cached("test")
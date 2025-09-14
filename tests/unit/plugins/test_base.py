"""
Tests for the base application plugin functionality.
"""

import pytest
from typing import List

from repodiff.core import Oracle, ProjectStructure, QualityGate, Requirements
from repodiff.plugins.base import BaseApplicationPlugin


class TestBasePlugin(BaseApplicationPlugin):
    """Concrete test implementation of BaseApplicationPlugin."""

    def __init__(self):
        super().__init__()
        self._name = "test"

    @property
    def name(self) -> str:
        return self._name

    def detect_requirements(self, prd_text: str) -> bool:
        return "test" in prd_text.lower()

    def generate_scaffold(self, requirements: Requirements) -> ProjectStructure:
        from pathlib import Path
        return ProjectStructure(
            root_path=Path("/test"),
            files={"test.py": "# test"},
            directories=["src"],
            dependencies=["pytest"]
        )

    def define_oracles(self, project: ProjectStructure) -> List[Oracle]:
        return []

    def get_quality_gates(self) -> List[QualityGate]:
        return []


class TestBaseApplicationPlugin:
    """Test base plugin functionality."""

    def test_initialization(self):
        """Test that base plugin can be initialized through inheritance."""
        plugin = TestBasePlugin()
        assert plugin.name == "test"

    def test_extract_keywords_found(self):
        """Test _extract_keywords method with matching keywords."""
        plugin = TestBasePlugin()
        text = "Build a web application with React"
        keywords = ["web", "app", "react"]

        result = plugin._extract_keywords(text, keywords)
        assert result is True

    def test_extract_keywords_not_found(self):
        """Test _extract_keywords method with no matching keywords."""
        plugin = TestBasePlugin()
        text = "Create a desktop game with Python"
        keywords = ["web", "api", "server"]

        result = plugin._extract_keywords(text, keywords)
        assert result is False

    def test_extract_keywords_case_insensitive(self):
        """Test _extract_keywords is case insensitive."""
        plugin = TestBasePlugin()
        text = "BUILD A WEB APPLICATION"
        keywords = ["web", "build"]

        result = plugin._extract_keywords(text, keywords)
        assert result is True

    def test_extract_keywords_empty_list(self):
        """Test _extract_keywords with empty keyword list."""
        plugin = TestBasePlugin()
        text = "Any text here"
        keywords = []

        result = plugin._extract_keywords(text, keywords)
        assert result is False

    def test_extract_keywords_partial_match(self):
        """Test _extract_keywords with partial keyword match."""
        plugin = TestBasePlugin()
        text = "Create a webapp for users"
        keywords = ["web"]  # Should match "webapp"

        result = plugin._extract_keywords(text, keywords)
        assert result is True
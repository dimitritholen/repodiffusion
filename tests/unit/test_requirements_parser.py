"""
Tests for requirements parser.
"""

import pytest

from repodiff.requirements.exceptions import (
    InvalidRequirementsError,
)
from repodiff.requirements.parser import RequirementsParser


class TestRequirementsParser:
    """Test cases for RequirementsParser."""

    def setup_method(self):
        """Set up test fixtures."""
        self.parser = RequirementsParser()

    def test_parse_simple_prd_extracts_features(self):
        """Test parsing a simple PRD extracts features correctly."""
        prd_text = """
        Build a web application that allows users to manage tasks.
        Features:
        - User authentication
        - Task creation and editing
        - Task filtering and search
        - Email notifications
        """

        result = self.parser.parse(prd_text)

        assert len(result.features) >= 4
        assert "user authentication" in [f.lower() for f in result.features]
        assert "task creation and editing" in [f.lower() for f in result.features]
        assert "task filtering and search" in [f.lower() for f in result.features]
        assert "email notifications" in [f.lower() for f in result.features]

    def test_parse_prd_extracts_constraints(self):
        """Test parsing PRD extracts constraints correctly."""
        prd_text = """
        Build a CLI tool for file processing.
        Requirements:
        - Must work on Windows, macOS, and Linux
        - Should not require internet connection
        - Cannot exceed 50MB in size
        - Must complete processing in under 5 minutes
        """

        result = self.parser.parse(prd_text)

        assert len(result.constraints) >= 4
        constraints_text = " ".join(result.constraints).lower()
        assert "windows" in constraints_text and "macos" in constraints_text
        assert "not require internet" in constraints_text
        assert "50mb" in constraints_text or "size" in constraints_text
        assert "5 minutes" in constraints_text or "performance" in constraints_text

    def test_parse_empty_text_raises_error(self):
        """Test parsing empty text raises InvalidRequirementsError."""
        with pytest.raises(InvalidRequirementsError):
            self.parser.parse("")

    def test_parse_whitespace_only_raises_error(self):
        """Test parsing whitespace-only text raises InvalidRequirementsError."""
        with pytest.raises(InvalidRequirementsError):
            self.parser.parse("   \n\t   ")

    def test_parse_minimal_text_succeeds(self):
        """Test parsing minimal valid text succeeds."""
        prd_text = "Create a simple calculator application."

        result = self.parser.parse(prd_text)

        assert result.text == prd_text
        assert len(result.features) >= 0  # May or may not extract features
        assert len(result.constraints) >= 0  # May or may not extract constraints

    def test_parse_with_bullet_points_extracts_features(self):
        """Test parsing text with bullet points extracts features."""
        prd_text = """
        Library for data processing:
        • Parse CSV files
        • Validate data formats
        • Export to JSON
        • Handle large datasets
        """

        result = self.parser.parse(prd_text)

        assert len(result.features) >= 4
        features_text = " ".join(result.features).lower()
        assert "csv" in features_text
        assert "json" in features_text
        assert "validate" in features_text
        assert "large datasets" in features_text

    def test_parse_with_numbered_lists_extracts_features(self):
        """Test parsing text with numbered lists extracts features."""
        prd_text = """
        Game development requirements:
        1. 2D graphics rendering
        2. Player input handling
        3. Collision detection
        4. Score tracking system
        """

        result = self.parser.parse(prd_text)

        assert len(result.features) >= 4
        features_text = " ".join(result.features).lower()
        assert "2d graphics" in features_text
        assert "player input" in features_text
        assert "collision detection" in features_text
        assert "score tracking" in features_text

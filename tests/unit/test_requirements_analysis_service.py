"""
Tests for requirements analysis service.
"""

import pytest

from repodiff.requirements.exceptions import (
    RequirementsParsingError,
)
from repodiff.requirements.service import RequirementsAnalysisService


class TestRequirementsAnalysisService:
    """Test cases for RequirementsAnalysisService."""

    def setup_method(self):
        """Set up test fixtures."""
        self.service = RequirementsAnalysisService()

    def test_analyze_requirements_full_workflow(self):
        """Test complete requirements analysis workflow."""
        prd_text = """
        Build a web application for task management.
        Features:
        - User registration and authentication
        - Task creation and editing
        - Real-time notifications
        - REST API backend

        Requirements:
        - Must support modern browsers
        - Should handle 1000+ concurrent users
        """

        result = self.service.analyze_requirements(prd_text)

        assert result.text == prd_text.strip()
        assert result.application_type == "webapp"
        assert len(result.features) >= 4
        assert len(result.constraints) >= 2

        # Check features
        features_text = " ".join(result.features).lower()
        assert "user registration" in features_text or "authentication" in features_text
        assert "task creation" in features_text or "task editing" in features_text

        # Check constraints
        constraints_text = " ".join(result.constraints).lower()
        assert "modern browsers" in constraints_text or "browsers" in constraints_text
        assert "1000" in constraints_text or "concurrent users" in constraints_text

    def test_analyze_requirements_cli_application(self):
        """Test analysis of CLI application requirements."""
        prd_text = """
        Create a command-line tool for file compression.
        The CLI should:
        1. Accept file paths as arguments
        2. Support multiple compression formats
        3. Provide progress indicators
        4. Work on Windows, macOS, and Linux
        """

        result = self.service.analyze_requirements(prd_text)

        assert result.application_type == "cli"
        assert "command-line" in result.text.lower() or "cli" in result.text.lower()
        assert len(result.features) >= 4

    def test_analyze_requirements_library_application(self):
        """Test analysis of library requirements."""
        prd_text = """
        Develop a Python library for JSON data validation.
        The package should provide:
        • Simple API for schema validation
        • Custom validator functions
        • Integration with popular frameworks
        • Comprehensive documentation and examples
        """

        result = self.service.analyze_requirements(prd_text)

        assert result.application_type == "library"
        assert len(result.features) >= 4

    def test_analyze_requirements_ambiguous_type(self):
        """Test analysis when application type is ambiguous."""
        prd_text = """
        Build a tool for data processing that can work in multiple modes.
        It should process files and provide results.
        """

        result = self.service.analyze_requirements(prd_text)

        # Should still parse successfully, may or may not detect specific type
        assert result.text == prd_text.strip()
        # application_type may be None if no confident match

    def test_detect_application_type_webapp(self):
        """Test detecting web application type."""
        prd_text = "Build a responsive web application with React frontend and Django backend."

        app_type = self.service.detect_application_type(prd_text)

        assert app_type == "webapp"

    def test_detect_application_type_cli(self):
        """Test detecting CLI application type."""
        prd_text = "Create a command-line interface for system administration tasks."

        app_type = self.service.detect_application_type(prd_text)

        assert app_type == "cli"

    def test_detect_application_type_library(self):
        """Test detecting library application type."""
        prd_text = "Develop a reusable Python package for data manipulation with clean API."

        app_type = self.service.detect_application_type(prd_text)

        assert app_type == "library"

    def test_detect_application_type_game(self):
        """Test detecting game application type."""
        prd_text = "Create a 2D platformer game with player controls and level progression."

        app_type = self.service.detect_application_type(prd_text)

        assert app_type == "game"

    def test_detect_application_type_low_confidence_returns_none(self):
        """Test that low confidence detection returns None."""
        prd_text = "Build something generic without specific keywords."

        app_type = self.service.detect_application_type(prd_text)

        assert app_type is None

    def test_get_application_type_scores(self):
        """Test getting all application type scores."""
        prd_text = "Build a web-based game with command-line development tools."

        scores = self.service.get_application_type_scores(prd_text)

        # Should return multiple scores for mixed keywords
        assert len(scores) >= 2

        # Check that scores are sorted by confidence
        if len(scores) > 1:
            for i in range(len(scores) - 1):
                assert scores[i].confidence >= scores[i + 1].confidence

        # Check that all scores have required properties
        for score in scores:
            assert hasattr(score, 'app_type')
            assert hasattr(score, 'confidence')
            assert hasattr(score, 'matched_keywords')
            assert hasattr(score, 'reasoning')
            assert 0.0 <= score.confidence <= 1.0

    def test_analyze_requirements_empty_text_raises_error(self):
        """Test that empty text raises RequirementsParsingError."""
        with pytest.raises(RequirementsParsingError):
            self.service.analyze_requirements("")

    def test_detect_application_type_empty_text_raises_error(self):
        """Test that empty text raises RequirementsParsingError."""
        with pytest.raises(RequirementsParsingError):
            self.service.detect_application_type("")

    def test_get_application_type_scores_empty_text_raises_error(self):
        """Test that empty text raises RequirementsParsingError."""
        with pytest.raises(RequirementsParsingError):
            self.service.get_application_type_scores("")

    def test_analyze_requirements_whitespace_only_raises_error(self):
        """Test that whitespace-only text raises RequirementsParsingError."""
        with pytest.raises(RequirementsParsingError):
            self.service.analyze_requirements("   \n\t   ")

    def test_service_integration_with_parser_and_analyzer(self):
        """Test that service properly integrates parser and analyzer components."""
        prd_text = """
        Web application for e-commerce:
        • User authentication
        • Product catalog
        • Shopping cart
        • Payment processing

        Constraints:
        • Must be mobile-responsive
        • Should support 10,000 products
        """

        # Test that analyze_requirements uses both components
        result = self.service.analyze_requirements(prd_text)

        assert result.text == prd_text.strip()
        assert result.application_type == "webapp"
        assert len(result.features) >= 4  # Parser may extract constraints as features too
        assert len(result.constraints) >= 2

        # Test that detect_application_type gives same result
        app_type = self.service.detect_application_type(prd_text)
        assert app_type == result.application_type

        # Test that scores include the detected type with high confidence
        scores = self.service.get_application_type_scores(prd_text)
        webapp_scores = [s for s in scores if s.app_type == "webapp"]
        assert len(webapp_scores) >= 1
        assert webapp_scores[0].confidence >= 0.3

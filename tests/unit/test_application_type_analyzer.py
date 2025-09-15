"""
Tests for application type analyzer.
"""

from repodiff.core import Requirements
from repodiff.requirements.analyzer import ApplicationTypeAnalyzer, ApplicationTypeScore


class TestApplicationTypeAnalyzer:
    """Test cases for ApplicationTypeAnalyzer."""

    def setup_method(self):
        """Set up test fixtures."""
        self.analyzer = ApplicationTypeAnalyzer()

    def test_analyze_web_application_requirements(self):
        """Test analyzing web application requirements."""
        requirements = Requirements(
            text="Build a web application with React frontend and REST API backend. "
            "Include user authentication and database integration.",
            features=[
                "React frontend",
                "REST API",
                "user authentication",
                "database integration",
            ],
            constraints=[],
        )

        scores = self.analyzer.analyze(requirements)

        # Should detect webapp as the top choice
        assert len(scores) > 0
        assert scores[0].app_type == "webapp"
        assert scores[0].confidence > 0.5
        assert "web" in scores[0].matched_keywords
        assert "api" in scores[0].matched_keywords

    def test_analyze_cli_application_requirements(self):
        """Test analyzing CLI application requirements."""
        requirements = Requirements(
            text="Create a command-line tool for file processing. "
            "The CLI should accept arguments and flags for configuration. "
            "Must work in terminal and console environments.",
            features=["file processing", "arguments and flags", "configuration"],
            constraints=["Must work in terminal"],
        )

        scores = self.analyzer.analyze(requirements)

        # Should detect CLI as the top choice
        assert len(scores) > 0
        assert scores[0].app_type == "cli"
        assert scores[0].confidence > 0.5
        assert (
            "command" in scores[0].matched_keywords
            or "cli" in scores[0].matched_keywords
        )
        assert "terminal" in scores[0].matched_keywords

    def test_analyze_library_requirements(self):
        """Test analyzing library/package requirements."""
        requirements = Requirements(
            text="Develop a Python library for data processing. "
            "The package should provide reusable modules with a clean API. "
            "Include SDK documentation for easy integration.",
            features=[
                "data processing",
                "reusable modules",
                "clean API",
                "SDK documentation",
            ],
            constraints=[],
        )

        scores = self.analyzer.analyze(requirements)

        # Should detect library as the top choice
        assert len(scores) > 0
        assert scores[0].app_type == "library"
        assert scores[0].confidence > 0.5
        assert (
            "library" in scores[0].matched_keywords
            or "package" in scores[0].matched_keywords
        )

    def test_analyze_game_requirements(self):
        """Test analyzing game application requirements."""
        requirements = Requirements(
            text="Create a 2D game with player controls and graphics rendering. "
            "Include gameplay mechanics, score tracking, and level progression. "
            "The game should handle player input and animation.",
            features=[
                "2D graphics",
                "player controls",
                "score tracking",
                "level progression",
            ],
            constraints=[],
        )

        scores = self.analyzer.analyze(requirements)

        # Should detect game as the top choice
        assert len(scores) > 0
        assert scores[0].app_type == "game"
        assert scores[0].confidence > 0.5
        assert "game" in scores[0].matched_keywords
        assert (
            "player" in scores[0].matched_keywords
            or "graphics" in scores[0].matched_keywords
        )

    def test_analyze_ambiguous_requirements_returns_multiple_scores(self):
        """Test analyzing ambiguous requirements returns multiple possibilities."""
        requirements = Requirements(
            text="Build a tool for data processing with CLI and web interfaces.",
            features=["data processing", "command-line interface", "web interface"],
            constraints=[],
        )

        scores = self.analyzer.analyze(requirements)

        # Should detect both CLI and webapp as possibilities
        assert len(scores) >= 2
        app_types = [score.app_type for score in scores]
        assert "cli" in app_types
        assert "webapp" in app_types

    def test_analyze_low_confidence_requirements_filtered_out(self):
        """Test low-confidence matches are filtered out."""
        requirements = Requirements(
            text="This is a very generic description without specific keywords.",
            features=["generic functionality"],
            constraints=[],
        )

        scores = self.analyzer.analyze(requirements)

        # Should return empty list or very low confidence scores
        for score in scores:
            assert score.confidence >= 0.1  # Minimum threshold

    def test_analyze_empty_requirements(self):
        """Test analyzing empty requirements."""
        requirements = Requirements(text="", features=[], constraints=[])

        scores = self.analyzer.analyze(requirements)

        # Should return empty list for empty requirements
        assert len(scores) == 0

    def test_application_type_score_properties(self):
        """Test ApplicationTypeScore data structure."""
        score = ApplicationTypeScore(
            app_type="webapp",
            confidence=0.75,
            matched_keywords=["web", "api", "frontend"],
            reasoning="Matched 3 keywords: web, api, frontend",
        )

        assert score.app_type == "webapp"
        assert score.confidence == 0.75
        assert score.matched_keywords == ["web", "api", "frontend"]
        assert "web" in score.reasoning

    def test_confidence_scoring_is_normalized(self):
        """Test that confidence scores are properly normalized to 0-1 range."""
        requirements = Requirements(
            text="web frontend backend api rest database auth responsive browser",
            features=[],
            constraints=[],
        )

        scores = self.analyzer.analyze(requirements)

        for score in scores:
            assert 0.0 <= score.confidence <= 1.0

    def test_scores_sorted_by_confidence(self):
        """Test that returned scores are sorted by confidence (highest first)."""
        requirements = Requirements(
            text="Build a web game with command-line tools and library components",
            features=[],
            constraints=[],
        )

        scores = self.analyzer.analyze(requirements)

        # Should be sorted by confidence descending
        if len(scores) > 1:
            for i in range(len(scores) - 1):
                assert scores[i].confidence >= scores[i + 1].confidence

    def test_analyze_moderate_confidence_match(self):
        """Test requirements that result in moderate confidence (0.4)."""
        # Create requirements with secondary keywords to hit confidence = 0.4 branch
        requirements = Requirements(
            text="Build something with database and authentication features",
            features=["database", "authentication"],
            constraints=[],
        )

        scores = self.analyzer.analyze(requirements)

        # Find a score with moderate confidence (around 0.4)
        moderate_scores = [s for s in scores if 0.35 <= s.confidence <= 0.45]
        assert (
            len(moderate_scores) > 0
        ), "Should have at least one moderate confidence score"

    def test_analyze_weak_confidence_match(self):
        """Test requirements that result in weak confidence (0.2)."""
        # Create requirements with minimal matching to hit confidence = 0.2 branch
        requirements = Requirements(
            text="Create a simple application with configuration support",
            features=["basic functionality"],
            constraints=[],
        )

        scores = self.analyzer.analyze(requirements)

        # Find a score with weak confidence (around 0.2)
        weak_scores = [s for s in scores if 0.15 <= s.confidence <= 0.25]
        assert len(weak_scores) > 0, "Should have at least one weak confidence score"

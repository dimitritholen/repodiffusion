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

    def test_enhanced_nlp_extracts_implied_features(self):
        """Test that enhanced NLP extracts implied features from descriptive text."""
        prd_text = """
        Create a modern e-commerce platform. The system should allow customers to
        browse products, add items to their cart, and process payments securely.
        Users can create accounts and track their order history. The platform will
        support multiple payment methods and provide
        real-time inventory management.
        """

        result = self.parser.parse(prd_text)

        # Should extract implied features from action verbs and descriptions
        features_text = " ".join(result.features).lower()

        # Check for basic functionality extraction
        assert len(result.features) > 0
        assert "create" in features_text or "platform" in features_text
        assert "browse" in features_text or "allow" in features_text

        # Check for extracted functionality keywords
        has_commerce_features = any(
            word in features_text
            for word in ["browse", "cart", "payment", "account", "process"]
        )
        assert has_commerce_features

    def test_enhanced_nlp_extracts_performance_constraints(self):
        """Test that enhanced NLP extracts performance constraints."""
        prd_text = """
        Build a fast web application that must respond within 200 milliseconds.
        The system should handle 10,000 concurrent users and process data quickly.
        Performance is critical for user experience.
        """

        result = self.parser.parse(prd_text)

        # Should extract performance-related constraints
        constraints_text = " ".join(result.constraints).lower()
        assert (
            "200 milliseconds" in constraints_text or "performance" in constraints_text
        )
        assert "10,000" in constraints_text or "concurrent" in constraints_text
        assert "fast" in constraints_text or "quickly" in constraints_text

    def test_enhanced_nlp_extracts_platform_constraints(self):
        """Test that enhanced NLP extracts platform constraints."""
        prd_text = """
        Develop a cross-platform mobile application that works on both iOS and Android.
        The app should be compatible with web browsers and support desktop deployment.
        Must run on Windows, macOS, and Linux operating systems.
        """

        result = self.parser.parse(prd_text)

        # Should extract platform-related constraints
        constraints_text = " ".join(result.constraints).lower()

        # Check for mobile platform detection
        has_mobile = "mobile" in constraints_text or "application" in constraints_text

        # Check for platform compatibility terms
        has_platform_terms = any(
            word in constraints_text
            for word in ["platform", "compatible", "cross-platform", "works", "support"]
        )

        # Check for desktop platforms
        has_desktop = any(
            word in constraints_text
            for word in ["windows", "macos", "linux", "desktop"]
        )

        assert has_mobile or has_platform_terms or has_desktop

    def test_enhanced_nlp_extracts_security_constraints(self):
        """Test that enhanced NLP extracts security constraints."""
        prd_text = """
        Create a secure banking application with encrypted data transmission.
        The system must authenticate users through multi-factor auth.
        All sensitive data should be encrypted at rest and implement proper auth.
        """

        result = self.parser.parse(prd_text)

        # Should extract security-related constraints
        constraints_text = " ".join(result.constraints).lower()
        assert "secure" in constraints_text or "encrypted" in constraints_text
        assert (
            "authentication" in constraints_text or "authorization" in constraints_text
        )
        assert (
            "multi-factor" in constraints_text or "sensitive data" in constraints_text
        )

    def test_semantic_classification_separates_features_from_constraints(self):
        """Test that semantic analysis properly classifies features vs constraints."""
        prd_text = """
        Build a file processing tool that can handle multiple formats.
        The application must support CSV, JSON, and XML files.
        Users should be able to validate data integrity.
        Processing time cannot exceed 30 seconds per file.
        """

        result = self.parser.parse(prd_text)

        # Features should include functionality descriptions
        features_text = " ".join(result.features).lower()
        assert "handle" in features_text or "support" in features_text
        assert "validate" in features_text or "processing" in features_text

        # Constraints should include limitations and requirements
        constraints_text = " ".join(result.constraints).lower()
        assert "must support" in constraints_text or "cannot exceed" in constraints_text
        assert "30 seconds" in constraints_text

    def test_normalization_handles_complex_formatting(self):
        """Test that text normalization handles complex formatting correctly."""
        prd_text = """
        Build    a   web     application\n\n\n
        with      multiple    spaces    and\r\n
        inconsistent     formatting.\r
        Should   still   work   properly.
        """

        result = self.parser.parse(prd_text)

        # Should successfully parse despite formatting issues
        assert result.text is not None
        assert len(result.text.strip()) > 0

    def test_feature_indicators_extraction(self):
        """Test extraction of features using feature indicators."""
        prd_text = """
        The system needs the ability to generate reports automatically.
        Users require functionality to export data in multiple formats.
        The application should provide a way to schedule recurring tasks.
        Include a method to backup data regularly.
        """

        result = self.parser.parse(prd_text)

        features_text = " ".join(result.features).lower()
        assert "ability to" in features_text or "generate reports" in features_text
        assert "functionality to" in features_text or "export data" in features_text
        assert "way to" in features_text or "schedule" in features_text
        assert "method to" in features_text or "backup" in features_text

    def test_action_verb_extraction(self):
        """Test extraction of features from action verbs."""
        prd_text = """
        The application will create user profiles automatically.
        It should manage inventory levels effectively.
        The system must process transactions securely.
        Users can analyze sales data comprehensively.
        """

        result = self.parser.parse(prd_text)

        features_text = " ".join(result.features).lower()
        assert "create" in features_text or "user profiles" in features_text
        assert "manage" in features_text or "inventory" in features_text
        assert "process" in features_text or "transactions" in features_text
        assert "analyze" in features_text or "sales data" in features_text

    def test_duplicate_removal_preserves_unique_items(self):
        """Test that duplicate features and constraints are properly removed."""
        prd_text = """
        - User authentication
        - Authentication for users
        - User login system
        - Must support authentication
        - Authentication is required
        """

        result = self.parser.parse(prd_text)

        # Should preserve meaningful unique variations while reducing duplicates
        all_text = " ".join(result.features + result.constraints).lower()
        assert "authentication" in all_text
        assert "user" in all_text

        # Check that we don't have excessive duplication (reasonable threshold)
        total_items = len(result.features) + len(result.constraints)
        assert (
            total_items <= 7
        )  # Allow some variation in parsing but prevent extreme duplication

    def test_empty_and_short_items_filtered_out(self):
        """Test that empty and very short items are filtered out."""
        prd_text = """
        - A
        -
        - Be
        - Create comprehensive user management system
        - X
        """

        result = self.parser.parse(prd_text)

        # Should only contain meaningful items
        all_items = result.features + result.constraints
        meaningful_items = [item for item in all_items if len(item.strip()) > 2]

        assert len(meaningful_items) >= 1
        assert "comprehensive user management" in " ".join(meaningful_items).lower()

    def test_extract_functionality_from_sentence_edge_cases(self):
        """Test edge cases in functionality extraction from sentences."""
        # Test with verb at beginning
        result = self.parser._extract_functionality_from_sentence(
            "create user profiles", "create"
        )
        assert result == "Create user profiles"

        # Test with verb not found
        result = self.parser._extract_functionality_from_sentence(
            "build something", "generate"
        )
        assert result == ""

        # Test with text too short after verb
        result = self.parser._extract_functionality_from_sentence("create x", "create")
        assert result == ""

        # Test with text too long after verb
        long_text = "create " + "very " * 50 + "long functionality description"
        result = self.parser._extract_functionality_from_sentence(long_text, "create")
        assert result == ""

        # Test with stop words removal
        result = self.parser._extract_functionality_from_sentence(
            "create a new user account", "create"
        )
        assert result == "Create new user account"

    def test_extract_feature_from_indicator_edge_cases(self):
        """Test edge cases in feature extraction from indicators."""
        # Test normal case
        result = self.parser._extract_feature_from_indicator(
            "provide ability to manage users", "ability to"
        )
        assert result == "Ability to manage users"

        # Test with indicator not found
        result = self.parser._extract_feature_from_indicator(
            "some text", "capability to"
        )
        assert result == ""

        # Test with text too short after indicator
        result = self.parser._extract_feature_from_indicator(
            "ability to do", "ability to"
        )
        assert result == ""

        # Test with text too long after indicator
        long_text = "ability to " + "perform " * 50 + "some action"
        result = self.parser._extract_feature_from_indicator(long_text, "ability to")
        assert result == ""

    def test_split_into_sentences_edge_cases(self):
        """Test edge cases in sentence splitting."""
        # Test with list items (should be skipped)
        text = "- List item\n1. Numbered item\nRegular sentence."
        sentences = self.parser._split_into_sentences(text)
        assert "Regular sentence" in sentences
        assert not any("List item" in s for s in sentences)
        assert not any("Numbered item" in s for s in sentences)

        # Test with very short sentences (should be filtered)
        text = "Short. A. Very long sentence that should be included."
        sentences = self.parser._split_into_sentences(text)
        meaningful_sentences = [s for s in sentences if len(s) > 10]
        assert len(meaningful_sentences) >= 1
        assert "Very long sentence that should be included" in sentences

        # Test with empty text
        sentences = self.parser._split_into_sentences("")
        assert sentences == []

    def test_has_explicit_lists_edge_cases(self):
        """Test edge cases in explicit list detection."""
        # Test with exactly minimum list items
        text = "- Item 1\n- Item 2"
        assert self.parser._has_explicit_lists(text)

        # Test with one less than minimum
        text = "- Single item"
        assert not self.parser._has_explicit_lists(text)

        # Test with mixed bullet and numbered lists
        text = "- Item 1\n1. Item 2\n2. Item 3"
        assert self.parser._has_explicit_lists(text)

        # Test with no lists
        text = "Just regular text without any lists"
        assert not self.parser._has_explicit_lists(text)

    def test_is_likely_constraint_edge_cases(self):
        """Test edge cases in constraint classification."""
        # Test with constraint indicators
        assert self.parser._is_likely_constraint("Must be fast")
        assert self.parser._is_likely_constraint("Should work")
        assert self.parser._is_likely_constraint("Cannot exceed limits")
        assert self.parser._is_likely_constraint("Maximum 100 users")

        # Test without constraint indicators
        assert not self.parser._is_likely_constraint("Create user interface")
        assert not self.parser._is_likely_constraint("Build application")

        # Test case insensitive
        assert self.parser._is_likely_constraint("MUST BE SECURE")

    def test_is_likely_feature_edge_cases(self):
        """Test edge cases in feature classification."""
        # Test with action verbs but no constraint indicators
        assert self.parser._is_likely_feature("Create user profiles")
        assert self.parser._is_likely_feature("Build dashboard")

        # Test with action verbs AND constraint indicators (should be False)
        assert not self.parser._is_likely_feature("Must create user profiles")
        assert not self.parser._is_likely_feature("Should build dashboard")

        # Test without action verbs
        assert not self.parser._is_likely_feature("User interface design")

    def test_normalize_text_edge_cases(self):
        """Test edge cases in text normalization."""
        # Test different line ending combinations
        text = "Line 1\r\nLine 2\rLine 3\nLine 4"
        normalized = self.parser._normalize_text(text)
        assert "\r" not in normalized
        assert normalized.count("\n") == 3

        # Test multiple spaces and tabs
        text = "Word1    \t  Word2\t\tWord3     Word4"
        normalized = self.parser._normalize_text(text)
        lines = normalized.split("\n")
        assert lines[0] == "Word1 Word2 Word3 Word4"

        # Test empty lines preservation
        text = "Line 1\n\n\nLine 2"
        normalized = self.parser._normalize_text(text)
        assert normalized == "Line 1\n\n\nLine 2"

    def test_extract_features_section_detection(self):
        """Test section header detection in feature extraction."""
        prd_text = """
        Project Description

        Features:
        - User authentication
        - Data management

        Requirements:
        - Must be secure
        - Should be fast

        Other Section:
        - This should not be a feature
        """

        result = self.parser.parse(prd_text)

        # Features from Features section should be extracted
        features_text = " ".join(result.features).lower()
        assert (
            "user authentication" in features_text or "authentication" in features_text
        )

        # Items from other sections might be classified differently
        all_text = " ".join(result.features + result.constraints).lower()
        assert "secure" in all_text or "fast" in all_text

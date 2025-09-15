"""
Application type analyzer implementation.
"""

from dataclasses import dataclass
from typing import Dict, List

from repodiff.core import Requirements

# Constants for scoring and confidence thresholds
MIN_SCORE_THRESHOLD = 0.1  # Minimum score to include in results
STRONG_MATCH_THRESHOLD = 0.6  # Strong match confidence threshold
GOOD_MATCH_THRESHOLD = 0.3  # Good match confidence threshold
MODERATE_MATCH_THRESHOLD = 0.2  # Moderate match confidence threshold
WEAK_MATCH_THRESHOLD = 0.1  # Weak match confidence threshold
MAX_KEYWORDS_DISPLAY = 5  # Maximum keywords to show in reasoning


@dataclass
class ApplicationTypeScore:
    """Score for a specific application type."""

    app_type: str
    confidence: float
    matched_keywords: List[str]
    reasoning: str


class ApplicationTypeAnalyzer:
    """Analyzes requirements to determine application type."""

    def __init__(self) -> None:
        # Keywords for different application types
        self._type_keywords = {
            "webapp": {
                "primary": [
                    "web",
                    "website",
                    "frontend",
                    "backend",
                    "api",
                    "rest",
                    "http",
                ],
                "secondary": [
                    "database",
                    "authentication",
                    "responsive",
                    "browser",
                    "server",
                ],
            },
            "cli": {
                "primary": ["command", "terminal", "cli", "script", "console", "shell"],
                "secondary": [
                    "arguments",
                    "flags",
                    "configuration",
                    "executable",
                    "cross-platform",
                ],
            },
            "library": {
                "primary": ["library", "package", "sdk", "api", "module", "framework"],
                "secondary": [
                    "reusable",
                    "import",
                    "distribution",
                    "versioning",
                    "documentation",
                ],
            },
            "game": {
                "primary": ["game", "player", "graphics", "animation", "gameplay"],
                "secondary": ["levels", "score", "2d", "3d", "assets", "input"],
            },
        }

    def analyze(self, requirements: Requirements) -> List[ApplicationTypeScore]:
        """
        Analyze requirements to determine possible application types.

        Args:
            requirements: Parsed requirements to analyze

        Returns:
            List of application type scores, sorted by confidence (highest first)
        """
        scores = []
        text_lower = requirements.text.lower()

        for app_type, keywords in self._type_keywords.items():
            score = self._calculate_type_score(text_lower, keywords, app_type)
            if (
                score.confidence > MIN_SCORE_THRESHOLD
            ):  # Only include reasonable matches
                scores.append(score)

        # Sort by confidence (highest first)
        scores.sort(key=lambda x: x.confidence, reverse=True)
        return scores

    def _calculate_type_score(
        self, text: str, keywords: Dict[str, List[str]], app_type: str
    ) -> ApplicationTypeScore:
        """Calculate confidence score for a specific application type."""
        matched_keywords = []
        score = 0.0

        # Primary keywords have higher weight
        for keyword in keywords["primary"]:
            if keyword in text:
                matched_keywords.append(keyword)
                score += 0.3

        # Secondary keywords have lower weight
        for keyword in keywords["secondary"]:
            if keyword in text:
                matched_keywords.append(keyword)
                score += 0.1

        # Calculate confidence based on actual matches, not max possible
        # Use a more reasonable scoring system
        if score >= STRONG_MATCH_THRESHOLD:  # Strong match (2+ primary keywords)
            confidence = 0.8
        elif score >= GOOD_MATCH_THRESHOLD:  # Good match (1 primary keyword)
            confidence = 0.6
        elif (
            score >= MODERATE_MATCH_THRESHOLD
        ):  # Moderate match (2+ secondary keywords)
            confidence = 0.4
        elif score >= WEAK_MATCH_THRESHOLD:  # Weak match (1 secondary keyword)
            confidence = 0.2
        else:
            confidence = 0.0

        # Generate reasoning
        keywords_text = ', '.join(matched_keywords[:MAX_KEYWORDS_DISPLAY])
        reasoning = f"Found {len(matched_keywords)} words: {keywords_text}"
        if len(matched_keywords) > MAX_KEYWORDS_DISPLAY:
            reasoning += f" (and {len(matched_keywords) - MAX_KEYWORDS_DISPLAY} more)"

        return ApplicationTypeScore(
            app_type=app_type,
            confidence=confidence,
            matched_keywords=matched_keywords,
            reasoning=reasoning,
        )

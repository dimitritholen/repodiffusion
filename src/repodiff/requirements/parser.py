"""
Requirements parser implementation.
"""

import re
from typing import List, Tuple

from repodiff.core import Requirements

from .exceptions import InvalidRequirementsError

# String length validation constants
MIN_FEATURE_LENGTH = 2  # Minimum length for a valid feature text
MIN_FUNCTIONALITY_LENGTH = 10  # Minimum length for extracted functionality
MAX_FUNCTIONALITY_LENGTH = 100  # Maximum length for extracted functionality
MIN_INDICATOR_LENGTH = 5  # Minimum length after feature indicator
MAX_INDICATOR_LENGTH = 80  # Maximum length after feature indicator
MIN_LIST_ITEM_COUNT = 2  # Minimum items to consider as explicit list
MIN_SENTENCE_LENGTH = 10  # Minimum length for valid sentence analysis


class RequirementsParser:
    """Parses PRD text and extracts structured information."""

    def __init__(self) -> None:
        # Enhanced patterns for extracting features and constraints
        self._feature_patterns = [
            r"^[\s]*[-•*]\s*(.+)$",  # Bullet points (-, •, *)
            r"^[\s]*\d+\.\s*(.+)$",  # Numbered lists (1., 2., etc.)
            r"^[\s]*[Ff]eatures?:\s*$",  # "Features:" headers
            r"^[\s]*[Rr]equirements?:\s*$",  # "Requirements:" headers
        ]

        self._constraint_patterns = [
            r"^[\s]*[-•*]\s*(must .+|should .+|cannot .+|will not .+)$",
            r"^[\s]*\d+\.\s*(must .+|should .+|cannot .+|will not .+)$",
        ]

        # Semantic patterns for natural language processing
        self._action_verbs = {
            "create",
            "build",
            "develop",
            "implement",
            "add",
            "include",
            "provide",
            "support",
            "enable",
            "allow",
            "generate",
            "process",
            "handle",
            "manage",
            "display",
            "show",
            "render",
            "execute",
            "run",
            "perform",
            "track",
            "monitor",
            "analyze",
            "parse",
            "validate",
            "authenticate",
            "authorize",
        }

        self._constraint_indicators = {
            "must",
            "should",
            "cannot",
            "will not",
            "shall",
            "shall not",
            "required",
            "mandatory",
            "forbidden",
            "prohibited",
            "restricted",
            "limited",
            "maximum",
            "minimum",
            "at least",
            "no more than",
            "within",
            "under",
            "over",
        }

        self._feature_indicators = {
            "ability to",
            "capability to",
            "feature to",
            "functionality to",
            "option to",
            "way to",
            "method to",
            "means to",
            "interface for",
            "system for",
            "tool for",
            "component for",
            "module for",
        }

    def parse(self, prd_text: str) -> Requirements:
        """
        Parse PRD text and return structured Requirements.

        Args:
            prd_text: Raw PRD text to parse

        Returns:
            Requirements object with parsed data

        Raises:
            InvalidRequirementsError: If text is empty or invalid
        """
        if not prd_text or not prd_text.strip():
            raise InvalidRequirementsError("")

        # Extract features and constraints using both basic and enhanced methods
        features = self._extract_features_enhanced(prd_text)
        constraints = self._extract_constraints_enhanced(prd_text)

        # Apply semantic analysis to improve classification
        features, constraints = self._apply_semantic_analysis(
            features, constraints, prd_text
        )

        return Requirements(
            text=prd_text.strip(), features=features, constraints=constraints
        )

    def _extract_features(self, text: str) -> List[str]:
        """Extract features from text using pattern matching."""
        features = []
        lines = text.split("\n")

        in_features_section = False

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Check if we're entering a features section
            if re.match(r"^[Ff]eatures?:\s*$", line):
                in_features_section = True
                continue

            # Check if we're leaving features section (new section header)
            if re.match(r"^[A-Z][a-zA-Z\s]+:\s*$", line) and line.lower() not in [
                "features:",
                "feature:",
            ]:
                # Skip constraint markers - we've left the features section
                continue

            # Extract bullet points and numbered items
            for pattern in [r"^[-•*]\s*(.+)$", r"^\d+\.\s*(.+)$"]:
                match = re.match(pattern, line)
                if match:
                    feature_text = match.group(1).strip()
                    if feature_text and feature_text not in features:
                        features.append(feature_text)
                    break

        return features

    def _extract_constraints(self, text: str) -> List[str]:
        """Extract constraints from text using pattern matching."""
        constraints = []
        lines = text.split("\n")

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Look for constraint keywords
            constraint_keywords = [
                "must",
                "should",
                "cannot",
                "will not",
                "shall",
                "shall not",
            ]
            line_lower = line.lower()

            # Check if line contains constraint language
            if any(keyword in line_lower for keyword in constraint_keywords):
                # Extract the full constraint
                for pattern in [r"^[-•*]\s*(.+)$", r"^\d+\.\s*(.+)$"]:
                    match = re.match(pattern, line)
                    if match:
                        constraint_text = match.group(1).strip()
                        if constraint_text and constraint_text not in constraints:
                            constraints.append(constraint_text)
                        break
                else:
                    # Not a list item, but contains constraint language
                    if line not in constraints:
                        constraints.append(line)

        return constraints

    def _normalize_text(self, text: str) -> str:
        """Normalize text for better processing while preserving structure."""
        # Normalize line endings but preserve line structure for list parsing
        normalized = text.replace("\r\n", "\n").replace("\r", "\n")
        # Only collapse multiple spaces within lines, not across lines
        lines = normalized.split("\n")
        normalized_lines = [re.sub(r"[ \t]+", " ", line.strip()) for line in lines]
        return "\n".join(normalized_lines)

    def _extract_features_enhanced(self, text: str) -> List[str]:
        """Enhanced feature extraction using NLP techniques."""
        features = []

        # First, get features using existing method
        basic_features = self._extract_features(text)
        features.extend(basic_features)

        # Extract implied features from descriptive text (only if no basic features found)
        if len(basic_features) == 0:
            implied_features = self._extract_implied_features(text)
            features.extend(implied_features)

        # Remove duplicates while preserving order
        seen = set()
        unique_features = []
        for feature in features:
            feature_lower = feature.lower().strip()
            if feature_lower not in seen and len(feature_lower) > MIN_FEATURE_LENGTH:
                seen.add(feature_lower)
                unique_features.append(feature.strip())

        return unique_features

    def _extract_constraints_enhanced(self, text: str) -> List[str]:
        """Enhanced constraint extraction using NLP techniques."""
        constraints = []

        # First, get constraints using existing method
        basic_constraints = self._extract_constraints(text)
        constraints.extend(basic_constraints)

        # Extract performance, security, and other constraints from natural language
        # Only apply NLP extraction to non-list text (avoid interfering with explicit lists)
        if not self._has_explicit_lists(text):
            implied_constraints = self._extract_implied_constraints(text)
            constraints.extend(implied_constraints)

        # Remove duplicates while preserving order
        seen = set()
        unique_constraints = []
        for constraint in constraints:
            constraint_lower = constraint.lower().strip()
            if (
                constraint_lower not in seen
                and len(constraint_lower) > MIN_FEATURE_LENGTH
            ):
                seen.add(constraint_lower)
                unique_constraints.append(constraint.strip())

        return unique_constraints

    def _extract_implied_features(self, text: str) -> List[str]:
        """Extract implied features from descriptive text."""
        features = []
        sentences = self._split_into_sentences(text)

        for sentence in sentences:
            sentence_lower = sentence.lower()

            # Look for action verbs indicating functionality
            for verb in self._action_verbs:
                if verb in sentence_lower:
                    # Extract the functionality description
                    feature = self._extract_functionality_from_sentence(sentence, verb)
                    if feature:
                        features.append(feature)

            # Look for feature indicators
            for indicator in self._feature_indicators:
                if indicator in sentence_lower:
                    feature = self._extract_feature_from_indicator(sentence, indicator)
                    if feature:
                        features.append(feature)

        return features

    def _extract_implied_constraints(self, text: str) -> List[str]:
        """Extract implied constraints from descriptive text."""
        constraints = []
        sentences = self._split_into_sentences(text)

        for sentence in sentences:
            sentence_lower = sentence.lower()

            # Look for performance constraints
            if any(
                word in sentence_lower
                for word in ["fast", "quick", "performance", "speed", "responsive"]
            ) and any(
                word in sentence_lower
                for word in ["second", "minute", "millisecond", "ms"]
            ):
                constraints.append(f"Performance requirement: {sentence.strip()}")

            # Look for platform constraints
            platforms = [
                "windows",
                "linux",
                "macos",
                "ios",
                "android",
                "web",
                "mobile",
                "desktop",
            ]
            if any(platform in sentence_lower for platform in platforms) and any(
                word in sentence_lower
                for word in ["support", "compatible", "work", "run"]
            ):
                constraints.append(f"Platform requirement: {sentence.strip()}")

            # Look for security constraints
            if any(
                word in sentence_lower
                for word in [
                    "secure",
                    "security",
                    "encrypt",
                    "authentication",
                    "authorization",
                ]
            ):
                constraints.append(f"Security requirement: {sentence.strip()}")

            # Look for size/scale constraints
            if any(
                word in sentence_lower
                for word in ["size", "memory", "storage", "users", "concurrent"]
            ) and any(
                word in sentence_lower
                for word in ["mb", "gb", "kb", "thousand", "million", "limit"]
            ):
                constraints.append(f"Scale requirement: {sentence.strip()}")

        return constraints

    def _apply_semantic_analysis(
        self, features: List[str], constraints: List[str], text: str
    ) -> Tuple[List[str], List[str]]:
        """Apply semantic analysis to improve feature/constraint classification."""
        refined_features = []
        refined_constraints = []

        # Reclassify items based on semantic content
        for item in features:
            if self._is_likely_constraint(item):
                refined_constraints.append(item)
            else:
                refined_features.append(item)

        for item in constraints:
            if self._is_likely_feature(item):
                refined_features.append(item)
            else:
                refined_constraints.append(item)

        return refined_features, refined_constraints

    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences for analysis."""
        # Simple sentence splitting, avoiding list items
        lines = text.split("\n")
        sentences = []

        for line in lines:
            # Skip lines that look like list items
            if re.match(r"^\s*[-•*]\s", line) or re.match(r"^\s*\d+\.\s", line):
                continue
            # Split line into sentences
            line_sentences = re.split(r"[.!?]+", line)
            sentences.extend(
                [
                    s.strip()
                    for s in line_sentences
                    if s.strip() and len(s.strip()) > MIN_SENTENCE_LENGTH
                ]
            )

        return sentences

    def _has_explicit_lists(self, text: str) -> bool:
        """Check if text contains explicit bullet points or numbered lists."""
        lines = text.split("\n")
        list_count = 0
        for line in lines:
            if re.match(r"^\s*[-•*]\s", line) or re.match(r"^\s*\d+\.\s", line):
                list_count += 1
        return list_count >= MIN_LIST_ITEM_COUNT  # Consider it a list if 2+ items

    def _extract_functionality_from_sentence(self, sentence: str, verb: str) -> str:
        """Extract functionality description from sentence containing action verb."""
        sentence_lower = sentence.lower()
        verb_pos = sentence_lower.find(verb)

        if verb_pos == -1:
            return ""

        # Extract the part after the verb as potential functionality
        after_verb = sentence[verb_pos + len(verb) :].strip()

        # Clean up and validate the extracted functionality
        if (
            len(after_verb) > MIN_FUNCTIONALITY_LENGTH
            and len(after_verb) < MAX_FUNCTIONALITY_LENGTH
        ):
            # Remove common stop words from the beginning
            cleaned = re.sub(
                r"^(a|an|the|to|for|of|in|on|with|by)\s+",
                "",
                after_verb,
                flags=re.IGNORECASE,
            )
            return f"{verb.capitalize()} {cleaned}"

        return ""

    def _extract_feature_from_indicator(self, sentence: str, indicator: str) -> str:
        """Extract feature from sentence containing feature indicator."""
        sentence_lower = sentence.lower()
        indicator_pos = sentence_lower.find(indicator)

        if indicator_pos == -1:
            return ""

        # Extract the functionality after the indicator
        after_indicator = sentence[indicator_pos + len(indicator) :].strip()

        if (
            len(after_indicator) > MIN_INDICATOR_LENGTH
            and len(after_indicator) < MAX_INDICATOR_LENGTH
        ):
            return f"{indicator.capitalize()} {after_indicator}"

        return ""

    def _is_likely_constraint(self, text: str) -> bool:
        """Determine if text is likely a constraint rather than a feature."""
        text_lower = text.lower()
        return any(indicator in text_lower for indicator in self._constraint_indicators)

    def _is_likely_feature(self, text: str) -> bool:
        """Determine if text is likely a feature rather than a constraint."""
        text_lower = text.lower()
        return any(verb in text_lower for verb in self._action_verbs) and not any(
            indicator in text_lower for indicator in self._constraint_indicators
        )

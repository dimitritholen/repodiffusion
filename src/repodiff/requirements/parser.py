"""
Requirements parser implementation.
"""

import re
from typing import List

from repodiff.core import Requirements

from .exceptions import InvalidRequirementsError


class RequirementsParser:
    """Parses PRD text and extracts structured information."""

    def __init__(self) -> None:
        # Patterns for extracting features and constraints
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
            raise InvalidRequirementsError("Requirements text cannot be empty")

        # Extract features and constraints
        features = self._extract_features(prd_text)
        constraints = self._extract_constraints(prd_text)

        return Requirements(
            text=prd_text.strip(),
            features=features,
            constraints=constraints
        )

    def _extract_features(self, text: str) -> List[str]:
        """Extract features from text using pattern matching."""
        features = []
        lines = text.split('\n')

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
            if re.match(r"^[A-Z][a-zA-Z\s]+:\s*$", line) and line.lower() not in ["features:", "feature:"]:
                in_features_section = False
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
        lines = text.split('\n')

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Look for constraint keywords
            constraint_keywords = ['must', 'should', 'cannot', 'will not', 'shall', 'shall not']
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

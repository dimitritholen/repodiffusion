"""
Requirements analysis service - main facade for the requirements system.
"""

from typing import Optional

from repodiff.core import Requirements

from .analyzer import ApplicationTypeAnalyzer, ApplicationTypeScore
from .exceptions import ApplicationTypeDetectionError, RequirementsParsingError
from .parser import RequirementsParser


class RequirementsAnalysisService:
    """
    Main service for requirements parsing and analysis.

    This is the primary interface for the requirements system,
    coordinating parsing and application type detection.
    """

    def __init__(self) -> None:
        self._parser = RequirementsParser()
        self._analyzer = ApplicationTypeAnalyzer()

    def analyze_requirements(self, prd_text: str) -> Requirements:
        """
        Parse and analyze requirements text to create a complete Requirements object.

        Args:
            prd_text: Raw PRD text to analyze

        Returns:
            Requirements object with parsed data and detected application type

        Raises:
            RequirementsParsingError: If text cannot be parsed
            ApplicationTypeDetectionError: If application type cannot be determined
        """
        try:
            # Parse the requirements text
            requirements = self._parser.parse(prd_text)

            # Analyze for application type
            type_scores = self._analyzer.analyze(requirements)

            # Set the most confident application type
            if type_scores and type_scores[0].confidence >= 0.3:
                requirements.application_type = type_scores[0].app_type

            return requirements

        except Exception as e:
            if isinstance(e, (RequirementsParsingError, ApplicationTypeDetectionError)):
                raise
            # Convert InvalidRequirementsError to RequirementsParsingError for consistency
            from .exceptions import InvalidRequirementsError
            if isinstance(e, InvalidRequirementsError):
                raise RequirementsParsingError(str(e)) from e
            raise RequirementsParsingError(f"Failed to analyze requirements: {e!s}") from e

    def detect_application_type(self, prd_text: str) -> Optional[str]:
        """
        Detect the most likely application type from PRD text.

        Args:
            prd_text: Raw PRD text to analyze

        Returns:
            Application type string or None if no confident match

        Raises:
            RequirementsParsingError: If text cannot be parsed
        """
        try:
            requirements = self._parser.parse(prd_text)
            type_scores = self._analyzer.analyze(requirements)

            if type_scores and type_scores[0].confidence >= 0.3:
                return type_scores[0].app_type

            return None
        except Exception as e:
            from .exceptions import InvalidRequirementsError
            if isinstance(e, InvalidRequirementsError):
                raise RequirementsParsingError(str(e)) from e
            raise

    def get_application_type_scores(self, prd_text: str) -> list[ApplicationTypeScore]:
        """
        Get all application type scores for PRD text.

        Args:
            prd_text: Raw PRD text to analyze

        Returns:
            List of ApplicationTypeScore objects sorted by confidence

        Raises:
            RequirementsParsingError: If text cannot be parsed
        """
        try:
            requirements = self._parser.parse(prd_text)
            return self._analyzer.analyze(requirements)
        except Exception as e:
            from .exceptions import InvalidRequirementsError
            if isinstance(e, InvalidRequirementsError):
                raise RequirementsParsingError(str(e)) from e
            raise

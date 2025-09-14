"""
Response parsing and code extraction for full application generation.

This module provides functionality to parse LLM responses containing
complete applications with multiple files and extract them into
structured formats for further processing.
"""

import json
import logging
import re
from typing import Any, Dict, List, Optional, Pattern

from .models import (
    ApplicationGenerationResponse,
    ApplicationMetadata,
    BuildInstruction,
    ExtractedApplication,
    ExtractedFile,
    FileType,
    GenerationResponse,
)

# Constants for port validation and file detection
MIN_VALID_PORT = 1000  # Minimum port number for applications
MAX_VALID_PORT = 65535  # Maximum valid port number
MIN_FILES_FOR_MULTI_FILE_APP = 3  # Minimum files to consider multi-file app

logger = logging.getLogger(__name__)


class ResponseParsingError(Exception):
    """Raised when response parsing fails."""

    def __init__(self, message: str, context: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.context = context or {}


class ApplicationResponseParser:
    """
    Parser for extracting complete applications from LLM responses.

    Handles various response formats including:
    - Markdown code blocks with file paths
    - Structured JSON responses
    - Mixed format responses with metadata and code
    """

    def __init__(self) -> None:
        """Initialize the response parser."""
        self._file_type_mapping = self._build_file_type_mapping()
        self._code_block_patterns = self._build_code_block_patterns()
        self._metadata_patterns = self._build_metadata_patterns()

    def parse_application_response(
        self,
        response: GenerationResponse,
        expected_app_type: Optional[str] = None,
    ) -> ApplicationGenerationResponse:
        """
        Parse a generation response and extract application structure.

        Args:
            response: Raw generation response from LLM
            expected_app_type: Expected application type for validation

        Returns:
            Enhanced response with extracted application structure

        Raises:
            ResponseParsingError: If parsing fails critically
        """
        parsing_errors = []
        extracted_app = None
        parsing_success = False

        try:
            logger.info("Starting application response parsing")

            # Try different parsing strategies in order of preference
            strategies = [
                self._parse_structured_json,
                self._parse_markdown_sections,
                self._parse_code_blocks_only,
            ]

            for strategy in strategies:
                try:
                    extracted_app = strategy(response.generated_text, expected_app_type)
                    if extracted_app and extracted_app.total_files > 0:
                        parsing_success = True
                        logger.info(
                            f"Successfully parsed application with {extracted_app.total_files} files "
                            f"using strategy: {strategy.__name__}"
                        )
                        break
                    else:
                        # Strategy returned None or empty result
                        parsing_errors.append(
                            f"{strategy.__name__}: No valid application extracted"
                        )
                except Exception as e:
                    logger.debug(f"Strategy {strategy.__name__} failed: {e}")
                    parsing_errors.append(f"{strategy.__name__}: {e!s}")

            if not parsing_success:
                logger.warning("All parsing strategies failed")

        except Exception as e:
            logger.exception("Critical error during response parsing")
            parsing_errors.append(f"Critical error: {e!s}")

        return ApplicationGenerationResponse(
            raw_response=response,
            extracted_application=extracted_app,
            parsing_success=parsing_success,
            parsing_errors=parsing_errors,
            parser_used="ApplicationResponseParser-v1.0",
        )

    def _parse_structured_json(
        self,
        response_text: str,
        expected_app_type: Optional[str] = None,
    ) -> Optional[ExtractedApplication]:
        """Parse structured JSON response format."""
        logger.debug("Attempting structured JSON parsing")

        # Look for JSON structure in the response
        json_pattern = r"```json\s*(\{.*?\})\s*```"
        json_match = re.search(json_pattern, response_text, re.DOTALL)

        if not json_match:
            # Try to find standalone JSON
            try:
                data = json.loads(response_text.strip())
            except json.JSONDecodeError:
                return None
        else:
            try:
                data = json.loads(json_match.group(1))
            except json.JSONDecodeError:
                return None

        return self._extract_from_json_structure(data, expected_app_type)

    def _parse_markdown_sections(
        self,
        response_text: str,
        expected_app_type: Optional[str] = None,
    ) -> Optional[ExtractedApplication]:
        """Parse markdown response with clear sections for files and metadata."""
        logger.debug("Attempting markdown sections parsing")

        files = []
        metadata_info = {}

        # Extract metadata section if present
        metadata_match = re.search(
            r"#{1,3}\s*(?:metadata|application|info|details)[\s:]*\n(.*?)(?=#{1,3}|$)",
            response_text,
            re.IGNORECASE | re.DOTALL,
        )

        if metadata_match:
            metadata_text = metadata_match.group(1)
            metadata_info = self._extract_metadata_from_text(metadata_text)

        # Extract all code blocks with file paths
        files = self._extract_code_blocks(response_text)

        if not files:
            return None

        # Build metadata from extracted information
        app_metadata = self._build_application_metadata(
            metadata_info, files, expected_app_type
        )

        # Add warning if no metadata sections were found
        warnings = []
        confidence = 0.8  # High confidence when metadata is present

        # Check if there are ANY markdown headers, not just metadata-specific ones
        has_any_headers = bool(re.search(r"#{1,3}\s+[^\n]+", response_text))

        if not metadata_info and not has_any_headers:
            warnings.append("Limited metadata - code blocks only parsing used")
            confidence = 0.6  # Lower confidence when only code blocks are found

        return ExtractedApplication(
            metadata=app_metadata,
            files=files,
            structure_valid=self._validate_application_structure(files),
            parsing_warnings=warnings,
            extraction_confidence=confidence,
        )

    def _parse_code_blocks_only(
        self,
        response_text: str,
        expected_app_type: Optional[str] = None,
    ) -> Optional[ExtractedApplication]:
        """Fallback parser that extracts only code blocks."""
        logger.debug("Attempting code blocks only parsing")

        files = self._extract_code_blocks(response_text)
        if not files:
            return None

        # Create minimal metadata
        app_metadata = ApplicationMetadata(
            name="extracted-application",
            application_type=expected_app_type or "unknown",
            description="Application extracted from LLM response",
        )

        warnings = ["Limited metadata - code blocks only parsing used"]

        return ExtractedApplication(
            metadata=app_metadata,
            files=files,
            structure_valid=self._validate_application_structure(files),
            parsing_warnings=warnings,
            extraction_confidence=0.6,
        )

    def _extract_code_blocks(self, text: str) -> List[ExtractedFile]:
        """Extract all code blocks from markdown text."""
        files = []

        # Pattern to match code blocks with optional file paths
        code_block_pattern = (
            r"```(?:(\w+)\s*)?(?:(?:file|path):\s*([^\n]+)\s*)?\n(.*?)\n```"
        )

        matches = re.findall(code_block_pattern, text, re.DOTALL)

        for i, (language, file_path, content) in enumerate(matches):
            if not content.strip():
                continue

            # Determine file path
            if file_path:
                path = file_path.strip()
            else:
                # Generate a default path based on language
                extension = self._get_extension_for_language(language or "text")
                path = f"file_{i+1}{extension}"

            # Determine file type
            file_type = self._detect_file_type(path, content, language)

            try:
                extracted_file = ExtractedFile(
                    path=path,
                    content=content.strip(),
                    file_type=file_type,
                    language=language or None,
                    dependencies=self._extract_dependencies_from_content(
                        content, file_type
                    ),
                    is_executable=self._is_executable_file(path),
                )
                files.append(extracted_file)
            except ValueError as e:
                logger.warning(f"Skipping invalid file {path}: {e}")
                continue

        return files

    def _extract_from_json_structure(
        self,
        data: Dict[str, Any],
        expected_app_type: Optional[str] = None,
    ) -> Optional[ExtractedApplication]:
        """Extract application from structured JSON data."""
        try:
            files = []

            # Handle different JSON structures
            files_data = data.get("files", [])
            if not files_data and "application" in data:
                files_data = data["application"].get("files", [])

            for file_data in files_data:
                if not isinstance(file_data, dict):
                    continue

                path = file_data.get("path") or file_data.get("name")
                content = file_data.get("content") or file_data.get("code")

                if not path or not content:
                    continue

                file_type = self._detect_file_type(path, content)

                # Get dependencies from file data or extract from content
                file_dependencies = file_data.get("dependencies", [])
                if not file_dependencies:
                    file_dependencies = self._extract_dependencies_from_content(
                        content, file_type
                    )

                extracted_file = ExtractedFile(
                    path=path,
                    content=content,
                    file_type=file_type,
                    language=file_data.get("language"),
                    description=file_data.get("description"),
                    dependencies=file_dependencies,
                    is_executable=file_data.get("executable", False),
                )
                files.append(extracted_file)

            # Extract metadata
            metadata_dict = data.get("metadata", {})
            if "application" in data and isinstance(data["application"], dict):
                metadata_dict.update(data["application"])

            app_metadata = ApplicationMetadata(
                name=metadata_dict.get("name", "extracted-application"),
                description=metadata_dict.get("description"),
                application_type=metadata_dict.get(
                    "type", expected_app_type or "unknown"
                ),
                version=metadata_dict.get("version", "0.1.0"),
                dependencies=metadata_dict.get("dependencies", {}),
                environment_requirements=metadata_dict.get("environment", {}),
                build_instructions=self._parse_build_instructions(
                    metadata_dict.get("build_instructions", [])
                ),
                entry_points=metadata_dict.get("entry_points", {}),
                ports=metadata_dict.get("ports", []),
            )

            return ExtractedApplication(
                metadata=app_metadata,
                files=files,
                structure_valid=self._validate_application_structure(files),
                parsing_warnings=[],
                extraction_confidence=0.9,
            )

        except Exception:
            logger.exception("Error extracting from JSON structure")
            return None

    def _detect_file_type(
        self,
        path: str,
        content: str,
        language_hint: Optional[str] = None,
    ) -> FileType:
        """Detect file type based on path, content, and language hint."""
        path_lower = path.lower()

        # Check file extension first
        for file_type, extensions in self._file_type_mapping.items():
            if any(path_lower.endswith(ext) for ext in extensions):
                return file_type

        # Check language hint
        if language_hint:
            lang_lower = language_hint.lower()
            for file_type, languages in {
                FileType.PYTHON: ["python", "py"],
                FileType.JAVASCRIPT: ["javascript", "js", "node"],
                FileType.TYPESCRIPT: ["typescript", "ts"],
                FileType.HTML: ["html", "htm"],
                FileType.CSS: ["css"],
                FileType.SQL: ["sql"],
                FileType.SHELL: ["bash", "sh", "shell"],
            }.items():
                if lang_lower in languages:
                    return file_type

        # Content-based detection
        content_indicators = {
            FileType.JSON: [r"^\s*[\{\[]", r'"\w+":\s*["\{\[]'],
            FileType.HTML: [r"<!DOCTYPE\s+html", r"<html", r"<body", r"<div"],
            FileType.CSS: [r"[#\.]\w+\s*\{", r"\w+:\s*[\w\#]"],
            FileType.PYTHON: [
                r"^\s*import\s+",
                r"^\s*from\s+\w+\s+import",
                r"def\s+\w+\(",
            ],
            FileType.JAVASCRIPT: [
                r"function\s+\w+",
                r"const\s+\w+\s*=",
                r'require\([\'"]',
            ],
            FileType.DOCKERFILE: [r"^FROM\s+\w", r"^RUN\s+", r"^COPY\s+"],
        }

        for file_type, patterns in content_indicators.items():
            if any(re.search(pattern, content, re.MULTILINE) for pattern in patterns):
                return file_type

        return FileType.UNKNOWN

    def _extract_dependencies_from_content(
        self, content: str, file_type: FileType
    ) -> List[str]:
        """Extract dependencies from file content based on file type."""
        dependencies = []

        if file_type == FileType.PYTHON:
            # Python imports
            import_patterns = [
                r"^\s*import\s+([^\s#]+)",
                r"^\s*from\s+([^\s#]+)\s+import",
            ]
            for pattern in import_patterns:
                matches = re.findall(pattern, content, re.MULTILINE)
                dependencies.extend(matches)

        elif file_type == FileType.JAVASCRIPT or file_type == FileType.TYPESCRIPT:
            # JS/TS imports and requires
            import_patterns = [
                r'require\([\'"]([^\'"\)]+)[\'"]',
                r'from\s+[\'"]([^\'"\)]+)[\'"]',
                r'import\s+[^\'"\n]*\s+from\s+[\'"]([^\'"\)]+)[\'"]',
            ]
            for pattern in import_patterns:
                matches = re.findall(pattern, content)
                dependencies.extend(matches)

        elif file_type == FileType.JSON:
            # Try to parse package.json dependencies
            try:
                data = json.loads(content)
                if "dependencies" in data:
                    dependencies.extend(data["dependencies"].keys())
                if "devDependencies" in data:
                    dependencies.extend(data["devDependencies"].keys())
            except json.JSONDecodeError:
                pass

        return list(set(dependencies))  # Remove duplicates

    def _build_file_type_mapping(self) -> Dict[FileType, List[str]]:
        """Build mapping of file types to file extensions."""
        return {
            FileType.PYTHON: [".py", ".pyx", ".pyi"],
            FileType.JAVASCRIPT: [".js", ".mjs", ".cjs"],
            FileType.TYPESCRIPT: [".ts", ".tsx"],
            FileType.HTML: [".html", ".htm"],
            FileType.CSS: [".css", ".scss", ".sass", ".less"],
            FileType.JSON: [".json"],
            FileType.YAML: [".yaml", ".yml"],
            FileType.TOML: [".toml"],
            FileType.MARKDOWN: [".md", ".markdown"],
            FileType.DOCKERFILE: ["dockerfile", ".dockerfile"],
            FileType.SHELL: [".sh", ".bash", ".zsh"],
            FileType.SQL: [".sql"],
            FileType.TEXT: [".txt"],
        }

    def _build_code_block_patterns(self) -> List[Pattern[str]]:
        """Build regex patterns for detecting code blocks."""
        return [
            re.compile(r"```(\w+)\s+(?:file|path):\s*([^\n]+)\n(.*?)\n```", re.DOTALL),
            re.compile(r"```(\w+)\n(.*?)\n```", re.DOTALL),
            re.compile(r"```\n(.*?)\n```", re.DOTALL),
        ]

    def _build_metadata_patterns(self) -> Dict[str, Pattern[str]]:
        """Build patterns for extracting metadata from text."""
        return {
            "name": re.compile(r"(?:name|title|project):\s*([^\n]+)", re.IGNORECASE),
            "description": re.compile(
                r"(?:description|summary):\s*([^\n]+)", re.IGNORECASE
            ),
            "type": re.compile(r"(?:type|kind|category):\s*([^\n]+)", re.IGNORECASE),
            "version": re.compile(r"version:\s*([^\n]+)", re.IGNORECASE),
        }

    def _extract_metadata_from_text(self, text: str) -> Dict[str, str]:
        """Extract metadata fields from text using patterns."""
        metadata = {}

        for key, pattern in self._metadata_patterns.items():
            match = pattern.search(text)
            if match:
                metadata[key] = match.group(1).strip()

        return metadata

    def _build_application_metadata(
        self,
        metadata_info: Dict[str, str],
        files: List[ExtractedFile],
        expected_app_type: Optional[str] = None,
    ) -> ApplicationMetadata:
        """Build application metadata from extracted information."""
        # Collect all dependencies from files
        all_dependencies: Dict[str, List[str]] = {}
        for file in files:
            if file.dependencies:
                # Group by likely package manager
                if file.file_type == FileType.PYTHON:
                    all_dependencies.setdefault("pip", []).extend(file.dependencies)
                elif file.file_type in [
                    FileType.JAVASCRIPT,
                    FileType.TYPESCRIPT,
                    FileType.JSON,
                ]:
                    # JSON files are often package.json with npm dependencies
                    all_dependencies.setdefault("npm", []).extend(file.dependencies)

        # Remove duplicates while preserving order
        for manager, deps in all_dependencies.items():
            # Use dict.fromkeys() to preserve order while removing duplicates
            all_dependencies[manager] = list(dict.fromkeys(deps))

        return ApplicationMetadata(
            name=metadata_info.get("name", "extracted-application"),
            description=metadata_info.get("description"),
            application_type=metadata_info.get("type", expected_app_type or "unknown"),
            version=metadata_info.get("version", "0.1.0"),
            dependencies=all_dependencies,
            entry_points=self._detect_entry_points(files),
            ports=self._detect_ports(files),
        )

    def _detect_entry_points(self, files: List[ExtractedFile]) -> Dict[str, str]:
        """Detect likely entry points in the application."""
        entry_points = {}

        for file in files:
            name_lower = file.path.lower()

            # Common entry point patterns
            if name_lower in [
                "main.py",
                "app.py",
                "__main__.py",
                "run.py",
            ] or name_lower in ["index.js", "main.js", "app.js", "server.js"]:
                entry_points["main"] = file.path
            elif name_lower in ["index.html", "main.html"]:
                entry_points["web"] = file.path
            elif "setup.py" in name_lower:
                entry_points["setup"] = file.path
            elif "dockerfile" in name_lower:
                entry_points["docker"] = file.path

        return entry_points

    def _detect_ports(self, files: List[ExtractedFile]) -> List[int]:
        """Detect ports used by the application from file contents."""
        ports = []
        port_patterns = [
            r"port\s*[=:]\s*(\d+)",
            r"PORT\s*[=:]\s*(\d+)",
            r"listen\(\s*(\d+)",
            r":(\d{4,5})",  # Common port format
        ]

        for file in files:
            for pattern in port_patterns:
                matches = re.findall(pattern, file.content)
                for match in matches:
                    try:
                        port = int(match)
                        if MIN_VALID_PORT <= port <= MAX_VALID_PORT:  # Valid port range
                            ports.append(port)
                    except ValueError:
                        continue

        return sorted(list(set(ports)))

    def _parse_build_instructions(
        self, instructions_data: List[Any]
    ) -> List[BuildInstruction]:
        """Parse build instructions from various formats."""
        instructions = []

        for i, instruction in enumerate(instructions_data):
            if isinstance(instruction, str):
                # Simple string command
                instructions.append(
                    BuildInstruction(
                        step=i + 1,
                        command=instruction,
                        description=f"Step {i + 1}",
                    )
                )
            elif isinstance(instruction, dict):
                # Structured instruction
                instructions.append(
                    BuildInstruction(
                        step=instruction.get("step", i + 1),
                        command=instruction["command"],
                        description=instruction.get("description", f"Step {i + 1}"),
                        working_directory=instruction.get("working_directory"),
                        environment_vars=instruction.get("environment_vars", {}),
                        is_optional=instruction.get("optional", False),
                    )
                )

        return instructions

    def _validate_application_structure(self, files: List[ExtractedFile]) -> bool:
        """Validate that the application structure makes sense."""
        if not files:
            return False

        # Check for obvious structural issues
        paths = [file.path for file in files]

        # Should not have duplicate paths
        if len(paths) != len(set(paths)):
            return False

        # Should have at least one entry point or main file
        has_main = any(
            path.lower() in ["main.py", "app.py", "index.js", "main.js", "index.html"]
            for path in paths
        )

        return (
            has_main or len(files) >= MIN_FILES_FOR_MULTI_FILE_APP
        )  # Or just multiple files

    def _get_extension_for_language(self, language: str) -> str:
        """Get file extension for a language."""
        extensions = {
            "python": ".py",
            "javascript": ".js",
            "typescript": ".ts",
            "html": ".html",
            "css": ".css",
            "json": ".json",
            "yaml": ".yml",
            "toml": ".toml",
            "markdown": ".md",
            "shell": ".sh",
            "bash": ".sh",
            "sql": ".sql",
        }
        return extensions.get(language.lower(), ".txt")

    def _is_executable_file(self, path: str) -> bool:
        """Check if file should be executable."""
        return (
            path.lower().endswith((".sh", ".bash", ".py"))
            or "bin/" in path.lower()
            or path.lower().startswith("run")
        )


def create_application_response_parser() -> ApplicationResponseParser:
    """Factory function to create a configured application response parser."""
    return ApplicationResponseParser()

"""
Tests for LLM response parsing and application extraction functionality.
"""

import json

import pytest

from repodiff.llm.models import (
    ExtractedFile,
    FileType,
    GenerationResponse,
)
from repodiff.llm.response_parser import ApplicationResponseParser


@pytest.fixture
def sample_generation_response():
    """Create a sample generation response for testing."""
    return GenerationResponse(
        generated_text="",  # Will be set by individual tests
        model_used="codellama",
        prompt_tokens=100,
        completion_tokens=500,
        total_duration_ms=2500.0,
        context_used={"application_type": "web"},
    )


@pytest.fixture
def response_parser():
    """Create a response parser instance."""
    return ApplicationResponseParser()


class TestApplicationResponseParser:
    """Test cases for ApplicationResponseParser."""

    def test_parse_markdown_code_blocks(
        self, response_parser, sample_generation_response
    ):
        """Test parsing markdown response with code blocks and file paths."""
        markdown_response = """
# My Web Application

Here's a simple web application:

```python file: app.py
from flask import Flask

app = Flask(__name__)

@app.route('/')
def hello():
    return "Hello World!"

if __name__ == '__main__':
    app.run(debug=True)
```

```html file: templates/index.html
<!DOCTYPE html>
<html>
<head>
    <title>My App</title>
</head>
<body>
    <h1>Welcome to My App</h1>
</body>
</html>
```

```json file: requirements.txt
flask==2.3.0
```
        """

        sample_generation_response.generated_text = markdown_response
        result = response_parser.parse_application_response(sample_generation_response)

        assert result.parsing_success
        assert result.extracted_application is not None
        assert result.extracted_application.total_files == 3

        # Check individual files
        app_file = result.extracted_application.get_file_by_path("app.py")
        assert app_file is not None
        assert app_file.file_type == FileType.PYTHON
        assert "Flask" in app_file.content

        html_file = result.extracted_application.get_file_by_path(
            "templates/index.html"
        )
        assert html_file is not None
        assert html_file.file_type == FileType.HTML

        req_file = result.extracted_application.get_file_by_path("requirements.txt")
        assert req_file is not None
        assert "flask" in req_file.content

    def test_parse_structured_json_response(
        self, response_parser, sample_generation_response
    ):
        """Test parsing structured JSON response format."""
        json_data = {
            "metadata": {
                "name": "my-cli-tool",
                "description": "A simple CLI tool",
                "type": "cli",
                "version": "1.0.0",
                "dependencies": {"pip": ["click", "requests"]},
            },
            "files": [
                {
                    "path": "main.py",
                    "content": (
                        "import click\n\n@click.command()\ndef hello():\n"
                        "    click.echo('Hello World!')\n\n"
                        "if __name__ == '__main__':\n    hello()"
                    ),
                    "language": "python",
                },
                {
                    "path": "requirements.txt",
                    "content": "click==8.1.0\nrequests==2.31.0",
                },
            ],
        }

        json_response = f"```json\n{json.dumps(json_data, indent=2)}\n```"
        sample_generation_response.generated_text = json_response
        result = response_parser.parse_application_response(
            sample_generation_response, "cli"
        )

        assert result.parsing_success
        assert result.extracted_application is not None
        assert result.extracted_application.total_files == 2
        assert result.extracted_application.metadata.name == "my-cli-tool"
        assert result.extracted_application.metadata.application_type == "cli"

        # Check dependencies
        main_file = result.extracted_application.get_file_by_path("main.py")
        assert main_file is not None
        assert "click" in main_file.dependencies

    def test_parse_code_blocks_without_paths(
        self, response_parser, sample_generation_response
    ):
        """Test parsing code blocks without explicit file paths."""
        response_text = """
Here's your application:

```python
def main():
    print("Hello World!")

if __name__ == "__main__":
    main()
```

```html
<!DOCTYPE html>
<html>
<body>
    <h1>Hello World</h1>
</body>
</html>
```
        """

        sample_generation_response.generated_text = response_text
        result = response_parser.parse_application_response(sample_generation_response)

        assert result.parsing_success
        assert result.extracted_application is not None
        assert result.extracted_application.total_files == 2

        # Should generate default file names
        files = result.extracted_application.files
        assert any(file.path.endswith(".py") for file in files)
        assert any(file.path.endswith(".html") for file in files)

    def test_dependency_extraction_python(self, response_parser):
        """Test dependency extraction from Python code."""
        python_content = """
import os
import sys
from flask import Flask, render_template
from requests import get
import click
        """

        dependencies = response_parser._extract_dependencies_from_content(
            python_content, FileType.PYTHON
        )

        expected_deps = ["os", "sys", "flask", "requests", "click"]
        assert all(dep in dependencies for dep in expected_deps)

    def test_dependency_extraction_javascript(self, response_parser):
        """Test dependency extraction from JavaScript code."""
        js_content = """
const express = require('express');
const axios = require('axios');
import React from 'react';
import { useState } from 'react';
        """

        dependencies = response_parser._extract_dependencies_from_content(
            js_content, FileType.JAVASCRIPT
        )

        expected_deps = ["express", "axios", "react"]
        assert all(dep in dependencies for dep in expected_deps)

    def test_file_type_detection(self, response_parser):
        """Test file type detection based on path and content."""
        # Test extension-based detection
        assert response_parser._detect_file_type("app.py", "") == FileType.PYTHON
        assert response_parser._detect_file_type("index.html", "") == FileType.HTML
        assert response_parser._detect_file_type("style.css", "") == FileType.CSS
        assert response_parser._detect_file_type("package.json", "") == FileType.JSON

        # Test content-based detection
        html_content = "<!DOCTYPE html><html><body></body></html>"
        assert (
            response_parser._detect_file_type("unknown", html_content) == FileType.HTML
        )

        python_content = "def main():\n    import os\n    pass"
        assert (
            response_parser._detect_file_type("unknown", python_content)
            == FileType.PYTHON
        )

        json_content = '{"name": "test", "version": "1.0.0"}'
        assert (
            response_parser._detect_file_type("unknown", json_content) == FileType.JSON
        )

    def test_entry_point_detection(self, response_parser):
        """Test detection of application entry points."""
        files = [
            ExtractedFile(
                path="main.py",
                content="if __name__ == '__main__': pass",
                file_type=FileType.PYTHON,
            ),
            ExtractedFile(
                path="app.js",
                content="const app = express(); app.listen(3000);",
                file_type=FileType.JAVASCRIPT,
            ),
            ExtractedFile(
                path="utils.py",
                content="def helper(): pass",
                file_type=FileType.PYTHON,
            ),
        ]

        entry_points = response_parser._detect_entry_points(files)
        assert "main" in entry_points
        assert entry_points["main"] in ["main.py", "app.js"]

    def test_port_detection(self, response_parser):
        """Test detection of ports from application code."""
        files = [
            ExtractedFile(
                path="server.py",
                content="app.run(port=5000, debug=True)",
                file_type=FileType.PYTHON,
            ),
            ExtractedFile(
                path="config.js",
                content="const PORT = 3000;\napp.listen(PORT);",
                file_type=FileType.JAVASCRIPT,
            ),
        ]

        ports = response_parser._detect_ports(files)
        assert 5000 in ports
        assert 3000 in ports

    def test_application_structure_validation(self, response_parser):
        """Test validation of application structure."""
        # Valid structure with main file
        valid_files = [
            ExtractedFile(
                path="main.py",
                content="print('hello')",
                file_type=FileType.PYTHON,
            ),
            ExtractedFile(
                path="config.json",
                content='{"debug": true}',
                file_type=FileType.JSON,
            ),
        ]
        assert response_parser._validate_application_structure(valid_files)

        # Valid structure with multiple files (no main)
        multi_files = [
            ExtractedFile(
                path="utils.py", content="def helper(): pass", file_type=FileType.PYTHON
            ),
            ExtractedFile(
                path="models.py", content="class Model: pass", file_type=FileType.PYTHON
            ),
            ExtractedFile(
                path="views.py", content="def view(): pass", file_type=FileType.PYTHON
            ),
            ExtractedFile(
                path="config.py", content="DEBUG = True", file_type=FileType.PYTHON
            ),
        ]
        assert response_parser._validate_application_structure(multi_files)

        # Invalid: empty file list
        assert not response_parser._validate_application_structure([])

        # Invalid: single non-main file
        single_file = [
            ExtractedFile(
                path="utils.py", content="def helper(): pass", file_type=FileType.PYTHON
            )
        ]
        assert not response_parser._validate_application_structure(single_file)

    def test_parsing_fallback_strategies(
        self, response_parser, sample_generation_response
    ):
        """Test that parser tries multiple strategies and falls back gracefully."""
        # Response that should fail JSON parsing but succeed with markdown parsing
        response_text = """
This is not JSON but has code blocks:

```python
print("Hello World!")
```
        """

        sample_generation_response.generated_text = response_text
        result = response_parser.parse_application_response(sample_generation_response)

        assert result.parsing_success
        assert result.extracted_application is not None
        assert len(result.parsing_errors) > 0  # Should have some failed strategy errors
        assert (
            "code blocks only parsing used"
            in result.extracted_application.parsing_warnings[0]
        )

    def test_empty_response_handling(self, response_parser, sample_generation_response):
        """Test handling of empty or invalid responses."""
        sample_generation_response.generated_text = ""
        result = response_parser.parse_application_response(sample_generation_response)

        assert not result.parsing_success
        assert result.extracted_application is None
        assert len(result.parsing_errors) > 0

    def test_malformed_json_handling(self, response_parser, sample_generation_response):
        """Test handling of malformed JSON responses."""
        malformed_json = """
```json
{
    "name": "test",
    "files": [
        {
            "path": "main.py"
            "content": "print('hello')"  // Missing comma, invalid JSON
        }
    ]
}
```
        """

        sample_generation_response.generated_text = malformed_json
        result = response_parser.parse_application_response(sample_generation_response)

        # Should fall back to other parsing strategies
        assert "structured_json" in str(result.parsing_errors)

    def test_confidence_scoring(self, response_parser, sample_generation_response):
        """Test that confidence scores are assigned appropriately."""
        # High confidence: structured JSON
        json_response = """
```json
{
    "metadata": {"name": "test-app", "type": "web"},
    "files": [{"path": "main.py", "content": "print('hello')"}]
}
```
        """
        sample_generation_response.generated_text = json_response
        result = response_parser.parse_application_response(sample_generation_response)
        assert result.extracted_application.extraction_confidence == 0.9

        # Medium confidence: markdown sections
        markdown_response = """
# My App

```python file: main.py
print("hello")
```
        """
        sample_generation_response.generated_text = markdown_response
        result = response_parser.parse_application_response(sample_generation_response)
        assert result.extracted_application.extraction_confidence == 0.8

        # Lower confidence: code blocks only
        code_only_response = """
```python
print("hello")
```
        """
        sample_generation_response.generated_text = code_only_response
        result = response_parser.parse_application_response(sample_generation_response)
        assert result.extracted_application.extraction_confidence == 0.6


class TestExtractedFileValidation:
    """Test cases for ExtractedFile model validation."""

    def test_path_normalization(self):
        """Test that file paths are normalized properly."""
        # Absolute path should be made relative
        file = ExtractedFile(
            path="/absolute/path/file.py",
            content="print('hello')",
            file_type=FileType.PYTHON,
        )
        assert not file.path.startswith("/")
        assert file.path == "absolute/path/file.py"

        # Windows paths should be normalized to forward slashes
        file = ExtractedFile(
            path="src\\main\\app.py",
            content="print('hello')",
            file_type=FileType.PYTHON,
        )
        assert file.path == "src/main/app.py"

    def test_empty_content_validation(self):
        """Test that empty content is rejected."""
        with pytest.raises(ValueError, match="File content cannot be empty"):
            ExtractedFile(
                path="empty.py",
                content="",
                file_type=FileType.PYTHON,
            )

        with pytest.raises(ValueError, match="File content cannot be empty"):
            ExtractedFile(
                path="whitespace.py",
                content="   \n\t  ",
                file_type=FileType.PYTHON,
            )


class TestApplicationMetadataExtraction:
    """Test cases for application metadata extraction."""

    def test_metadata_from_package_json(self, response_parser):
        """Test extraction of metadata from package.json content."""
        package_json_content = """
{
    "name": "my-awesome-app",
    "version": "2.1.0",
    "description": "An awesome web application",
    "dependencies": {
        "express": "^4.18.0",
        "lodash": "^4.17.21"
    },
    "devDependencies": {
        "jest": "^29.0.0"
    }
}
        """

        files = [
            ExtractedFile(
                path="package.json",
                content=package_json_content,
                file_type=FileType.JSON,
                dependencies=["express", "lodash", "jest"],
            )
        ]

        metadata = response_parser._build_application_metadata({}, files, "web")
        assert metadata.dependencies["npm"] == ["express", "lodash", "jest"]

    def test_build_instructions_parsing(self, response_parser):
        """Test parsing of build instructions from various formats."""
        # String format
        string_instructions = ["npm install", "npm run build", "npm start"]
        instructions = response_parser._parse_build_instructions(string_instructions)

        assert len(instructions) == 3
        assert instructions[0].command == "npm install"
        assert instructions[1].step == 2

        # Dict format
        dict_instructions = [
            {
                "command": "pip install -r requirements.txt",
                "description": "Install Python dependencies",
                "working_directory": ".",
                "optional": False,
            },
            {
                "step": 2,
                "command": "python manage.py migrate",
                "description": "Run database migrations",
            },
        ]
        instructions = response_parser._parse_build_instructions(dict_instructions)

        assert len(instructions) == 2
        assert instructions[0].description == "Install Python dependencies"
        assert not instructions[0].is_optional
        assert instructions[1].step == 2

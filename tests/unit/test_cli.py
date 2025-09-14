"""
Unit tests for CLI functionality.
"""

import logging
from pathlib import Path
from unittest.mock import patch

from click.testing import CliRunner

from repodiff.cli.main import cli, setup_logging


class TestSetupLogging:
    """Test logging configuration."""

    def test_setup_logging_verbose(self, caplog):
        """Test verbose logging setup."""
        with caplog.at_level(logging.DEBUG):
            setup_logging(verbose=True)

            # Test that debug level is configured
            logger = logging.getLogger(__name__)
            logger.debug("test debug message")

            assert any(
                "test debug message" in record.message for record in caplog.records
            )

    def test_setup_logging_normal(self, caplog):
        """Test normal logging setup."""
        with caplog.at_level(logging.INFO):
            setup_logging(verbose=False)

            # Test that info level is configured
            logger = logging.getLogger(__name__)
            logger.info("test info message")

            info_messages = [
                record
                for record in caplog.records
                if "test info message" in record.message
            ]
            assert len(info_messages) > 0


class TestCliMain:
    """Test main CLI functionality."""

    def setup_method(self):
        """Set up test runner."""
        self.runner = CliRunner()

    def test_cli_version(self):
        """Test version option."""
        result = self.runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "version" in result.output.lower()

    def test_cli_help(self):
        """Test help output."""
        result = self.runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "Repo Diffusion" in result.output
        assert "generate" in result.output
        assert "refine" in result.output
        assert "plugins" in result.output

    def test_cli_verbose_flag(self):
        """Test verbose flag propagation."""
        result = self.runner.invoke(cli, ["--verbose", "plugins"])
        assert result.exit_code == 0
        # Should show plugin information with verbose enabled


class TestGenerateCommand:
    """Test generate command functionality."""

    def setup_method(self):
        """Set up test runner."""
        self.runner = CliRunner()

    def test_generate_help(self):
        """Test generate command help."""
        result = self.runner.invoke(cli, ["generate", "--help"])
        assert result.exit_code == 0
        assert "Generate an application" in result.output
        assert "requirements_file" in result.output.lower()
        assert "--type" in result.output
        assert "--dry-run" in result.output
        assert "--output" in result.output

    def test_generate_missing_file(self):
        """Test generate with missing requirements file."""
        with self.runner.isolated_filesystem():
            result = self.runner.invoke(cli, ["generate", "nonexistent.md"])
            assert result.exit_code != 0
            assert "does not exist" in result.output

    def test_generate_with_existing_file(self):
        """Test generate with valid requirements file."""
        with self.runner.isolated_filesystem():
            # Create a requirements file that will successfully detect an application type
            Path("requirements.md").write_text(
                "# Web Application Requirements\n"
                "Build a web application with user registration, login, "
                "and a dashboard for managing tasks. The app should have "
                "a React frontend and FastAPI backend."
            )

            result = self.runner.invoke(cli, ["generate", "requirements.md"])
            assert result.exit_code == 0
            assert "Generating application from requirements.md" in result.output
            assert "Project generation logic not yet implemented" in result.output

    def test_generate_with_app_type(self):
        """Test generate with application type specified."""
        with self.runner.isolated_filesystem():
            Path("requirements.md").write_text("# Test Requirements")

            result = self.runner.invoke(
                cli, ["generate", "requirements.md", "--type", "webapp"]
            )
            assert result.exit_code == 0
            assert "not yet implemented" in result.output

    def test_generate_invalid_app_type(self):
        """Test generate with invalid application type."""
        with self.runner.isolated_filesystem():
            Path("requirements.md").write_text("# Test Requirements")

            result = self.runner.invoke(
                cli, ["generate", "requirements.md", "--type", "invalid"]
            )
            assert result.exit_code != 0
            assert "Invalid value" in result.output

    def test_generate_dry_run(self):
        """Test generate with dry run flag."""
        with self.runner.isolated_filesystem():
            Path("requirements.md").write_text("# Test Requirements")

            result = self.runner.invoke(
                cli, ["generate", "requirements.md", "--dry-run"]
            )
            assert result.exit_code == 0

    def test_generate_with_output_directory(self):
        """Test generate with custom output directory."""
        with self.runner.isolated_filesystem():
            Path("requirements.md").write_text("# Test Requirements")

            result = self.runner.invoke(
                cli, ["generate", "requirements.md", "--output", "custom_output"]
            )
            assert result.exit_code == 0

    @patch("click.confirm")
    def test_generate_existing_output_directory_confirmed(self, mock_confirm):
        """Test generate with existing output directory - user confirms."""
        mock_confirm.return_value = True

        with self.runner.isolated_filesystem():
            Path("requirements.md").write_text("# Test Requirements")
            Path("existing_output").mkdir()

            result = self.runner.invoke(
                cli, ["generate", "requirements.md", "--output", "existing_output"]
            )
            assert result.exit_code == 0
            mock_confirm.assert_called_once()

    @patch("click.confirm")
    def test_generate_existing_output_directory_cancelled(self, mock_confirm):
        """Test generate with existing output directory - user cancels."""
        mock_confirm.return_value = False

        with self.runner.isolated_filesystem():
            Path("requirements.md").write_text("# Test Requirements")
            Path("existing_output").mkdir()

            result = self.runner.invoke(
                cli, ["generate", "requirements.md", "--output", "existing_output"]
            )
            assert result.exit_code == 0
            assert "cancelled" in result.output


class TestRefineCommand:
    """Test refine command functionality."""

    def setup_method(self):
        """Set up test runner."""
        self.runner = CliRunner()

    def test_refine_help(self):
        """Test refine command help."""
        result = self.runner.invoke(cli, ["refine", "--help"])
        assert result.exit_code == 0
        assert "Continue refinement" in result.output
        assert "project_path" in result.output.lower()
        assert "--max-iterations" in result.output
        assert "--quality-threshold" in result.output

    def test_refine_missing_directory(self):
        """Test refine with missing project directory."""
        with self.runner.isolated_filesystem():
            result = self.runner.invoke(cli, ["refine", "nonexistent_project"])
            assert result.exit_code != 0

    def test_refine_with_existing_directory(self):
        """Test refine with valid project directory."""
        with self.runner.isolated_filesystem():
            Path("test_project").mkdir()

            result = self.runner.invoke(cli, ["refine", "test_project"])
            assert result.exit_code == 0
            assert "Refining project at test_project" in result.output
            assert "not yet implemented" in result.output

    def test_refine_not_directory(self):
        """Test refine with file instead of directory."""
        with self.runner.isolated_filesystem():
            Path("not_a_directory.txt").write_text("test")

            result = self.runner.invoke(cli, ["refine", "not_a_directory.txt"])
            assert result.exit_code == 1
            assert "not a directory" in result.output

    def test_refine_with_options(self):
        """Test refine with custom options."""
        with self.runner.isolated_filesystem():
            Path("test_project").mkdir()

            result = self.runner.invoke(
                cli,
                [
                    "refine",
                    "test_project",
                    "--max-iterations",
                    "5",
                    "--quality-threshold",
                    "0.8",
                ],
            )
            assert result.exit_code == 0

    def test_refine_invalid_quality_threshold(self):
        """Test refine with invalid quality threshold."""
        with self.runner.isolated_filesystem():
            Path("test_project").mkdir()

            result = self.runner.invoke(
                cli, ["refine", "test_project", "--quality-threshold", "1.5"]
            )
            assert result.exit_code == 1
            assert "must be between 0.0 and 1.0" in result.output

    def test_refine_invalid_max_iterations(self):
        """Test refine with invalid max iterations."""
        with self.runner.isolated_filesystem():
            Path("test_project").mkdir()

            result = self.runner.invoke(
                cli, ["refine", "test_project", "--max-iterations", "0"]
            )
            assert result.exit_code == 1
            assert "must be at least 1" in result.output


class TestPluginsCommand:
    """Test plugins command functionality."""

    def setup_method(self):
        """Set up test runner."""
        self.runner = CliRunner()

    def test_plugins_help(self):
        """Test plugins command help."""
        result = self.runner.invoke(cli, ["plugins", "--help"])
        assert result.exit_code == 0
        assert "List available" in result.output
        assert "--verbose" in result.output

    def test_plugins_basic_output(self):
        """Test plugins command basic output."""
        result = self.runner.invoke(cli, ["plugins"])
        assert result.exit_code == 0
        assert "Available Application Type Plugins" in result.output
        assert "webapp" in result.output
        assert "cli" in result.output
        assert "library" in result.output
        assert "game" in result.output

    def test_plugins_verbose_output(self):
        """Test plugins command verbose output."""
        result = self.runner.invoke(cli, ["plugins", "--verbose"])
        assert result.exit_code == 0
        assert "Status:" in result.output
        assert "Features:" in result.output

    def test_plugins_global_verbose(self):
        """Test plugins inheriting global verbose setting."""
        result = self.runner.invoke(cli, ["--verbose", "plugins"])
        assert result.exit_code == 0
        assert "Status:" in result.output
        assert "Features:" in result.output


class TestIntegration:
    """Integration tests for CLI components."""

    def setup_method(self):
        """Set up test runner."""
        self.runner = CliRunner()

    def test_cli_commands_exist(self):
        """Test that all expected commands exist."""
        result = self.runner.invoke(cli, ["--help"])
        assert result.exit_code == 0

        expected_commands = ["generate", "refine", "plugins"]
        for command in expected_commands:
            assert command in result.output

    def test_verbose_flag_consistency(self):
        """Test that verbose flag works consistently across commands."""
        with self.runner.isolated_filesystem():
            Path("test.md").write_text("# Test")
            Path("test_dir").mkdir()

            # Test verbose with generate
            result = self.runner.invoke(cli, ["--verbose", "generate", "test.md"])
            assert result.exit_code == 0

            # Test verbose with refine
            result = self.runner.invoke(cli, ["--verbose", "refine", "test_dir"])
            assert result.exit_code == 0

            # Test verbose with plugins
            result = self.runner.invoke(cli, ["--verbose", "plugins"])
            assert result.exit_code == 0

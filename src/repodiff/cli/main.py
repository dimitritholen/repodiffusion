"""
Main CLI entry point for Repo Diffusion.
"""

import logging
import sys
from pathlib import Path
from typing import Optional

import click

from repodiff import __version__
from repodiff.registry import ApplicationStatus, get_registry
from repodiff.requirements.exceptions import RequirementsParsingError
from repodiff.requirements.service import RequirementsAnalysisService

# Constants for display limits and thresholds
CONFIDENCE_THRESHOLD = 0.6  # Minimum confidence to show type detection warning
MAX_FEATURES_DISPLAY = 5  # Maximum features to show before truncating
MAX_KEYWORDS_DISPLAY = 10  # Maximum keywords to show before truncating


def setup_logging(verbose: bool) -> None:
    """Configure logging based on verbosity level."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


@click.group()
@click.version_option(version=__version__)
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose output")
@click.pass_context
def cli(ctx: click.Context, verbose: bool) -> None:
    """
    Repo Diffusion - Local-First Application Generation System.

    Generate complete, working applications from Product Requirements
    Documents (PRDs)
    through iterative AI-driven refinement using oracle validation.
    """
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose
    setup_logging(verbose)


@cli.command()
@click.argument("requirements_file", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--type",
    "app_type",
    type=click.Choice(get_registry().get_all_type_names(), case_sensitive=False),
    help="Application type to generate",
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Show what would be generated without creating files",
)
@click.option(
    "--output",
    "-o",
    type=click.Path(path_type=Path),
    help="Output directory for generated project",
)
@click.pass_context
def generate(  # noqa: PLR0912, PLR0915
    ctx: click.Context,
    requirements_file: Path,
    app_type: Optional[str],
    dry_run: bool,
    output: Optional[Path],
) -> None:
    """
    Generate an application from requirements document.

    REQUIREMENTS_FILE: Path to the Product Requirements Document (PRD) file.
    This can be a markdown, text, or other document format containing
    the specifications for your application.
    """
    logger = logging.getLogger(__name__)
    verbose = ctx.obj.get("verbose", False)

    if verbose:
        logger.info(f"Generating application from {requirements_file}")
        if app_type:
            logger.info(f"Application type: {app_type}")
        if dry_run:
            logger.info("Dry run mode - no files will be created")
        if output:
            logger.info(f"Output directory: {output}")
    else:
        click.echo(f"Generating application from {requirements_file.name}")

    # Validate requirements file
    if not requirements_file.exists():
        click.echo(
            f"Error: Requirements file '{requirements_file}' does not exist.",
            err=True,
        )
        sys.exit(1)

    # Set default output directory if not provided
    if output is None:
        output = Path.cwd() / "generated_project"
        if verbose:
            logger.info(f"Using default output directory: {output}")

    # Validate output directory
    if (
        output.exists()
        and not dry_run
        and not click.confirm(f"Output directory '{output}' exists. Continue?")
    ):
        click.echo("Generation cancelled.")
        return

    # Initialize requirements analysis service
    requirements_service = RequirementsAnalysisService()

    try:
        # Read and analyze requirements file
        prd_content = requirements_file.read_text(encoding="utf-8")
        if verbose:
            logger.info("Analyzing requirements document...")

        requirements = requirements_service.analyze_requirements(prd_content)

        # Determine application type (explicit or detected)
        final_app_type = app_type
        if app_type:
            # Explicit type specified
            if verbose:
                logger.info(f"Using explicit application type: {app_type}")
            click.echo(f"Application type: {app_type} (explicit)")

            # Validate that explicit type matches detected type reasonably
            if (
                requirements.application_type
                and requirements.application_type != app_type
            ):
                type_scores = requirements_service.get_application_type_scores(
                    prd_content
                )
                detected_confidence = next(
                    (
                        score.confidence
                        for score in type_scores
                        if score.app_type == requirements.application_type
                    ),
                    0.0,
                )
                if detected_confidence > CONFIDENCE_THRESHOLD:
                    click.echo(
                        f"Note: Auto-detected type "
                        f"'{requirements.application_type}' "
                        f"(confidence: {detected_confidence:.2f}) differs from "
                        "specified type"
                    )
        # Auto-detect application type
        elif requirements.application_type:
            final_app_type = requirements.application_type
            if verbose:
                logger.info(f"Auto-detected application type: {final_app_type}")

            # Show detection confidence
            type_scores = requirements_service.get_application_type_scores(prd_content)
            top_score = type_scores[0] if type_scores else None
            if top_score:
                confidence_text = f" (confidence: {top_score.confidence:.2f})"
                click.echo(
                    f"Application type: {final_app_type} "
                    f"(auto-detected{confidence_text})"
                )

                if verbose and len(type_scores) > 1:
                    click.echo("Other possible types:")
                    for score in type_scores[1:3]:  # Show top 2 alternatives
                        click.echo(f"  - {score.app_type}: {score.confidence:.2f}")
            else:
                click.echo(f"Application type: {final_app_type} (auto-detected)")
        else:
            click.echo(
                "Warning: Could not determine application type from " "requirements",
                err=True,
            )
            if not dry_run:
                click.echo("Consider using --type to specify explicitly", err=True)
                return

        # Show requirements summary
        if verbose:
            click.echo("\nRequirements Summary:")
            click.echo(f"Features: {len(requirements.features)} identified")
            click.echo(f"Constraints: {len(requirements.constraints)} identified")

            if requirements.features:
                click.echo("Key features:")
                for feature in requirements.features[:MAX_FEATURES_DISPLAY]:
                    click.echo(f"  - {feature}")
                if len(requirements.features) > MAX_FEATURES_DISPLAY:
                    remaining_count = len(requirements.features) - MAX_FEATURES_DISPLAY
                    click.echo(f"  ... and {remaining_count} more")

        # Prepare for generation
        if dry_run:
            click.echo(
                f"\n[DRY RUN] Would generate {final_app_type} application at: "
                f"{output}"
            )
            click.echo("[OK] Requirements analysis complete")
            return

        # TODO: Implement actual project generation based on application type
        click.echo("\n[OK] Requirements analyzed successfully")
        click.echo(f"Ready to generate {final_app_type} application at: {output}")
        click.echo("[PENDING] Project generation logic not yet implemented")

    except RequirementsParsingError as e:
        click.echo(f"Error parsing requirements: {e}", err=True)
        if verbose:
            logger.exception("Requirements parsing failed")
        sys.exit(1)
    except Exception as e:
        click.echo(f"Unexpected error during analysis: {e}", err=True)
        if verbose:
            logger.exception("Unexpected error in requirements analysis")
        sys.exit(1)


@cli.command()
@click.argument("project_path", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--max-iterations",
    type=int,
    default=10,
    help="Maximum refinement iterations (default: 10)",
)
@click.option(
    "--quality-threshold",
    type=float,
    default=0.95,
    help="Quality threshold for completion (default: 0.95)",
)
@click.pass_context
def refine(
    ctx: click.Context,
    project_path: Path,
    max_iterations: int,
    quality_threshold: float,
) -> None:
    """
    Continue refinement of existing project.

    PROJECT_PATH: Path to the existing project directory to refine.
    The project must have been previously generated by Repo Diffusion
    or follow the expected project structure.
    """
    logger = logging.getLogger(__name__)
    verbose = ctx.obj.get("verbose", False)

    if verbose:
        logger.info(f"Refining project at {project_path}")
        logger.info(f"Max iterations: {max_iterations}")
        logger.info(f"Quality threshold: {quality_threshold}")
    else:
        click.echo(f"Refining project at {project_path.name}")

    # Validate project directory
    if not project_path.is_dir():
        click.echo(f"Error: '{project_path}' is not a directory.", err=True)
        sys.exit(1)

    # Validate quality threshold
    if not 0.0 <= quality_threshold <= 1.0:
        click.echo("Error: Quality threshold must be between 0.0 and 1.0.", err=True)
        sys.exit(1)

    # Validate max iterations
    if max_iterations < 1:
        click.echo("Error: Maximum iterations must be at least 1.", err=True)
        sys.exit(1)

    # TODO: Implement refinement logic
    click.echo("[ERROR] Project refinement not yet implemented")
    if verbose:
        logger.debug("Refinement logic placeholder - implementation pending")


@cli.command()
@click.option("--verbose", "-v", is_flag=True, help="Show detailed plugin information")
@click.option(
    "--status",
    type=click.Choice(["available", "planned", "experimental", "deprecated", "future"]),
    help="Filter by plugin status",
)
@click.pass_context
def plugins(
    ctx: click.Context, verbose: bool, status: Optional[str] = None
) -> None:  # noqa: PLR0912, PLR0915
    """List available application type plugins."""
    logger = logging.getLogger(__name__)
    global_verbose = ctx.obj.get("verbose", False)
    show_verbose = verbose or global_verbose

    if show_verbose:
        logger.info("Listing available application plugins")

    registry = get_registry()

    # Get application types from registry
    if status:
        status_enum = ApplicationStatus(status)
        app_types = registry.list_by_status(status_enum)
    else:
        app_types = registry.list_all()

    if not app_types:
        if status:
            click.echo(f"No application types found with status: {status}")
        else:
            click.echo("No application types found")
        return

    click.echo("Available Application Type Plugins:")
    if status:
        click.echo(f"(Filtered by status: {status})")
    click.echo()

    for app_type in app_types:
        # Map status to display symbols
        status_symbol = {
            "available": "[AVAILABLE]",
            "planned": "[PLANNED]",
            "experimental": "[EXPERIMENTAL]",
            "deprecated": "[DEPRECATED]",
            "future": "[FUTURE]",
        }.get(app_type.status.value, "[UNKNOWN]")

        click.echo(f"  {status_symbol} {app_type.name:<12} - {app_type.description}")

        if show_verbose:
            click.echo(f"    Display Name: {app_type.display_name}")
            click.echo(f"    Status: {app_type.status.value.title()}")

            if app_type.supported_languages:
                languages = ", ".join(app_type.supported_languages)
                click.echo(f"    Languages: {languages}")

            if app_type.keywords:
                keywords = ", ".join(app_type.keywords[:MAX_KEYWORDS_DISPLAY])
                if len(app_type.keywords) > MAX_KEYWORDS_DISPLAY:
                    extra_count = len(app_type.keywords) - MAX_KEYWORDS_DISPLAY
                    keywords += f" (+{extra_count} more)"
                click.echo(f"    Keywords: {keywords}")

            if app_type.features:
                click.echo("    Features:")
                for feature in app_type.features[:MAX_FEATURES_DISPLAY]:
                    click.echo(f"      - {feature}")
                if len(app_type.features) > MAX_FEATURES_DISPLAY:
                    remaining_features = len(app_type.features) - MAX_FEATURES_DISPLAY
                    click.echo(f"      ... and {remaining_features} more")

            if app_type.plugin_class:
                click.echo(f"    Plugin Class: {app_type.plugin_class}")

            click.echo()

    if not show_verbose:
        click.echo()
        click.echo("Use --verbose for detailed plugin information")
        click.echo(
            "Use --status to filter by status (available, planned, "
            "experimental, deprecated, future)"
        )

    # Show summary
    if show_verbose:
        total_count = len(registry.list_all())
        if status:
            click.echo(
                f"Showing {len(app_types)} of {total_count} total application " f"types"
            )
        else:
            click.echo(f"Total application types: {total_count}")

        # Show supported languages summary
        all_languages = registry.get_supported_languages()
        if all_languages:
            languages_str = ", ".join(sorted(all_languages))
            click.echo(f"Supported languages: {languages_str}")

    if global_verbose:
        logger.debug(f"Listed {len(app_types)} application types from registry")


if __name__ == "__main__":
    cli()

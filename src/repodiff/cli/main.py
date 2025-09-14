"""
Main CLI entry point for Repo Diffusion.
"""

import click

from repodiff import __version__


@click.group()
@click.version_option(version=__version__)
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose output")
@click.pass_context
def cli(ctx: click.Context, verbose: bool) -> None:
    """Repo Diffusion - Local-First Application Generation System."""
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose


@cli.command()
@click.argument("requirements_file", type=click.Path(exists=True))
@click.option(
    "--type", "app_type", help="Application type (webapp, cli, library, game)"
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Show what would be generated without creating files",
)
@click.option("--output", "-o", help="Output directory for generated project")
def generate(requirements_file: str, app_type: str, dry_run: bool, output: str) -> None:
    """Generate an application from requirements document."""
    click.echo(f"Generating application from {requirements_file}")
    if app_type:
        click.echo(f"Application type: {app_type}")
    if dry_run:
        click.echo("Dry run mode - no files will be created")
    if output:
        click.echo(f"Output directory: {output}")

    # TODO: Implement application generation logic
    click.echo("Application generation not yet implemented")


@cli.command()
@click.argument("project_path", type=click.Path(exists=True))
def refine(project_path: str) -> None:
    """Continue refinement of existing project."""
    click.echo(f"Refining project at {project_path}")

    # TODO: Implement refinement logic
    click.echo("Project refinement not yet implemented")


@cli.command()
def plugins() -> None:
    """List available application type plugins."""
    click.echo("Available plugins:")

    # TODO: Implement plugin listing
    click.echo("Plugin listing not yet implemented")


if __name__ == "__main__":
    cli()

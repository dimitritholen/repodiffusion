"""
Application type plugins for Repo Diffusion.

This module contains plugins for different application types:
- Web applications (React + FastAPI)
- CLI applications (Click/Typer)
- Libraries (standard Python package)
- Games (Pygame/Phaser)
"""

from repodiff.plugins.base import BaseApplicationPlugin

__all__ = ["BaseApplicationPlugin"]

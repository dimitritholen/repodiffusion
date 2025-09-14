"""
Core diffusion engine for Repo Diffusion.

This module implements the iterative refinement algorithm that progressively
improves generated applications through oracle-driven feedback loops.
"""

from repodiff.diffusion.engine import DiffusionEngine

__all__ = ["DiffusionEngine"]

"""
Repo Diffusion: Local-First Application Generation System

A diffusion model approach to software development that generates complete,
working applications from Product Requirements Documents (PRDs) through
iterative AI-driven refinement using oracle validation.
"""

__version__ = "0.1.0"
__author__ = "Repo Diffusion Team"
__email__ = "team@repodiffusion.dev"

from repodiff.core import (
    ApplicationPlugin,
    Oracle,
    ProjectStructure,
    QualityGate,
    Requirements,
)

__all__ = [
    "ApplicationPlugin",
    "Oracle",
    "ProjectStructure",
    "QualityGate",
    "Requirements",
    "__author__",
    "__email__",
    "__version__",
]

"""
Validation oracles for Repo Diffusion.

This module contains oracle implementations for:
- Test execution validation
- Type checking validation
- Code quality validation
- Security scanning validation
- Build validation
- Runtime validation
"""

from repodiff.oracles.base import BaseOracle

__all__ = ["BaseOracle"]

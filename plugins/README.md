# External Plugins

This directory contains external application type plugins for Repo Diffusion.

## Plugin Structure

Each plugin should implement the `ApplicationPlugin` interface:

```python
from repodiff.core import ApplicationPlugin, Requirements, ProjectStructure, Oracle, QualityGate
from typing import List

class MyApplicationPlugin(ApplicationPlugin):
    @property
    def name(self) -> str:
        return "myapp"

    def detect_requirements(self, prd_text: str) -> bool:
        # Return True if PRD matches this application type
        pass

    def generate_scaffold(self, requirements: Requirements) -> ProjectStructure:
        # Generate initial project structure
        pass

    def define_oracles(self, project: ProjectStructure) -> List[Oracle]:
        # Define validation oracles
        pass

    def get_quality_gates(self) -> List[QualityGate]:
        # Define quality gates
        pass
```

## Installation

Place your plugin files in the `external/` subdirectory and they will be automatically discovered by the plugin system.

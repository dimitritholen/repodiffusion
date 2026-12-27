> **Archived.** Built in September 2025, over two days, to explore whether ideas from diffusion models could drive iterative code generation with local LLMs. The experiment stopped early: most of the plan in `docs/todo.md` was never built. It is kept as a record of the idea and is not a working generator.

# Repo Diffusion

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Checked with mypy](http://www.mypy-lang.org/static/mypy_badge.svg)](http://mypy-lang.org/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Security: bandit](https://img.shields.io/badge/security-bandit-green.svg)](https://github.com/PyCQA/bandit)

**Local-First Application Generation System using Diffusion Model Principles**

Repo Diffusion was an experiment in generating applications from Product Requirements Documents (PRDs) through iterative AI-driven refinement using oracle validation. It does not generate working applications: the refinement steps in `src/repodiff/diffusion/engine.py` are placeholders.

## 🚀 Design Goals (not achieved)

- **Complete Application Generation**: Not just code snippets, but full applications
- **Local-First**: No cloud dependencies, works offline with local LLMs
- **Plugin Architecture**: Extensible for any application type
- **Oracle-Driven Quality**: Systematic validation ensures correctness
- **Iterative Refinement**: Progressive improvement until quality gates pass
- **Multiple Application Types**: Web apps, CLI tools, libraries, games

## 🏗️ Planned Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   CLI Client    │───▶│Diffusion Engine │───▶│Application Type │
└─────────────────┘    └─────────────────┘    │    Manager      │
                                │              └─────────────────┘
                                │                        │
                                ▼                        ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │Scaffold Generator│    │  Web App Plugin │
                       └─────────────────┘    │  CLI Plugin     │
                                │              │  Game Plugin    │
                                ▼              │  Library Plugin │
                       ┌─────────────────┐    └─────────────────┘
                       │   Local LLM     │              │
                       │   (Ollama)      │              ▼
                       └─────────────────┘    ┌─────────────────┐
                                              │ Oracle System   │
                                              │ Quality Gates   │
                                              │ Validation      │
                                              └─────────────────┘
```

## 📋 Development Status

**Phase 1: Foundation & Project Setup** ✅ **COMPLETED**

- [x] Create Python package structure with proper `__init__.py` files
- [x] Set up virtual environment with uv
- [x] Configure pyproject.toml with dependencies and project metadata
- [x] Set up development tools configuration (pytest, mypy, ruff, bandit)
- [x] Initialize Git repository with appropriate .gitignore
- [x] Create basic directory structure (src/, tests/, plugins/, docs/)

**Next Phase** (started, not finished): Core Infrastructure
- CLI System & Project Management
- Application Type Detection
- Local LLM Integration
- Plugin Management System

## 🛠️ Development Setup

### Prerequisites

- Python 3.8+
- uv (for virtual environment management)

### Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/dimitritholen/repodiffusion.git
   cd repodiffusion
   ```

2. **Set up virtual environment:**
   ```bash
   uv venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install development dependencies:**
   ```bash
   uv pip install -e ".[dev]"
   ```

4. **Set up pre-commit hooks:**
   ```bash
   pre-commit install
   ```

### Development Commands

```bash
# Run tests
pytest

# Type checking
mypy src/

# Linting
ruff check src/

# Security scanning
bandit -r src/

# Format code
ruff format src/

# Test CLI
python -c "from repodiff.cli import cli; cli(['--help'])"
```

## 🧪 Quality Targets (not verified)

- **Test Coverage**: ≥90% (currently building up from scaffolding)
- **Type Checking**: 100% with mypy strict mode
- **Code Quality**: Zero linting violations with ruff
- **Security**: No high-severity issues with bandit
- **Performance**: <30min simple apps, <2hr complex apps (target)

## 🏛️ Architecture Principles

- **SOLID Principles**: Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation, Dependency Inversion
- **Clean Architecture**: Clear separation of concerns and dependencies
- **Test-Driven Development**: Tests written first, implementation follows
- **Behavior-Driven Development**: Given-When-Then scenarios for features
- **Minimal Dependencies**: Essential packages only, no cloud services

## 📖 Usage (Planned)

```bash
# Generate application from PRD
repodiff generate my_project.md

# Specify application type
repodiff generate --type webapp requirements.txt

# Continue refinement of existing project
repodiff refine ./my_project

# List available plugins
repodiff plugins
```

## 🤝 Contributing

This project follows strict development standards:

1. All code must pass type checking, linting, and security scans
2. Test coverage must be ≥90%
3. Follow TDD/BDD methodologies
4. Use conventional commit messages
5. All changes must be approved by quality gates

## 📄 License

MIT License.

---

**Status**: Development stopped in September 2025

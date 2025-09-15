# Repo Diffusion: Simplified Product Requirements Document

**Version 2.0** | **September 2025** | **Local-First Application Generation**

---

## Executive Summary

### Vision
Create the first local, dependency-free system that applies diffusion model principles to complete software application development, enabling any project type (SaaS, CLI, game, library) to be built and refined iteratively from PRDs through AI-driven feedback loops until production quality.

### Core Innovation
**Repo Diffusion** treats application development like image diffusion: starting with a high-level scaffold and progressively refining through oracle-driven feedback until all quality gates pass. Unlike one-shot code generation that often produces incomplete results, our iterative approach builds complete, working applications.

### Key Principles
- **Local-First**: No cloud dependencies, works offline with local LLMs
- **Application-Agnostic**: Generate any type of software (web apps, CLIs, games, libraries)
- **Oracle-Driven**: Uses tests, type checking, and quality gates as objective feedback
- **Iterative Refinement**: Progressive improvement from scaffold to production code
- **Minimal Setup**: Single executable, no complex configuration
- **Open Source**: Free and transparent development

---

## Problem Statement

### The Fundamental Issue
Current AI coding tools generate incomplete applications or code fragments that fail 60-80% of the time. Developers still need to architect, implement, and debug most of the application themselves.

### Developer Pain Points
- Cannot generate complete, working applications from requirements
- AI tools provide code snippets, not full project implementations
- No systematic approach to ensure application completeness and quality
- Complex tooling setup and cloud dependencies
- Manual integration of AI-generated components

### Root Cause
AI tools treat code generation as isolated snippet creation instead of holistic application development with architectural coherence and iterative quality validation.

---

## Solution Overview

### The Application Diffusion Process

```
PRD/Requirements → Initial Scaffold → Iterative Refinement → Production Application
```

#### 1. Oracle Definition
Convert application requirements into machine-checkable validation signals:
- **Unit/Integration Tests**: Verify functionality works correctly
- **Type Checking**: Ensure type safety (mypy, tsc, etc.)
- **Linting**: Maintain code quality standards (ruff, eslint, etc.)
- **Security Scanning**: Detect vulnerabilities (bandit, semgrep)
- **Build Validation**: Ensure application compiles and packages
- **Runtime Testing**: Verify application actually runs

#### 2. Application Scaffolding
Generate complete project structure from requirements:
- **Project Architecture**: Directory layout, module organization
- **Core Components**: Main application logic, configuration, dependencies
- **Interface Definitions**: APIs, data models, type signatures
- **Test Infrastructure**: Test suites, mocking, validation frameworks
- **Build System**: Packaging, deployment, distribution setup
- **Documentation**: README, API docs, usage examples

#### 3. Iterative Refinement Loop
Progressive improvement through oracle feedback:
- **Evaluate**: Run all validation oracles, collect failure signals
- **Analyze**: Parse errors into structured improvement tasks
- **Generate**: Create multiple implementation candidates
- **Score**: Evaluate candidates against all oracles
- **Select**: Apply best-scoring improvements
- **Iterate**: Continue with progressively smaller edit radius

#### 4. Edit Radius Schedule
Shrinking scope over refinement iterations:
- **Early**: Project structure, major components, architecture
- **Middle**: Feature implementation, business logic, integrations
- **Late**: Bug fixes, edge cases, optimizations
- **Final**: Documentation, style consistency, polish

---

## Technical Architecture

### Core Components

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

### Technology Stack
- **Core Language**: Python 3.8+
- **Local LLM**: Ollama (Code Llama, DeepSeek Coder, Codestral)
- **Plugin System**: Application type and language plugins
- **Supported Applications**: Web apps (FastAPI, React), CLIs, libraries, games
- **Languages**: Python, TypeScript/JavaScript (extensible)
- **Storage**: Local filesystem + SQLite for state
- **Distribution**: Single executable via PyInstaller

### Application Type Plugin Architecture

Each application type implements a standardized interface:

```python
class ApplicationPlugin:
    """Interface for different application types."""

    @property
    def name(self) -> str:
        """Application type name (e.g., 'webapp', 'cli', 'game')."""
        pass

    def detect_requirements(self, prd_text: str) -> bool:
        """Return True if PRD describes this application type."""
        pass

    def generate_scaffold(self, requirements: Requirements) -> ProjectStructure:
        """Create initial project structure and files."""
        pass

    def define_oracles(self, project: ProjectStructure) -> List[Oracle]:
        """Define validation checks for this application type."""
        pass

    def get_quality_gates(self) -> List[QualityGate]:
        """Return required quality standards."""
        pass
```

### Built-in Application Plugins

**Web Application Plugin**:
- **Frontend**: React/TypeScript with Vite
- **Backend**: FastAPI/Python with async support
- **Database**: SQLite with SQLAlchemy ORM
- **Oracles**: Unit tests, type checking, integration tests, security scans
- **Quality Gates**: API contracts, frontend/backend integration, authentication

**CLI Application Plugin**:
- **Framework**: Click/Typer for Python, Commander.js for Node
- **Configuration**: YAML/TOML config files
- **Oracles**: Command tests, help validation, error handling
- **Quality Gates**: Cross-platform compatibility, user experience

**Game Plugin**:
- **Engine**: Pygame for Python, Phaser for TypeScript
- **Assets**: Image, audio, data file management
- **Oracles**: Game loop tests, collision detection, state management
- **Quality Gates**: Performance benchmarks, user input handling

**Library Plugin**:
- **Structure**: Standard library layout with proper exports
- **Documentation**: API documentation, usage examples
- **Oracles**: Unit tests, integration tests, example validation
- **Quality Gates**: Version compatibility, dependency management

---

## User Experience

### Installation
```bash
# Download single executable
curl -O https://releases.example.com/repodiff
chmod +x repodiff
```

### Basic Usage
```bash
# Generate application from PRD
repodiff generate my_project.md

# Specify application type
repodiff generate --type webapp requirements.txt
repodiff generate --type cli project_spec.md

# Continue refinement of existing project
repodiff refine ./my_project

# Dry run (show what would be generated)
repodiff generate --dry-run requirements.md

# Verbose output for debugging
repodiff generate --verbose requirements.md
```

### Expected Workflow
1. **Requirements**: Write PRD or specification document
2. **Generate**: Run `repodiff generate spec.md` (auto-detects application type)
3. **Validation**: Tool creates scaffold, runs oracles, iteratively refines
4. **Review**: Examine generated application structure and implementation
5. **Test**: Run generated application to verify functionality
6. **Deploy**: Use generated deployment scripts or documentation

### Example Application Types

**Web Application Example**:
```bash
# Input: "Build a todo application with user authentication"
repodiff generate todo_app_spec.md

# Output: Complete React + FastAPI application with:
# - Frontend: React components, routing, state management
# - Backend: FastAPI with auth, CRUD operations, database
# - Database: SQLAlchemy models, migrations
# - Tests: Frontend and backend test suites
# - Deployment: Docker compose, production configs
```

**CLI Tool Example**:
```bash
# Input: "Create a file backup utility with compression"
repodiff generate backup_tool_spec.md

# Output: Complete CLI application with:
# - Command interface with subcommands
# - File system operations, compression logic
# - Configuration management, logging
# - Cross-platform compatibility
# - User documentation and examples
```

---

## MVP Scope

### Essential Features (Weeks 1-8)

#### Week 1-2: Core Infrastructure
- [ ] CLI argument parsing and project management
- [ ] Application type detection from requirements
- [ ] Local LLM integration (Ollama API)
- [ ] Basic plugin system for application types

#### Week 3-4: Scaffold Generation
- [ ] Requirements parsing and analysis
- [ ] Project structure generation
- [ ] File template system
- [ ] Dependency management setup

#### Week 5-6: Oracle System
- [ ] Test execution and validation
- [ ] Type checking integration
- [ ] Code quality assessment
- [ ] Build and runtime validation

#### Week 7-8: Refinement Loop
- [ ] Iterative improvement orchestration
- [ ] Error analysis and fix generation
- [ ] Quality gate enforcement
- [ ] Convergence detection

### Application Type Support (MVP)

#### Web Application Plugin
- [ ] React + TypeScript frontend generation
- [ ] FastAPI + Python backend generation
- [ ] SQLite database with SQLAlchemy
- [ ] Authentication and CRUD operations
- [ ] API integration between frontend/backend

#### CLI Application Plugin
- [ ] Python Click/Typer-based CLI generation
- [ ] Command structure and argument parsing
- [ ] Configuration file handling
- [ ] Cross-platform compatibility testing

### Success Criteria
- **Completeness**: Generate 100% functional applications from PRDs
- **Quality**: All generated code passes tests, type checking, and linting
- **Speed**: <30 minutes for simple applications, <2 hours for complex ones
- **Reliability**: >90% success rate on well-specified requirements
- **Usability**: Non-technical users can generate working applications

### Out of Scope (Future Versions)
- Cloud deployment automation
- Visual application builders
- Real-time collaboration features
- Additional application types (mobile, desktop)
- Advanced customization and theming
- Enterprise features and user management

---

## Implementation Strategy

### Phase 1: Application Generation MVP (8 weeks)
**Goal**: Prove the concept works for complete application generation

**Deliverables**:
- Working CLI tool with plugin architecture
- Web application and CLI application plugins
- Local LLM integration with Ollama
- Oracle-driven validation system
- Complete application generation capability

**Validation**: Generate 5+ different application types from requirements

### Phase 2: Refinement and Polish (4 weeks)
**Goal**: Improve quality and user experience

**Deliverables**:
- Enhanced error messages and debugging
- Better application quality and code generation
- Performance optimization
- User documentation and examples
- Additional application templates

### Phase 3: Distribution (2 weeks)
**Goal**: Make tool easy to install and use

**Deliverables**:
- Single executable builds
- Installation scripts for different platforms
- GitHub releases and documentation
- Community examples and showcases

---

## Success Metrics

### Technical Metrics
- **Application Success Rate**: >90% of generated applications run successfully
- **Oracle Pass Rate**: >95% of quality gates pass on generated code
- **Generation Time**: <30 minutes for simple apps, <2 hours for complex
- **Code Quality**: Generated code meets industry standards

### User Metrics
- **Time to Working Application**: <1 hour from requirements to running app
- **Requirements Coverage**: >85% of specified features implemented correctly
- **User Satisfaction**: Positive feedback from beta users
- **Community Adoption**: 1000+ downloads within first month

### Quality Metrics
- **Test Coverage**: Generated applications have >80% test coverage
- **Security**: No high-severity vulnerabilities in generated code
- **Performance**: Generated applications meet performance benchmarks
- **Maintainability**: Generated code is readable and well-structured

---

## Risk Assessment

### Technical Risks

#### 1. Application Complexity
**Risk**: LLMs may struggle with complex application architectures
**Mitigation**:
- Start with simple, well-defined application templates
- Use proven architectural patterns
- Implement incremental complexity building

#### 2. Code Quality Consistency
**Risk**: Generated code may have inconsistent quality across components
**Mitigation**:
- Implement comprehensive oracle validation
- Use multiple quality gates and automated checks
- Continuous refinement based on oracle feedback

#### 3. Local LLM Limitations
**Risk**: Local models may have lower capability than cloud models
**Mitigation**:
- Test with multiple local models (Code Llama, DeepSeek)
- Implement model-specific optimizations
- Use hybrid approaches where appropriate

### Business Risks

#### 4. Market Readiness
**Risk**: Market may not be ready for full application generation
**Mitigation**:
- Start with developer-focused audience
- Provide clear value demonstration
- Build strong proof-of-concept examples

#### 5. User Adoption
**Risk**: Developers may prefer traditional development approaches
**Mitigation**:
- Focus on significant time savings
- Ensure generated code is high quality and maintainable
- Provide easy customization and extension

---

## Technical Implementation

### Core Algorithm

```python
def application_diffusion(requirements_file: str, app_type: str = None) -> bool:
    """Main application generation loop."""

    # 1. Parse requirements and detect application type
    requirements = parse_requirements(requirements_file)
    app_plugin = detect_application_type(requirements, app_type)

    # 2. Generate initial scaffold
    project = app_plugin.generate_scaffold(requirements)

    # 3. Define oracles and quality gates
    oracles = app_plugin.define_oracles(project)
    quality_gates = app_plugin.get_quality_gates()

    # 4. Iterative refinement loop
    for iteration in range(MAX_ITERATIONS):
        # Run all validation oracles
        results = run_oracles(project, oracles)

        # Check if all quality gates pass
        if all_gates_pass(results, quality_gates):
            return True

        # Generate improvements based on oracle feedback
        improvements = generate_improvements(results, iteration)

        # Apply best improvements
        apply_improvements(project, improvements)

        # Log progress
        log_iteration(iteration, results, improvements)

    return False  # Failed to converge
```

### Application Plugin System

```python
class WebAppPlugin(ApplicationPlugin):
    name = "webapp"

    def detect_requirements(self, prd_text: str) -> bool:
        keywords = ["web", "api", "frontend", "backend", "database", "auth"]
        return any(keyword in prd_text.lower() for keyword in keywords)

    def generate_scaffold(self, requirements: Requirements) -> ProjectStructure:
        return ProjectStructure({
            "frontend/": self._generate_react_frontend(requirements),
            "backend/": self._generate_fastapi_backend(requirements),
            "database/": self._generate_database_schema(requirements),
            "tests/": self._generate_test_suites(requirements),
            "docker-compose.yml": self._generate_deployment(requirements)
        })

    def define_oracles(self, project: ProjectStructure) -> List[Oracle]:
        return [
            TestOracle(["npm test", "pytest"]),
            TypeOracle(["tsc --noEmit", "mypy ."]),
            LintOracle(["eslint src/", "ruff check ."]),
            SecurityOracle(["npm audit", "bandit -r ."]),
            BuildOracle(["npm run build", "python setup.py build"]),
            RuntimeOracle(["docker-compose up --detach", "health-check"])
        ]
```

---

## Conclusion

Repo Diffusion represents a fundamental advancement in software development automation: the ability to generate complete, production-ready applications from requirements through iterative AI-driven refinement.

**Key Success Factors**:
1. **Complete Application Generation**: Not just code snippets, but full applications
2. **Local Execution**: No cloud dependencies, works offline
3. **Oracle-Driven Quality**: Systematic validation ensures correctness
4. **Plugin Architecture**: Extensible for any application type
5. **Iterative Refinement**: Progressive improvement until quality gates pass
6. **Developer Experience**: Simple CLI interface, no complex setup

**Revolutionary Impact**:
- **10x Faster Development**: From requirements to working application in hours, not weeks
- **Consistent Quality**: All generated applications meet defined quality standards
- **Lower Barriers**: Non-developers can create functional applications
- **Reproducible Results**: Same requirements produce consistent, high-quality outputs
- **Extensible Platform**: Community can add new application types and capabilities

The iterative diffusion approach solves the fundamental limitations of current AI coding tools by treating application development as a holistic, quality-driven process rather than isolated code generation, enabling the creation of complete software systems that actually work.

---

**Next Steps**: Begin implementation with core infrastructure and web application plugin, validating the complete application generation concept before expanding to additional application types.

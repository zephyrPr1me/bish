Act as an expert Python systems programmer and software architect. Your task is to build a custom, fully functional command-line shell in Python from scratch. 

Please execute this task in the following 3 strict steps:

### STEP 1: Environment Setup
Provide the exact terminal commands to initialize the project environment using `uv`. 
- Initialize a new `uv` project.
- Install Python 3.15 specifically for this project using `uv`.
- Install any necessary development tools and dependencies (e.g., `ruff` for linting, `pytest` for testing).
- Provide the commands to set up the virtual environment and activate it.

### STEP 2: Project Structure & Architecture
Design and implement a highly modular, Object-Oriented architecture. The core design paradigm must rely on OOP and a modular plugin/feature system, allowing new features to be added quickly and easily via class inheritance.

Please provide the complete directory structure and the core boilerplate code for the following modules:
1. `core/`: The main event loop, parser, and execution engine.
2. `config/`: A dedicated module for handling TOML configuration.
3. `modules/` (or `plugins/`): A base module system. Create an abstract base class (e.g., `BaseShellModule` or `BaseCommand`) so that any new feature can be added simply by inheriting from it and registering itself.
4. `utils/`: Helper functions for script discovery and path resolution.

**Core Features to Implement in the Code:**
- **TOML Configuration:** Use Python's built-in `tomllib` (or `tomli`) to parse a `config.toml` file. The config must handle shell settings, including the custom prompt template.
- **Basic Execution:** Use the `subprocess` module to launch external programs.
- **Pipeline (Pipes) Handling:** Implement a robust parser and execution engine to handle pipes (`|`), chaining the `stdout` of one process to the `stdin` of the next.
- **Bash Script Execution:** Detect and properly execute `.sh` bash scripts (e.g., by passing them to `bash -c` or executing them directly if they have shebangs).
- **Script Discovery/Search:** Implement a mechanism to search for custom scripts in specified directories (similar to how `$PATH` works, or a custom `scripts/` folder defined in the TOML config).
- **Custom Prompt:** Render the shell prompt dynamically based on the template defined in the TOML config (supporting basic variables like current directory, user, etc.).

### STEP 3: README Generation
Write a comprehensive, professional `README.md` file in **English**. It must include:
1. **Project Overview:** What this shell is and its core philosophy.
2. **Architecture & Internals:** Explain the OOP and modular design. Detail how the inheritance-based module system works and how a developer can add a new feature by inheriting from the base class.
3. **Features List:** 
   - TOML-based configuration.
   - Pipeline (`|`) execution.
   - Bash script execution and discovery.
   - Customizable prompt via config.
4. **Setup & Usage:** How to install dependencies via `uv`, configure the `config.toml`, and run the shell.
5. **Adding a New Feature:** A quick code example showing how to inherit from the base module class to add a new built-in command or feature.

**Output Requirements:**
- Provide the terminal commands for Step 1.
- Provide the file tree and the actual Python code for the core modules for Step 2. Ensure the code is clean, typed (using Python 3.15 type hints), and follows PEP 8.
- Provide the full Markdown content for Step 3.
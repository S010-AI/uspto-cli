# Contributing to uspto-cli

Thanks for your interest in contributing! This document covers how to get set up, coding standards, and the process for submitting changes.

## Getting Started

### Prerequisites

- Python 3.8+ (this project has zero runtime dependencies)
- [pre-commit](https://pre-commit.com/) (optional, for linting)

### Local Setup

```bash
# Clone the repo
git clone https://github.com/brian/uspto-cli.git
cd uspto-cli

# Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install in editable mode (so you can test changes immediately)
pip install -e .

# Install pre-commit hooks
pre-commit install
```

### API Key

Set up a USPTO API key:

```bash
echo 'your-api-key-here' > ~/.uspto_api_key
```

Get one free at https://developer.uspto.gov/dps/

## Development Workflow

1. Create a branch for your change: `git checkout -b feature/my-feature` or `fix/my-fix`
2. Make your changes in `src/uspto_cli/__main__.py`
3. Run linting before committing: `pre-commit run --all-files`
4. Add tests if you're adding functionality
5. Commit with a clear, descriptive message: `git commit -m "Add support for patent lookup by number"`
6. Push and open a pull request

### Adding New Commands

The CLI uses argparse subparsers defined in the `main()` function of `__main__.py`. To add a new command:

1. Add a subparser: `sub.add_parser("command_name", help="Short description")`
2. Create a handler function prefixed with `_` (e.g., `_my_command()`)
3. Wire it up in the `if/elif` chain at the bottom of `main()`

## Coding Standards

- Follow [PEP 8](https://peps.python.org/pep-0008/) style conventions
- Max line length: 120 characters
- Use `ruff` for linting (configured in `pyproject.toml`)
- Internal functions start with `_`; public functions are documented in docstrings
- All third-party subprocess calls should have timeouts and error handling

## Submitting Changes

Pull requests are welcome. Please:

- Keep changes focused and atomic (one feature or fix per PR)
- Include a clear description of what the PR does
- Reference any related issues
- Update relevant documentation if needed
- Run `pre-commit run --all-files` before pushing

## Release Process

Releases are managed by the maintainer:

1. Bump version in `pyproject.toml`
2. Update CHANGELOG (if/when added)
3. Push a release tag: `git tag v0.2.0 && git push origin v0.2.0`
4. Publish to PyPI: `pip wheel . && twine upload dist/*`

# Contributing to Kairo

Thank you for your interest in contributing to Kairo.

## Development Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
```

## Branch & Commit Conventions

- Create a feature or fix branch from `main` (`feature/<name>`, `fix/<name>`, `refactor/<name>`).
- Keep commits small, focused, and descriptive.
- Do not commit local data (`data/`), build outputs (`dist/`, `build/`), or editor/AI tool config files.

## Quality Checks

Before opening a pull request, make sure formatting, linting, JS syntax, and tests pass:

```powershell
python -m ruff format --check app tests
python -m ruff check app tests
python -m pytest
```

If you add or modify user-facing Turkish strings in `app/web/`, also add matching English translations to `app/web/en.json`.

## Pull Requests

- Target `main` and include a clear summary of changes and verification steps.
- Wait for GitHub Actions CI (`test`) to pass before merging.

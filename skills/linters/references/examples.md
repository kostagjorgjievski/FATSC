# Linters Examples

Canonical examples for the linters skill.

---

## Example 1: Custom Architecture Linter

**File:** `scripts/lint_architecture.py`

```python
#!/usr/bin/env python3
"""
Architecture linter - enforces layer dependencies.

Rules:
- data layer: no external dependencies
- models layer: only depends on data
- services layer: depends on models, data
- ui layer: depends on services, models (NOT data)

Based on: docs/ARCHITECTURE.md#layer-dependencies
"""

import ast
import sys
from pathlib import Path
from typing import Dict, List, Set

# Define layer hierarchy
LAYERS = {
    "data": 0,
    "models": 1,
    "services": 2,
    "ui": 3,
}

# What each layer can import
ALLOWED_IMPORTS: Dict[str, Set[str]] = {
    "data": {"data", "utils"},
    "models": {"data", "models", "utils"},
    "services": {"data", "models", "services", "utils"},
    "ui": {"models", "services", "ui", "utils"},
}


def get_layer(file_path: Path) -> str | None:
    """Determine which layer a file belongs to."""
    parts = file_path.parts
    if "src" not in parts:
        return None
    src_idx = parts.index("src")
    if src_idx + 1 >= len(parts):
        return None
    return parts[src_idx + 1]


def get_imports(file_path: Path) -> List[str]:
    """Extract all imports from a Python file."""
    with open(file_path) as f:
        tree = ast.parse(f.read())

    imports = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imports.append(node.module.split(".")[0])

    return imports


def check_file(file_path: Path) -> List[str]:
    """Check a single file for layer violations."""
    layer = get_layer(file_path)
    if not layer or layer not in LAYERS:
        return []

    allowed = ALLOWED_IMPORTS.get(layer, set())
    imports = get_imports(file_path)
    violations = []

    for imp in imports:
        # Check if importing from src/
        if imp == "src":
            continue
        # Check if importing from another layer
        if imp in LAYERS and imp not in allowed:
            violations.append(imp)

    return violations


def main():
    """Run architecture linter on all Python files."""
    src_path = Path("src")
    if not src_path.exists():
        print("No src/ directory found")
        return

    errors = []
    for py_file in src_path.rglob("*.py"):
        violations = check_file(py_file)
        for violation in violations:
            errors.append(f"{py_file}: imports from '{violation}' layer (not allowed)")

    if errors:
        print("Architecture violations found:")
        for error in errors:
            print(f"  ✗ {error}")
        print("\nSee docs/ARCHITECTURE.md#layer-dependencies for rules")
        sys.exit(1)
    else:
        print("✓ No architecture violations")
        sys.exit(0)


if __name__ == "__main__":
    main()
```

**Usage:**

```bash
python scripts/lint_architecture.py

# Output on success:
# ✓ No architecture violations

# Output on failure:
# Architecture violations found:
#   ✗ src/data/user_repo.py: imports from 'ui' layer (not allowed)
#   ✗ src/models/order.py: imports from 'services' layer (not allowed)
#
# See docs/ARCHITECTURE.md#layer-dependencies for rules
```

---

## Example 2: Structural Test for Dependency Direction

**File:** `tests/test_architecture.py`

```python
"""
Structural tests for architecture enforcement.

These tests verify that the codebase follows the architectural rules
defined in docs/ARCHITECTURE.md.

Run: pytest tests/test_architecture.py
"""

import pytest
from pathlib import Path
import ast


class TestLayerDependencies:
    """Test that layer dependencies are correct."""

    @pytest.fixture
    def src_path(self):
        return Path("src")

    def get_imports(self, file_path: Path) -> list[str]:
        """Extract imports from a Python file."""
        with open(file_path) as f:
            tree = ast.parse(f.read())

        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module.split(".")[0])
        return imports

    def get_layer(self, file_path: Path) -> str | None:
        """Get the layer a file belongs to."""
        parts = file_path.parts
        if "src" not in parts:
            return None
        return parts[parts.index("src") + 1]

    def test_data_layer_no_ui_imports(self, src_path):
        """Data layer should not import from UI layer."""
        for py_file in (src_path / "data").rglob("*.py"):
            imports = self.get_imports(py_file)
            assert "ui" not in imports, (
                f"{py_file}: Data layer cannot import from UI layer"
            )

    def test_data_layer_no_service_imports(self, src_path):
        """Data layer should not import from services layer."""
        for py_file in (src_path / "data").rglob("*.py"):
            imports = self.get_imports(py_file)
            assert "services" not in imports, (
                f"{py_file}: Data layer cannot import from services layer"
            )

    def test_models_no_ui_imports(self, src_path):
        """Models layer should not import from UI layer."""
        for py_file in (src_path / "models").rglob("*.py"):
            imports = self.get_imports(py_file)
            assert "ui" not in imports, (
                f"{py_file}: Models layer cannot import from UI layer"
            )


class TestNoCircularDependencies:
    """Test that there are no circular imports."""

    def test_no_circular_imports(self):
        """Verify no circular import chains exist."""
        # This test would use importlab or similar to detect cycles
        # Simplified version:
        import subprocess
        result = subprocess.run(
            ["python", "-c", "from src import *"],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0, f"Circular import detected: {result.stderr}"


class TestSharedUtilities:
    """Test that shared utilities are used correctly."""

    def test_no_duplicate_helpers(self, src_path):
        """Verify no duplicate helper functions exist."""
        # Find all files with "helper" in the name
        helpers = list(src_path.rglob("*helper*.py"))
        # Should only have one central helpers module
        assert len(helpers) <= 1, (
            f"Multiple helper files found: {helpers}. "
            "Consolidate into src/utils/helpers.py"
        )
```

---

## Example 3: Ruff Configuration with Custom Rules

**File:** `ruff.toml`

```toml
# Ruff configuration
# Docs: https://docs.astral.sh/ruff/

# Target Python 3.11+
target-version = "py311"

# Line length
line-length = 88

# Enable rules
[lint]
select = [
    "E",      # pycodestyle errors
    "W",      # pycodestyle warnings
    "F",      # Pyflakes
    "I",      # isort
    "B",      # flake8-bugbear
    "C4",     # flake8-comprehensions
    "UP",     # pyupgrade
    "ARG",    # flake8-unused-arguments
    "SIM",    # flake8-simplify
]

ignore = [
    "E501",   # line too long (handled by formatter)
    "B008",   # do not perform function calls in argument defaults
]

# Per-file ignores
[lint.per-file-ignores]
"tests/*" = ["ARG"]  # Unused arguments OK in test fixtures

# Custom rules (via plugins)
[lint.flake8-todos]
forbid = true  # Forbid TODOs without issue link

[lint.isort]
known-first-party = ["src"]
```

---

## Example 4: Pre-commit Hook

**File:** `.pre-commit-config.yaml`

```yaml
repos:
  # Formatting
  - repo: https://github.com/psf/black
    rev: 23.12.1
    hooks:
      - id: black

  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.1.8
    hooks:
      - id: ruff
        args: [--fix]

  # Type checking (optional, slower)
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.8.0
    hooks:
      - id: mypy
        additional_dependencies: [types-all]
        stages: [manual]  # Run on demand only

  # Custom linters
  - repo: local
    hooks:
      - id: architecture-lint
        name: Architecture Linter
        entry: python scripts/lint_architecture.py
        language: system
        pass_filenames: false

      - id: no-console-log
        name: No console.log
        entry: 'console\.log'
        language: pygrep
        types: [javascript]

      - id: no-debugger
        name: No debugger statements
        entry: 'debugger'
        language: pygrep
        types: [javascript]
```

---

## Example 5: Custom Rule - Repository Pattern

**File:** `scripts/lint_repository_pattern.py`

```python
#!/usr/bin/env python3
"""
Ensure repository pattern is followed.

Rules:
- All database queries go through repository classes
- No raw SQL outside of repository files
- Repository files only in src/data/repositories/
"""

import re
import sys
from pathlib import Path


def check_no_raw_sql(file_path: Path) -> list[str]:
    """Check for raw SQL outside repositories."""
    # Skip repository files
    if "repositories" in str(file_path):
        return []

    with open(file_path) as f:
        content = f.read()

    # Look for SQL patterns
    sql_patterns = [
        r'SELECT\s+.+\s+FROM',
        r'INSERT\s+INTO',
        r'UPDATE\s+.+\s+SET',
        r'DELETE\s+FROM',
        r'cursor\.execute\(',
        r'\.execute\(["\']',
    ]

    violations = []
    for pattern in sql_patterns:
        if re.search(pattern, content, re.IGNORECASE):
            violations.append(
                f"{file_path}: Raw SQL detected. "
                "Use repository pattern instead. See src/data/repositories/"
            )

    return violations


def main():
    src_path = Path("src")
    errors = []

    for py_file in src_path.rglob("*.py"):
        errors.extend(check_no_raw_sql(py_file))

    if errors:
        for error in errors:
            print(f"✗ {error}")
        sys.exit(1)
    else:
        print("✓ Repository pattern followed")
        sys.exit(0)


if __name__ == "__main__":
    main()
```

---

## Example 6: Custom Rule - No Hardcoded Secrets

**File:** `.pre-commit-config.yaml` (addition)

```yaml
      - id: no-hardcoded-secrets
        name: No Hardcoded Secrets
        entry: '(password|api_key|secret|token)\s*=\s*["\'][^"\']+["\']'
        language: pygrep
        types: [python, javascript]
```

---

## Example 7: CI Integration

**File:** `.github/workflows/lint.yml`

```yaml
name: Lint

on:
  push:
    branches: [main]
  pull_request:

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          pip install ruff black mypy

      - name: Run Black
        run: black --check src/ tests/

      - name: Run Ruff
        run: ruff check src/ tests/

      - name: Run MyPy
        run: mypy src/ --strict
        continue-on-error: true  # Don't fail CI on type errors yet

      - name: Architecture Tests
        run: pytest tests/test_architecture.py

      - name: Custom Linters
        run: |
          python scripts/lint_architecture.py
          python scripts/lint_repository_pattern.py
```

---

## Example 8: Error Message with Remediation

**Good error message:**

```python
def format_error(file_path: str, violation: str, reason: str, fix: str) -> str:
    """Format a helpful error message."""
    return f"""
Error: {violation}
  File: {file_path}
  Reason: {reason}
  Fix: {fix}
  Docs: docs/ARCHITECTURE.md#layer-dependencies

Tip: Run `python scripts/lint_architecture.py --fix` for auto-fix suggestions.
"""
```

**Output:**

```
Error: Layer violation
  File: src/data/user_repo.py:42
  Reason: Data layer cannot import from UI layer
  Fix: Move UI logic to src/ui/ or create an interface in src/models/
  Docs: docs/ARCHITECTURE.md#layer-dependencies

Tip: Run `python scripts/lint_architecture.py --fix` for auto-fix suggestions.
```

---

*These examples demonstrate custom linter implementation and integration.*

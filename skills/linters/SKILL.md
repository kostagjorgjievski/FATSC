---
name: linters
description: "Custom linters for taste invariants and architecture enforcement. Use when: (1) encoding architectural rules, (2) enforcing domain patterns, (3) preventing common mistakes, (4) codifying 'golden principles'. Linters encode rules mechanically so reviewers don't have to check them manually."
metadata:
  { "openclaw": { "emoji": "🔍" } }
---

# Linters Skill

Encode invariants in linters, not just docs. Mechanical enforcement prevents drift.

## Core Principle

> If a human has to remember to check it, it will be forgotten. Encode it.

Custom linters:
1. Catch violations in CI
2. Provide auto-fixes when possible
3. Document the "why" in error messages
4. Evolve with the codebase

## Types of Linters

### 1. Style Linters (Formatting)

| Tool | Language | Use |
|------|----------|-----|
| Prettier | JS/TS/JSON/MD | Formatting |
| Black | Python | Formatting |
| Ruff | Python | Linting + formatting |
| ESLint | JS/TS | Linting |
| Rustfmt | Rust | Formatting |

**Rule:** These are non-negotiable. Run on pre-commit.

### 2. Type Checkers

| Tool | Language | Use |
|------|----------|-----|
| mypy | Python | Type checking |
| TypeScript | TS | Type checking |
| pyright | Python | Type checking |

**Rule:** Strict mode. No `any` without comment.

### 3. Architecture Linters (Custom)

These encode YOUR rules:

| Check | Example |
|-------|---------|
| Layer dependency | `src/data/` cannot import from `src/ui/` |
| Naming conventions | Tests must match `test_*.py` |
| Forbidden patterns | No `console.log` in production code |
| Required patterns | All API routes must have error handling |

### 4. Structural Tests

Tests that verify architecture, not behavior:

```python
def test_layer_dependencies():
    """Verify dependency direction: data → models → api → ui"""
    violations = check_imports(
        allowed={"data": [], "models": ["data"], "api": ["models", "data"], "ui": ["api"]}
    )
    assert not violations, f"Layer violations: {violations}"
```

## Linter Categories

### Defensive (Prevent Mistakes)

```yaml
rules:
  - name: no-console-log
    pattern: "console\\.log\\("
    message: "Use logger.info() instead of console.log()"
    severity: error
    fix: "logger.info()"
```

### Architectural (Enforce Structure)

```yaml
rules:
  - name: layer-dependency
    check: imports
    violation: "src/data/*.py importing from src/ui/*"
    message: "Data layer cannot depend on UI layer"
    severity: error
```

### Domain-Specific (Project Rules)

```yaml
rules:
  - name: require-repo-pattern
    pattern: "class.*Repository"
    requires: "inherits from BaseRepository"
    message: "All repositories must inherit from BaseRepository"
    severity: warning
```

### Style (Consistency)

```yaml
rules:
  - name: no-abbreviations
    pattern: "\\b(tmp|temp|val|num|idx)\\b"
    message: "Use descriptive names: temperature, value, number, index"
    severity: warning
```

## Implementation

### Python (ruff custom rules)

`pyproject.toml`:

```toml
[tool.ruff]
select = ["E", "F", "W", "C90", "I", "N", "UP", "B", "C4"]

[tool.ruff.per-file-ignores]
"tests/*" = ["S101"]  # Allow assert in tests

[tool.ruff.custom-rules]
# Custom rules defined here
```

### JavaScript/TypeScript (ESLint)

`.eslintrc.js`:

```javascript
module.exports = {
  rules: {
    'no-console': 'error',
    'prefer-const': 'error',
    '@typescript-eslint/no-explicit-any': 'error',
    'custom/no-direct-db': 'error', // Custom rule
  },
};
```

### Structural Tests (pytest)

`tests/test_architecture.py`:

```python
def test_no_circular_imports():
    """Ensure no circular dependencies exist."""
    cycles = detect_cycles("src/")
    assert not cycles, f"Circular imports detected: {cycles}"

def test_all_public_apis_have_docs():
    """All public API endpoints must have docstrings."""
    undocumented = find_undocumented_endpoints("src/api/")
    assert not undocumented, f"Undocumented: {undocumented}"
```

## Integration

### Pre-commit

`.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/psf/black
    rev: 23.1.0
    hooks:
      - id: black

  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.1.0
    hooks:
      - id: ruff

  - repo: local
    hooks:
      - id: custom-arch-check
        name: Architecture Linter
        entry: python scripts/lint_architecture.py
        language: python
```

### CI Pipeline

```yaml
- name: Lint
  run: |
    ruff check src/
    mypy src/ --strict

- name: Architecture Tests
  run: pytest tests/test_architecture.py
```

## Error Message Philosophy

**Bad:**
```
Error: Layer violation
```

**Good:**
```
Error: Layer violation in src/data/user_repo.py:12
  Import: from src.ui.components import Button
  Reason: Data layer cannot depend on UI layer
  Fix: Move UI logic to src/ui/ or create an interface in src/models/
  Docs: docs/ARCHITECTURE.md#layer-dependencies
```

## Never

- [ ] Lint without auto-fix when possible
- [ ] Create rules without documentation
- [ ] Make rules so strict they block all work
- [ ] Forget to update linters as architecture evolves

## Examples

See [references/examples.md](references/examples.md) for:
- Complete custom linter implementation
- Structural test examples
- CI integration patterns

## References

- [references/examples.md](references/examples.md) - Canonical examples

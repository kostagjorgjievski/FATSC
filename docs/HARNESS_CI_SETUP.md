# Harness Workflow CI/CD Setup Guide

This guide explains how to set up GitHub Actions enforcement for the harness workflow.

---

## What This Does

The `.github/workflows/harness-enforcement.yml` workflow enforces:

| Check | What It Verifies |
|-------|------------------|
| **PR Structure** | Has `## Task` and `## Definition of Done` sections |
| **Tests** | All tests pass (if tests/ exists) |
| **Lint** | Code passes ruff/black (if src/ exists) |
| **Ralph Loop** | Manual approval required before merge |

---

## Setup Instructions

### Step 1: Create GitHub Environment

1. Go to repo → Settings → Environments
2. Click "New environment"
3. Name: `ralph-loop-approval`
4. Add required reviewers: Add yourself (or leave empty for now)
5. Save

### Step 2: Enable Branch Protection

1. Go to repo → Settings → Branches
2. Add rule for `main`:
   - ✅ Require PR before merging
   - ✅ Require 1 approval
   - ✅ Require status checks to pass
   - ✅ Select: `All Checks Pass`
   - ✅ Do not allow bypassing

### Step 3: Push Workflow Files

```bash
git add .github/
git commit -m "Add harness workflow enforcement"
git push
```

### Step 4: Test It

1. Create a branch
2. Make a change
3. Create PR
4. Watch checks run
5. Try to merge without approval → Should be blocked

---

## Workflow Details

### Job 1: Check PR Structure

Runs on every PR. Verifies:
- PR body has `## Task` section
- PR body has `## Definition of Done` section

**Fails if:** Missing sections

### Job 2: Run Tests

Runs pytest if `tests/` directory exists.

**Fails if:** Any test fails

### Job 3: Lint Check

Runs ruff and black if `src/` directory exists.

**Fails if:** Lint errors found

### Job 4: Ralph Loop Review

Requires manual approval in GitHub environment.

**Blocks merge until:** Approved in environment

### Job 5: All Checks Pass

Final gate. Only passes if all previous jobs pass.

**Blocks merge if:** Any check failed

---

## Customization

### Add More Checks

Edit `.github/workflows/harness-enforcement.yml`:

```yaml
  # Add new job
  custom-check:
    name: Custom Check
    runs-on: ubuntu-latest
    needs: check-pr-structure
    steps:
      - name: Run custom check
        run: |
          echo "Running custom check..."
          # Your check here
```

### Skip Tests for Docs-Only PRs

Add path filter:

```yaml
on:
  pull_request:
    branches: [main]
    paths:
      - 'src/**'
      - 'tests/**'
```

### Auto-Approve for Specific Users

Add condition:

```yaml
if: github.actor != 'dependabot[bot]'
```

---

## Troubleshooting

### "Environment not found"

Create the `ralph-loop-approval` environment in repo settings.

### "Checks not running"

Verify workflow file is on main branch. PRs only trigger workflows from main.

### "Can still merge without approval"

Verify branch protection rules are enabled.

---

## Future: Automate Ralph Loop

Currently, Ralph Loop requires manual approval. To automate:

1. Create a GitHub App or bot
2. Add bot as required reviewer
3. Bot reads PR, runs Ralph Loop checks
4. Bot approves/rejects PR

This requires custom development but is the eventual goal.

---

*Setup guide for harness workflow CI/CD enforcement.*

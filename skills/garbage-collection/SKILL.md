---
name: garbage-collection
description: "Continuous cleanup and debt paydown for agent-first development. Use when: (1) docs are stale or outdated, (2) code has accumulated technical debt, (3) recurring cleanup is needed, (4) files or patterns need pruning. Runs as recurring background agent to pay down debt in small increments."
metadata:
  { "openclaw": { "emoji": "🧹" } }
---

# Garbage Collection Skill

Technical debt is like a high-interest loan: pay it down continuously in small increments, or it compounds into an unmanageable mess.

## Core Principle

> Don't rely on humans to notice drift. Automate cleanup.

Garbage collection runs as a recurring agent that:
1. Scans for stale/rotting content
2. Proposes small cleanup PRs
3. Auto-merges safe changes
4. Flags larger issues for human review

## When to Run

| Trigger | Frequency | Action |
|---------|-----------|--------|
| Scheduled | Daily at 02:00 | Scan repo for drift |
| Manual | On demand | `gc scan` |
| Pre-commit | On push | Lint stale patterns |

## What Gets Cleaned

### 1. Documentation Drift

| Pattern | Detection | Fix |
|---------|-----------|-----|
| Broken links | `grep -r "](http" \| url-check` | Update or remove |
| Outdated references | Compare to code | Update docs |
| Empty sections | `grep -r "^## $"` | Remove |
| Duplicate content | Semantic similarity | Merge |
| TODOs older than 30 days | Timestamp check | Escalate or close |

### 2. Code Debt

| Pattern | Detection | Fix |
|---------|-----------|-----|
| Unused imports | Linter (ruff, eslint) | Auto-remove |
| Dead code | Coverage analysis | Flag for review |
| Deprecated patterns | Custom lints | Auto-fix or flag |
| Console.logs in prod | `grep "console.log"` | Remove |

### 3. File System

| Pattern | Detection | Fix |
|---------|-----------|-----|
| Empty directories | `find -type d -empty` | Remove |
| Old temp files | Age + pattern | Remove |
| Duplicate files | Hash comparison | Consolidate |

### 4. Configuration

| Pattern | Detection | Fix |
|---------|-----------|-----|
| Unused dependencies | Dep check | Remove |
| Outdated versions | Version compare | Update or flag |
| Duplicate configs | Diff | Merge |

## Cleanup Rules

### Safe to Auto-Merge

- [x] Typo fixes
- [x] Unused import removal
- [x] Broken link removal (no replacement)
- [x] Empty section removal
- [x] Formatting (prettier, black)

### Requires Human Review

- [ ] Deprecated pattern replacement
- [ ] Major refactoring
- [ ] Dependency updates (major versions)
- [ ] Content removal (not obviously stale)

### Never Auto-Delete

- [ ] Code with tests
- [ ] Documented decisions (ADRs)
- [ ] Config files (unless unused)
- [ ] User-created content

## Workflow

```
┌─────────────────────────────────────────────────────────────┐
│                    GARBAGE COLLECTION CYCLE                  │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  1. SCAN                                                     │
│     └─▶ Detect drift patterns                                │
│                                                              │
│  2. CLASSIFY                                                 │
│     └─▶ Safe / Review / Skip                                 │
│                                                              │
│  3. FIX                                                      │
│     ├─▶ Safe: Auto-fix, commit                               │
│     └─▶ Review: Create PR with summary                       │
│                                                              │
│  4. REPORT                                                   │
│     └─▶ Post summary to #research-updates                    │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## Commands

```bash
# Scan for drift
gc scan

# Scan specific directory
gc scan docs/

# Dry run (show what would be cleaned)
gc scan --dry-run

# Run cleanup
gc clean

# Clean with auto-merge
gc clean --auto-merge

# Generate report
gc report
```

## Integration with Ralph Loop

Cleanup PRs go through Ralph Loop:
1. GC agent produces cleanup PR
2. Reviewers check for over-aggressive deletion
3. All approve → Auto-merge
4. Any reject → Human review

## Never

- Delete without classification
- Auto-merge dependency updates
- Remove tests or ADRs
- Skip reporting

## Examples

See [references/examples.md](references/examples.md) for:
- Sample drift detection output
- Cleanup PR format
- Report format

## References

- [references/examples.md](references/examples.md) - Canonical examples

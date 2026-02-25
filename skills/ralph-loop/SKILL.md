---
name: ralph-loop
description: Ralph Wiggum Loop quality system - workers produce, hostile reviewers attack, iterate until all approve. Apply to any project for agent-first development with mechanical quality gates. Use when: (1) setting up a new project for agent-first development, (2) applying quality gates to existing projects, (3) spawning reviewers to check worker output, (4) the user mentions "Ralph loop", "hostile reviewer", "quality gates", or "agent review".
---

# Ralph Wiggum Loop

A quality system for agent-first development. Workers produce code, hostile reviewers attack it, and the loop continues until all reviewers approve.

## Core Pattern

```
Worker produces → Reviewers attack → Worker fixes → Loop until ALL approve
```

**Key principle:** Reviewers are hostile by default. They distrust everything and only approve when genuinely confident.

## Quick Start

### Apply to Existing Project

```bash
# Copy boilerplate to your project
cp assets/AGENTS.md.template /path/to/project/AGENTS.md
cp assets/REVIEWERS.md /path/to/project/docs/REVIEWERS.md
```

### Spawn Reviewers After Worker Completes

When a worker finishes a task, spawn reviewers:

```
Task for reviewer: "Review the output of [worker-task]. Check [criteria]. Be hostile - only approve if genuinely correct."
```

## Reviewer Types

| Reviewer | Role | Focus |
|----------|------|-------|
| Hostile Code | Find bugs | Edge cases, null handling, security, race conditions |
| Test Runner | Verify tests | All tests pass, coverage adequate |
| Spec Compliance | Check requirements | All requirements met, no scope creep |

See [references/reviewers.md](references/reviewers.md) for exact prompts.

## Workflow

### For Orchestrator

1. **Spawn worker** with clear task and acceptance criteria
2. **When worker completes**, spawn 2-3 reviewers in parallel
3. **Collect approvals**:
   - All APPROVE → Proceed, notify human if handoff
   - Any REJECT → Spawn fix worker with rejection reasons, loop
4. **Cap iterations** at 3 to prevent infinite loops

### For Reviewer

1. Read the worker's output and original task spec
2. Apply your reviewer type's focus (hostile, testing, compliance)
3. Output exactly: `APPROVE` or `REJECT: [specific issues]`
4. Be specific about what needs fixing

## Project Boilerplate

When setting up a new project, include in `AGENTS.md`:

```markdown
## Quality Gates

All code changes go through Ralph Wiggum Loop:
1. Worker produces PR
2. 3 reviewers spawn automatically (hostile, test, spec)
3. Loop until all approve
4. Merge only when all pass

See docs/REVIEWERS.md for reviewer prompts.
```

## Mechanical Enforcement

Encode invariants in CI, not just docs:
- Linters for style (prettier, eslint, ruff)
- Type checkers (mypy, typescript)
- Structural tests for architecture
- Custom lints for domain rules

Reviewers check these pass; they don't replace them.

## Hook-Based Auto-Activation (Hardened)

Don't rely on agents to remember skills. Force activation:

### Pre-Processing (UserPromptSubmit Hook)
Before agent sees the message:
1. Analyze prompt for keywords and intent patterns
2. Check skill-rules.json for matches
3. Inject `[SKILL CHECK: Load X, Y]` into context

### Post-Processing (Stop Event Hook)
After agent responds:
1. Analyze edited files for risky patterns
2. Display self-check reminders:
   - "Did you add error handling?"
   - "Are async functions properly awaited?"
   - "Is the repository pattern used?"

See [references/skill-rules.md](references/skill-rules.md) for configuration.

## Enforcement Levels

| Level | Behavior |
|-------|----------|
| `suggest` | Reminds agent to check skill |
| `require` | Must load skill before proceeding |
| `block` | Prevents edits that violate rules |

Use `block` for guardrails (database schema changes, destructive ops).

## When to Involve Humans

- **GPU jobs** > 1 hour: Request sign-off
- **Merging PRs** to main: Request sign-off
- **External actions** (emails, posts): Request sign-off
- **Routine work** with all reviewers passing: Auto-proceed

## References

- [references/reviewers.md](references/reviewers.md) - Exact reviewer prompts
- [references/examples.md](references/examples.md) - Complete Ralph Loop cycle examples
- [references/skill-rules.md](references/skill-rules.md) - Hook-based auto-activation rules
- [assets/AGENTS.md.template](assets/AGENTS.md.template) - Boilerplate for new projects

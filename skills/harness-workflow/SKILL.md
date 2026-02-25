---
name: harness-workflow
description: "MANDATORY workflow for all implementation tasks. Use when: (1) starting any new task, (2) spawning any worker, (3) the user gives implementation intent. This workflow is NON-NEGOTIABLE and must be followed exactly."
metadata:
  { "openclaw": { "emoji": "⚡", "priority": "critical" } }
---

# Harness Workflow (MANDATORY)

This workflow is **NON-NEGOTIABLE**. Every implementation task follows this exact sequence.

## The Workflow

```
┌─────────────────────────────────────────────────────────────────┐
│                    HARNESS WORKFLOW (MANDATORY)                   │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  STEP 1: CREATE PR                                               │
│  ───────────────────                                            │
│  • Create branch: task-<name>                                    │
│  • Create empty PR with task description                         │
│  • PR tracks work from start                                     │
│                                                                  │
│  STEP 2: SPAWN WORKER                                            │
│  ─────────────────────                                           │
│  • Worker works on branch task-<name>                            │
│  • Worker commits to PR (not main)                               │
│  • Worker signals completion                                     │
│                                                                  │
│  STEP 3: RALPH LOOP REVIEW                                       │
│  ─────────────────────────                                       │
│  • Spawn 3 reviewers automatically                               │
│  • Reviewers attack PR                                           │
│  • Loop until ALL approve                                        │
│                                                                  │
│  STEP 4: MERGE                                                    │
│  ────────────                                                    │
│  • All reviewers approve → Merge PR                              │
│  • Any reviewer rejects → Worker fixes, loop to Step 3           │
│                                                                  │
│  STEP 5: REPORT                                                   │
│  ────────────                                                    │
│  • Post to #research-updates                                     │
│  • Include PR link, summary, next steps                          │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Commands (Copy-Paste)

### Step 1: Create PR

```bash
# Navigate to project
cd ~/clawd/projects/<project-name>

# Create branch
git checkout -b task-<task-name>

# Create empty commit
git commit --allow-empty -m "Task: <task-description>"

# Push branch
git push -u origin task-<task-name>

# Create PR
gh pr create --title "<task-name>" --body "## Task
<task-description>

## Definition of Done
- [ ] <criteria-1>
- [ ] <criteria-2>

## Status
🚧 In Progress"
```

### Step 2: Spawn Worker

```
"Read docs/phases/phase-X.md for your task.

Work on branch: task-<task-name>
Commit your changes to this branch.
DO NOT merge.

When complete, run: openclaw system event --text 'Done: <task-name> complete'"
```

### Step 3: Ralph Loop

When worker signals completion:

```
Spawn Reviewer 1: "Review PR #X for Anthropic Standards"
Spawn Reviewer 2: "Review PR #X for OpenClaw Standards"
Spawn Reviewer 3: "Review PR #X for Spec Compliance"
```

### Step 4: Merge

When all reviewers approve:

```bash
gh pr merge --squash --delete-branch
```

### Step 5: Report

Post to #research-updates:

```
[COMPLETE] <task-name>
PR: #X
Summary: <what was done>
Next: <what's next>
```

## Never Skip

These steps are **NON-NEGOTIABLE**:

- ❌ NEVER commit directly to main
- ❌ NEVER spawn worker without PR
- ❌ NEVER merge without Ralph Loop approval
- ❌ NEVER skip reporting

## Enforcement

If I skip any step:
1. Human should call it out immediately
2. I must stop and restart from correct step
3. Document the violation in memory/

## Exceptions

Only exception: **Emergency hotfix**
- Must be explicitly approved by human
- Still requires post-hoc Ralph Loop review
- Document reason for skipping workflow

---

*This workflow is MANDATORY. No exceptions without explicit human approval.*

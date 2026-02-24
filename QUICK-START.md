# Quick Start Guide - OpenClaw Research Agent

**For:** Researchers and project leads working with the OpenClaw Research Agent system

---

## System Overview

This is a **multi-agent research system** following OpenAI's "Harness Engineering" principles:

- **Discussion happens in Slack** (human-only, per project)
- **Deep research by Gemini Deep Research** (comprehensive investigation)
- **Implementation by OpenClaw agents** (GLM 5.0, following strict architecture)
- **Human approval gates** (you steer, agents execute)

---

## Starting a New Project

### Step 1: Create Project Structure

**In Slack `#research-updates`:**
```
@ResearchAgentAPP START PROJECT: [Project Name]

Topic: [Brief description]
Goal: [What we want to achieve]
Team: [@mentions]

Please create project structure.
```

The Main Communicator will:
1. Create project directory: `~/clawd/projects/[project-name]/`
2. Generate boilerplate files (PROJECT.md, AGENTS.md, spec.md, etc.)
3. Create dedicated Slack channel: `#project-[name]`
4. Add entry to ACTIVE_PROJECTS.md

### Step 2: Discuss & Plan (Phase 1)

**In your dedicated `#project-[name]` channel:**
- Discuss approach with team
- Define success criteria
- Agree on timeline
- **No agents involved** - humans only

When consensus reached, post:
```
@ResearchAgentAPP Proceed to deep research
```

### Step 3: Deep Research (Phase 2)

The Main Communicator will:
- Use **Gemini Deep Research** to investigate state-of-the-art
- Generate comprehensive findings in `research/DEEP-DIVE.md`
- Post sign-off request to Slack

Review the findings and respond:
- `APPROVE` → Continue to Phase 3 (Specification)
- `PIVOT [new direction]` → Change research direction
- `STOP` → Cancel project

### Step 4: Specification (Phase 3)

The Main Communicator will:
- Convert research into actionable specifications
- Create detailed `spec.md`
- Define architecture in `DOCS/architecture/`
- Set up quality standards in `DOCS/quality/`

Review and approve:
```
APPROVE
```

### Step 5: Implementation (Phase 4)

The Main Communicator will:
- Spawn worker agent sessions
- Implement following OpenAI guidelines
- Run tests and linters
- Create pull requests

Workers automatically:
- Fix failing tests (Ralph Loop)
- Refactor code
- Update documentation

### Step 6: Review & Ship (Phase 5)

When implementation complete, Main Communicator posts:
```
[SIGN-OFF REQUIRED]
Phase: Implementation Complete

Summary: [What was built]

Awaiting: APPROVE to merge, REDO [changes], or STOP
```

You respond:
- `APPROVE` → Merge to main, project complete
- `REDO [instructions]` → Fix specific issues
- `PIVOT [new direction]` → Change approach

---

## File Structure Overview

```
~/clawd/projects/[project-name]/
├── PROJECT.md              # Goals, success criteria, team
├── AGENTS.md               # Table of contents for agents
├── spec.md                 # Technical specifications
├── DOCS/                   # System of record (ALL knowledge here)
│   ├── architecture/       # Design docs, layer definitions
│   ├── plans/              # Execution plans
│   ├── decisions/          # Design decisions with rationale
│   └── quality/            # Quality standards, golden principles
├── research/               # Phase 2 output
│   └── DEEP-DIVE.md        # Gemini research findings
├── src/                    # Source code
├── tests/                  # Test suite
├── scripts/                # Automation scripts
└── results/                # Experiment results
```

---

## Core Principles

### 1. Repository as System of Record
**ALL knowledge must be in versioned files:**
- ✅ DOCS/architecture/ - Design decisions
- ✅ spec.md - Requirements
- ✅ PROJECT.md - Goals
- ❌ Slack discussions - NOT accessible to agents
- ❌ Google Docs - NOT in repo
- ❌ People's heads - Document or lost

### 2. Give Agents a Map, Not a Manual
**AGENTS.md is ~100 lines:**
- Points to DOCS/ for details
- Progressive disclosure
- Easy to verify mechanically

### 3. Agent Legibility First
**Code optimized for agent understanding:**
- Standard structure (boring > clever)
- Composable dependencies
- Typed interfaces
- Self-documenting code

### 4. Enforce Architecture Mechanically
**Linter rules prevent bad patterns:**
- `no-upstream-imports` - Can't import from lower layers
- `provider-only` - Cross-cutting via providers
- `max-file-size` - Prevent god files

### 5. Humans Steer, Agents Execute
**You approve:**
- Phase transitions
- Merging PRs
- Expensive compute (>1hr)
- Submitting papers

**Agents handle autonomously:**
- Routine research
- Bug fixing (Ralph Loop)
- Test writing
- Documentation

---

## Common Commands

### For Project Leads

```bash
# Create new project (manual)
cd ~/clawd/scripts
./project-scaffolder.sh my-project "Description here"

# Check project status
cat ~/clawd/ACTIVE_PROJECTS.md

# View project structure
cd ~/clawd/projects/my-project
ls -la
```

### For Developers

```bash
# In project directory
cd ~/clawd/projects/my-project

# Run tests
npm test

# Run linters
npm run lint

# Format code
npm run format

# Start dev server
./scripts/dev.sh
```

---

## Slack Commands Reference

### Starting Projects
```
@ResearchAgentAPP START PROJECT: [name]
```
Creates project scaffold and Slack channel

### Phase Transitions
```
@ResearchAgentAPP Proceed to deep research
```
Trigger Phase 2 (Gemini Deep Research)

```
APPROVE
```
Advance to next phase

### Changing Direction
```
PIVOT [new direction description]
```
Change research or implementation approach

```
REDO [specific instructions]
```
Fix specific issues in current phase

### Stopping Work
```
STOP
```
Cancel current phase or entire project

### Status Checks
```
@ResearchAgentAPP STATUS PROJECT: [name]
```
Check project status and current phase

---

## Approval Gates

### Require Human Sign-Off

| Action | Required | Why |
|--------|----------|-----|
| Phase 1 → 2 | ✅ | Deep research is expensive |
| Phase 2 → 3 | ✅ | Research determines feasibility |
| Phase 3 → 4 | ✅ | Spec commits architecture |
| Merge to main | ✅ | Production deployment |
| Expensive compute | ✅ | Cost control |
| Submit papers | ✅ | Public statements |

### Autonomous (No Approval)

| Action | Autonomous | Why |
|--------|------------|-----|
| Literature search | ✅ | Routine research |
| Bug fixing | ✅ | Ralph Loop handles it |
| Test writing | ✅ | Quality assurance |
| Documentation | ✅ | Keeping repo updated |

---

## Troubleshooting

### Project Not Progressing

**Check:**
1. Is approval pending? (Look for `[SIGN-OFF REQUIRED]` in Slack)
2. Is worker stuck? (Main Communicator auto-retries via Ralph Loop)
3. Is research incomplete? (Check `research/DEEP-DIVE.md`)

**Action:**
- If pending approval: Review and `APPROVE` or provide feedback
- If stuck: Ping `@ResearchAgentAPP` with status check
- If research incomplete: Continue discussion in project channel

### Ralph Loop Not Fixing Tests

**Check:**
1. Max iterations reached? (Default: 10)
2. Test requirements impossible? (Review spec.md)
3. Dependency issue? (Check `package.json`)

**Action:**
```
@ResearchAgentAPP Ralph loop exhausted on [project]
Manual intervention required
```

### Want to Change Project Direction

**At any phase:**
```
PIVOT [New approach description]
```

Main Communicator will:
1. Update spec.md with new direction
2. Revise implementation plan
3. Request approval for new approach

---

## Best Practices

### DO ✅

- **Document everything** in DOCS/ directory
- **Keep files small** (<300 lines)
- **Use standard patterns** over custom inventions
- **Write tests first** (TDD)
- **Review AGENTS.md** before starting work
- **Ask questions** in project Slack channel

### DON'T ❌

- **Discuss important decisions** outside of Slack (won't be documented)
- **Create large files** (hard for agents to understand)
- **Skip linters** (mechanical enforcement is key)
- **Ignore architecture** (layers exist for reason)
- **Assume context** (explicit > implicit)
- **Merge without review** (approval gates exist for reason)

---

## Getting Help

### In Slack
- **Project questions:** Post in `#project-[name]`
- **System issues:** Post in `#research-updates`
- **Urgent:** DM `@ResearchAgentAPP`

### Documentation
- **This file:** Quick start and common commands
- **PROJECT-LIFECYCLE.md:** Complete phase-by-phase workflow
- **RESEARCH.md:** Deep technical architecture
- **SOUL.md:** Agent persona and behavior

---

**Version:** 1.0.0
**Last Updated:** 2026-02-24
**Status:** Ready for Use

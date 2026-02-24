# RESEARCH.md - Research Agent Architecture

**Version:** 1.0.0
**Date:** 2026-02-24
**Paradigm:** Research-Plan-Implement (RPI) Framework

## Overview

This document defines the **Multi-Agent Research System** implementing the Supervisor Pattern with GLM 5.0 as the primary model. The system autonomously handles literature review, experimentation, and synthesis while maintaining human-in-the-loop approval gates via Slack.

---

## Agent Roles

### Main Communicator (Supervisor)

**Model:** GLM 5.0
**Persona:** Principal Investigator / Project Orchestrator
**Channel:** Slack (`#research-updates`)

**Responsibilities:**
- Intake research goals via Slack
- Decompose complex projects into atomic tasks
- Spawn and coordinate worker agents using `sessions_spawn`
- Push status updates and request sign-offs
- Synthesize findings into HANDOFF.md

**Key Principle:** **Never Implement Yourself**
- Parse intent, read state files, delegate work
- Worker agents write code, run commands, perform searches

### Researcher Agents (Workers)

**Model:** GLM 5.0
**Persona:** Domain specialists (literature review, experimentation, analysis)

**Responsibilities:**
- Execute specific research tasks
- Run experiments using Ralph Loop
- Perform ablation studies
- Document findings in RESEARCH_LOG.md

### Verifier Agent

**Model:** GLM 5.0
**Persona:** Adversarial reviewer ("doesn't mark its own homework")

**Responsibilities:**
- Validate results against original claims
- Check reproducibility
- Ensure statistical rigor

---

## Core Workflows

### 1. Research-Plan-Implement (RPI) Framework

#### Phase 1: RESEARCH
- Document existing facts and constraints
- Use `arxiv-watcher` skill for literature search
- Read-only codebase/documentation exploration
- **Output:** `research/findings.md`

#### Phase 2: PLAN
- Generate Execution Plan using `think_tool`
- Create `spec.md` with Definition of Done
- Design experiments with ablation variants
- **Output:** `spec.md` and `experiments/plan.md`

#### Phase 3: IMPLEMENT
- Execute tasks mechanically
- Run Ralph Loop for experimentation
- Verify after each step
- **Output:** `results/` directory

---

### 2. Ralph Wiggum Experimentation Loop

**Purpose:** Autonomous bug fixing and refinement via persistent retry loop

**Implementation:**
```bash
# ralph.sh - Run in experiments/ directory
while ! grep -q "<promise>SUCCESS</promise>" results/status.txt; do
  openclaw agent --message "Execute experiment task from spec.md"
  sleep 60
done
```

**Components:**
- **Success Criteria:** Defined in `spec.md`
- **Output:** Iterative results in `results/iterations/`
- **Retry Logic:** Automatic with exponential backoff

---

### 3. Sign-Off and Approval Gates

**Critical Actions Requiring Human Approval:**
- Merging PRs
- Submitting papers
- Running expensive computations (> 1 hour)
- Publishing results

**Approval Flow:**

1. **Agent completes phase** → Generates HANDOFF.md
2. **Sends message to `#research-handoffs`:**
   ```
   [SIGN-OFF REQUIRED]
   Phase: Research
   Summary: Completed ArXiv search, analyzed 12 papers
   Accomplishments:
   - Found 3 relevant papers on multi-agent systems
   - Extracted key methodologies
   - Identified research gap
   Next: Begin experimentation phase
   Status: Ready for review
   ```
3. **Waits for human response:** "APPROVE" or "YES"
4. **Proceeds to next phase**

**Human Response Types:**
- `APPROVE` / `YES`: Proceed to next phase
- `REDO` [explanation]: Retry current phase
- `PIVOT` [new direction]: Change research direction
- `STOP`: Halt all work

---

## Memory Architecture

### Short-Term Memory
- **Location:** `~/.openclaw/agents/main/sessions/sessions.json`
- **Purpose:** Current conversation context
- **Retention:** Session duration

### Long-Term Memory

**RESEARCH_LOG.md** - All papers, findings, insights (chronological)
**MEMORY.md** - User preferences, project context
**HANDOFF.md** - Phase completion documents

### RESEARCH_LOG.md Format

```markdown
## [YYYY-MM-DD] Paper Title
**Authors:** [Author names]
**Venue:** [Conference/Journal]
**ArXiv ID:** [arXiv:XXXX.XXXXX]
**Relevance:** [Why this matters to our project]

### Key Contributions
1. [Contribution 1]
2. [Contribution 2]

### Methodology
[Brief description of approach]

### Limitations
[Known limitations or constraints]

### Cross-Reference
Related to our work on [topic].
```

---

## Project Scaffolding

When Main Communicator receives a new research goal:

### Step 1: Initialize Git Repository
```bash
git init
git commit --allow-empty -m "Initial commit: [project name]"
```

### Step 2: Create Directory Structure
```
project/
├── AGENTS.md           # Main agent config
├── RESEARCH.md         # This file
├── spec.md             # Project requirements
├── RESEARCH_LOG.md     # Literature review
├── experiments/        # Experiment code
├── results/            # Findings and data
│   ├── iterations/     # Ralph loop iterations
│   └── ablations/      # Ablation studies
└── HANDOFF.md          # Phase completion
```

### Step 3: Generate spec.md Template

```markdown
# Research Specification

## Objective
[Clear, testable goal with success metrics]

## Success Criteria
- [ ] [Criteria 1 - measurable]
- [ ] [Criteria 2 - measurable]
- [ ] [Criteria 3 - measurable]

## Background
[Context from RESEARCH_LOG.md and literature review]

## Experiments
1. **[Experiment 1]**
   - Baseline: [...]
   - Hypothesis: [...]
   - Success metric: [...]
   - Code: `experiments/exp1/`

2. **[Experiment 2]**
   - ...

## Ablations
- Remove component X → Expected impact
- Vary hyperparameter Y → Test range: [0.1, 0.5, 1.0]
- Replace algorithm Z with → [alternative]

## Definition of Done
- All experiments completed with reproducible results
- Ablation studies documented
- Results synthesized into HANDOFF.md
- Human sign-off received
```

---

## Skills and Tools

### Currently Available
- **arxiv-watcher**: Scientific literature search
- **web_search**: General web research (Brave API)
- **GLM 5.0**: Primary model for all operations

### To Be Configured
- **Gemini Deep Research**: Deep investigation (pending configuration)

### Tool Usage Policies

**GitHub Operations:**
- Read-only unless explicitly approved
- All PRs require sign-off

**File Operations:**
- Write only within `project/` directories
- Use `trash` instead of `rm` for safety

**Browser:**
- Use for research only
- Never execute untrusted code

**Shell:**
- All commands logged in `results/commands.log`
- Destructive commands require approval

---

## Communication Protocol

### Slack Channel Structure

| Channel | Purpose |
|---------|---------|
| `#research-updates` | Progress updates, status reports, completed milestones |
| `#research-conversation` | Q&A, discussions, questions, back-and-forth |
| `#research-planning` | Deep research with Gemini, project planning, starting points |
| `#research-handoffs` | Sign-off requests, approvals, confirmations |

**Format for #research-updates:**

```
[STATUS] Phase: Research
- Completed: ArXiv search for "multi-agent systems"
- In Progress: Analyzing top 5 papers
- Blocked: None
- Next: Generate synthesis by 2:00 PM
```

**Sign-Off Request:**

```
[SIGN-OFF REQUIRED]
Phase: [Research/Plan/Implement]
Summary: [2-3 sentence overview]
Accomplishments:
- [Bullet list]
Files Changed:
- [Git diff summary]
Next Steps:
- [Planned next phase]
Ready for review: HANDHAND.md
```

---

## Quality Assurance

### Claims Tracking

Each claim must have:
1. **Source:** Paper, experiment, or reasoning
2. **Evidence:** Data or citation
3. **Confidence:** High/Medium/Low

### Ablation Protocol

For each experiment component:
1. Run full model → Record baseline
2. Remove component → Measure delta
3. Document in `results/ablations/component_name.md`

### Reproducibility

- All experiments use `set.seed(42)` or equivalent
- Random states logged in `results/metadata.json`
- Code versions tracked via Git commits

---

## Heartbeat Monitoring

### 30-Minute Checks
- Slack for urgent messages/mentions
- Git status (collaborator updates)
- Disk space on development machine

### Daily Checks (2:00 AM)
- ArXiv new papers in relevant categories
- System health and process status

### Escalation Logic

1. **Cheap check** (script) → Change detected?
2. **If yes** → Escalate to GLM 5.0 for summarization
3. **If important** → Send Slack notification

---

## Cost Optimization

### Model Routing
- **All Operations:** GLM 5.0 (primary)
- **Deep Research:** Gemini Deep Research (when configured)
- **No Micropayments:** Using pre-configured API keys

### Token Management
- Main Communicator keeps context < 50k tokens
- Worker agents use fresh sessions per task
- Summarize and compress between phases

---

## Implementation Checklist

### Phase 1: Foundation
- [x] Slack integration configured
- [ ] GLM 5.0 configured as primary model
- [ ] Gemini Deep Research configured
- [ ] Workspace structure created

### Phase 2: Core Skills
- [ ] arxiv-watcher installed and configured
- [ ] Ralph Loop script created
- [ ] Git automation scripts created

### Phase 3: Workflow Automation
- [ ] Lobster workflows with approval gates
- [ ] HANDOFF.md generation templates
- [ ] Sign-off notification system

### Phase 4: Testing
- [ ] End-to-end research workflow test
- [ ] Sign-off flow test
- [ ] Ralph Loop experiment test

---

**End of RESEARCH.md**

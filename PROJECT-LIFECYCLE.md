# PROJECT-LIFECYCLE.md - Deep Research Project Workflow

**Following:** OpenAI Harness Engineering Principles
**Version:** 1.0.0
**Date:** 2026-02-24

---

## Overview

This document defines the **complete lifecycle** for deep research projects, from initial idea to production-ready implementation. The workflow separates **discussion/exploration** (human + Gemini) from **implementation** (OpenClaw agents).

---

## Phase Structure

### Phase 1: Discussion & Planning (Human + Slack)
**Goal:** Define problem, discuss approach, align on direction
**Channel:** Dedicated Slack channel per project
**Participants:** Humans only (no agents)
**Output:** `PROJECT.md` with high-level requirements

### Phase 2: Deep Research (Gemini Deep Research)
**Goal:** Comprehensive investigation of state-of-the-art
**Tool:** Gemini Deep Research (not OpenClaw yet)
**Trigger:** Human approval after Phase 1
**Output:** `research/DEEP-DIVE.md` with comprehensive findings

### Phase 3: Specification & Planning (OpenClaw Main Communicator)
**Goal:** Convert research into actionable specifications
**Agent:** Main Communicator (GLM 5.0)
**Trigger:** Human approval: "Proceed to implementation"
**Output:** `spec.md`, `AGENTS.md`, project structure

### Phase 4: Implementation (OpenClaw Worker Agents)
**Goal:** Build, test, validate following OpenAI guidelines
**Agents:** Worker sessions (GLM 5.0)
**Supervisor:** Main Communicator
**Trigger:** Human approval: "APPROVE"
**Output:** Production code, tests, documentation

### Phase 5: Review & Iteration
**Goal:** Human review, feedback, refinement
**Trigger:** Main Communicator sign-off request
**Output:** Approved or revised implementation

---

## Phase 1: Discussion & Planning

### When to Create a New Project

Create a new project when:
- Research topic requires multi-week investigation
- Implementation involves multiple components
- Team collaboration needed
- Experimental validation required

### Starting a New Project

**In Slack `#research-updates`:**
```
@ResearchAgentAPP START PROJECT: [Project Name]

Topic: [Brief description]
Goal: [What we want to achieve]
Team: [@mentions]

Please create project structure.
```

**Main Communicator will:**
1. Create dedicated Slack channel: `#project-[name]`
2. Generate project directory structure
3. Create `PROJECT.md` template
4. Invite specified team members

### Project Directory Structure

```
~/clawd/projects/[project-name]/
├── PROJECT.md              # High-level requirements
├── AGENTS.md               # Agent "table of contents"
├── DOCS/                   # Knowledge store (system of record)
│   ├── architecture/       # Design documentation
│   ├── plans/              # Execution plans
│   ├── decisions/          # Design decisions with rationale
│   └── quality/            # Quality standards & grading
├── spec.md                 # Detailed specifications
├── research/               # Phase 2 output
│   └── DEEP-DIVE.md        # Gemini research findings
├── src/                    # Source code (Phase 4)
├── tests/                  # Test suite
├── scripts/                # Automation scripts
└── results/                # Experiment results
```

### PROJECT.md Template

```markdown
# [Project Name]

## Objective
[Clear problem statement and goals]

## Success Criteria
- [ ] [Criteria 1 - measurable]
- [ ] [Criteria 2 - measurable]
- [ ] [Criteria 3 - measurable]

## Team
- Lead: [@mention]
- Contributors: [@mentions]
- Reviewers: [@mentions]

## Constraints
- Budget: [Compute costs, API limits]
- Tools: [GLM 5.0, Gemini Deep Research]
- Platform: [Deployment target]

## OpenAI Principles
- ✅ Humans steer, agents execute
- ✅ Repository as system of record
- ✅ Agent legibility first
- ✅ Enforce architecture mechanically
- ✅ Progressive disclosure
```

---

## Phase 2: Deep Research (Gemini Deep Research)

### Trigger

After Phase 1 discussion, human posts in project channel:
```
@ResearchAgentAPP Proceed to deep research
```

### Main Communicator Actions

**In Slack `#project-[name]`:**
```
[STATUS] Phase 2: Deep Research Starting

Using Gemini Deep Research to investigate:
[Key questions from PROJECT.md]

Estimated time: 24-48 hours
Output: research/DEEP-DIVE.md

Will notify when complete.
```

### Research Scope

Gemini Deep Research investigates:
1. **State-of-the-art** - Recent papers, techniques, approaches
2. **Technical feasibility** - Can this be built? What's needed?
3. **Comparative analysis** - Existing solutions, gaps, opportunities
4. **Implementation path** - How to build following OpenAI guidelines
5. **Risk assessment** - Technical, timeline, resource risks

### Output Format

`research/DEEP-DIVE.md`:
```markdown
# Deep Dive: [Project Topic]

## Executive Summary
[2-3 paragraph overview]

## State of the Art

### Recent Papers (2024-2026)
- [Paper 1] - [Key insight]
- [Paper 2] - [Key insight]

### Current Approaches
[Summary of existing solutions]

### Gaps and Opportunities
[What's missing, what we can contribute]

## Technical Feasibility

### Requirements
- [Hardware/Compute]
- [Data]
- [Libraries/Tools]

### Implementation Complexity
- Low: [...]
- Medium: [...]
- High: [...]

## Comparative Analysis

### Existing Solutions
| Solution | Pros | Cons |
|----------|------|------|
| [...]    | [...] | [...] |

### Our Approach
[How we'll be different/better]

## Implementation Path

Following OpenAI Harness Engineering:

### Architecture Principles
1. **Layered architecture** - [Specific layers]
2. **Dependency rules** - [What can depend on what]
3. **Provider pattern** - [Cross-cutting concerns]

### Technology Choices
- **Language:** [Rust/Python/TypeScript]
- **Framework:** [...]
- **Database:** [...]
- **Justification:** [Agent legibility, composability]

## Risk Assessment

### Technical Risks
- [Risk 1] - [Mitigation]

### Timeline Risks
- [Risk 2] - [Mitigation]

## Recommendations

### Go/No-Go Decision
**Recommendation:** [GO / NO-GO / RESEARCH MORE]

### Confidence Level
[High/Medium/Low]

### Next Steps
If approved:
1. [Step 1]
2. [Step 2]

---

**Generated by:** Gemini Deep Research
**Date:** [YYYY-MM-DD]
**Reviewed by:** Main Communicator
```

### Sign-Off Required

**Main Communicator posts to Slack:**
```
[SIGN-OFF REQUIRED]
Phase: Deep Research Complete

Summary: [2-3 sentences]

Recommendation: [GO / NO-GO]

Confidence: [High/Medium/Low]

Key Findings:
- [Finding 1]
- [Finding 2]

Next: If approved, will proceed to Phase 3 (Specification)

Awaiting: APPROVE to continue, PIVOT [new direction], or STOP
```

---

## Phase 3: Specification & Planning

### Trigger

Human posts in project channel:
```
APPROVE
```

### Main Communicator Actions

**Generates following OpenAI Harness Engineering artifacts:**

#### 1. AGENTS.md (The "Map")

```markdown
# AGENTS.md - [Project Name]

**Purpose:** Table of contents for agents working on this project

---

## Quick Start

**First time here? Read these in order:**
1. `PROJECT.md` - Project goals and success criteria
2. `spec.md` - Detailed technical specifications
3. `DOCS/architecture/README.md` - System architecture
4. `DOCS/quality/README.md` - Quality standards

---

## Core Principles

### OpenAI Harness Engineering
- **Humans steer, agents execute**
- **Repository as system of record** - All knowledge in `DOCS/`
- **Agent legibility first** - Code optimized for agent understanding
- **Enforce architecture mechanically** - Linters validate structure
- **Progressive disclosure** - Start small, dive deeper when needed

### Project-Specific Principles
1. [Principle 1]
2. [Principle 2]

---

## Domain Architecture

[Map to DOCS/architecture/]

### Layers
- [Layer 1]: [Purpose]
- [Layer 2]: [Purpose]
- [Layer 3]: [Purpose]

### Dependency Rules
- [Rule 1]
- [Rule 2]

---

## Quality Standards

[Map to DOCS/quality/]

### Must-Have
- [ ] All code tested
- [ ] Linter passes
- [ ] Documentation updated

### Nice-to-Have
- [ ] Benchmarks included
- [ ] Examples provided

---

## Workflow

### Development
1. Create feature branch: `feature/[name]`
2. Implement following `spec.md`
3. Run tests: `npm test`
4. Run linters: `npm run lint`
5. Create PR

### Review
- Agent-to-agent review required
- Human review optional unless requested
- All CI checks must pass

---

## Tools

### Available Skills
- [List available skills for this project]

### Development Tools
- `npm test` - Run tests
- `npm run lint` - Run linters
- `npm run format` - Format code
- `./scripts/dev.sh` - Start dev server

---

**Last Updated:** [Date]
**Version:** [Version]
```

#### 2. spec.md (Detailed Specifications)

```markdown
# Technical Specification

## System Overview
[High-level architecture description]

## Components

### Component 1: [Name]
**Purpose:** [What it does]
**Interface:** [API/protocol]
**Dependencies:** [What it needs]

### Component 2: [Name]
...

## Data Models
[Schema definitions, types]

## API Design
[Endpoints, protocols]

## Architecture Layers

Following OpenAI strict layering:

```
┌─────────────────────────────────┐
│  UI Layer                       │
│  - React components             │
│  - No business logic            │
└─────────────────────────────────┘
         ↓ (provider interface)
┌─────────────────────────────────┐
│  Runtime Layer                  │
│  - Business logic               │
│  - Orchestration                │
└─────────────────────────────────┘
         ↓ (provider interface)
┌─────────────────────────────────┐
│  Service Layer                  │
│  - Data access                 │
│  - External APIs                │
└─────────────────────────────────┘
         ↓ (provider interface)
┌─────────────────────────────────┐
│  Repository Layer               │
│  - Data storage                 │
└─────────────────────────────────┘
```

**Rules:**
- Downstream layers cannot import upstream
- Cross-cutting concerns use Provider pattern
- Enforced by linters

## Testing Strategy

### Unit Tests
- Coverage target: 80%
- All public APIs tested

### Integration Tests
- Critical paths tested
- End-to-end scenarios

### Quality Gates
- All tests must pass before merge
- Linters must pass
- Coverage must not decrease

## Performance Requirements

- [Service startup: < 800ms]
- [API response: < 200ms p95]
- [Memory usage: < 512MB]

## Security Requirements

- [Authentication: [Method]]
- [Authorization: [Method]]
- [Data encryption: [Standard]]
```

#### 3. DOCS/ Directory Structure

```
DOCS/
├── architecture/
│   ├── README.md           # Overview
│   ├── layers.md           # Layer definitions
│   ├── domains.md          # Business domain map
│   └── decisions/          # Architecture decisions
│       ├── 001-choose-rust.md
│       └── 002-use-postgres.md
├── plans/
│   ├── active/             # Current plans
│   ├── completed/          # Past plans
│   └── backlog.md          # Future work
├── quality/
│   ├── README.md           # Quality standards
│   ├── domains.md          # Quality grades per domain
│   └── golden-principles.md # "Taste" encoded mechanically
└── api/
    └── endpoints.md        # API documentation
```

---

## Phase 4: Implementation (OpenClaw Workers)

### Trigger

Human posts in project channel:
```
APPROVE
```

### Main Communicator Workflow

**In Slack `#project-[name]`:**
```
[STATUS] Phase 4: Implementation Starting

Spawning worker agents:
- Developer Agent (GLM 5.0) - Implementation
- Tester Agent (GLM 5.0) - Test suite
- Reviewer Agent (GLM 5.0) - Code review

Following OpenAI guidelines:
- Repository as system of record ✓
- Agent legibility first ✓
- Architecture enforced mechanically ✓

Estimated time: [Time]
Will notify when complete.
```

### Worker Session Orchestration

```
Main Communicator spawns sessions:

1. Developer Agent
   - Reads spec.md
   - Implements components
   - Writes to src/
   - Runs tests: npm test
   - Runs linters: npm run lint
   - Commits to feature branch
   - Creates PR

2. Tester Agent
   - Reviews PR
   - Runs test suite
   - Checks coverage
   - Posts comments if issues found

3. Reviewer Agent
   - Reviews code against spec.md
   - Validates architecture compliance
   - Checks against DOCS/architecture/
   - Approves or requests changes

4. Ralph Loop (if tests fail)
   - Automatically retry fixes
   - Until all tests pass
```

### Ralph Loop for Implementation

```bash
# scripts/implementation-ralph.sh
cd ~/clawd/projects/[project-name]

while ! npm test; do
  openclaw agent \
    --message "Fix failing tests for this project" \
    --workspace . \
    --session developer_001
  sleep 60
done
```

---

## Phase 5: Review & Iteration

### Trigger

Main Communicator posts to Slack:
```
[SIGN-OFF REQUIRED]
Phase: Implementation Complete

Summary: [What was built]

Files changed:
- [List of files]

Tests: [Pass/Fail]
Linter: [Pass/Fail]

Diff: [Link to PR]

Awaiting: APPROVE to merge, REDO [changes], or STOP
```

### Human Response Options

**APPROVE** - Merge to main
```
Main Communicator:
- Squashes commits
- Merges to main
- Posts: "[COMPLETE] Project [name] shipped!"
```

**REDO [instructions]** - Fix specific issues
```
Main Communicator:
- Spawns worker to address feedback
- Updates PR
- Requests new sign-off
```

**PIVOT [new direction]** - Change approach
```
Main Communicator:
- Updates spec.md
- Creates new implementation plan
- Requests approval
```

---

## OpenAI Harness Engineering Compliance

### ✅ "Give Agents a Map, Not a Manual"

**AGENTS.md** is ~100 lines, serves as table of contents
- Points to `DOCS/` for detailed info
- Progressive disclosure
- Easy to verify mechanically

### ✅ "Repository as System of Record"

**All knowledge in versioned files:**
- `DOCS/` - Documentation
- `spec.md` - Requirements
- `PROJECT.md` - Goals
- `memory/` - Daily logs

**External knowledge is illegible:**
- Slack discussions → Must be documented to be accessible
- Google Docs → Not accessible, copy to repo
- People's heads → Document or lost

### ✅ "Agent Legibility First"

**Code optimized for agent understanding:**
- Standard structure (boring > clever)
- Composable dependencies
- Typed interfaces
- Self-documenting code

### ✅ "Enforce Architecture Mechanically"

**Linter rules:**
```yaml
# .eslintrc.yaml
rules:
  - no-upstream-imports: error  # Can't import from lower layers
  - provider-only: error       # Cross-cutting via providers
  - max-file-size: error       # Prevent god files
```

### ✅ "Golden Principles"

**Encoded in DOCS/quality/golden-principles.md:**
```markdown
1. Shared utilities > hand-rolled helpers
2. Typed SDKs > YOLO data access
3. Standard patterns > custom inventions
4. Test coverage > 80%
```

**Enforced by:**
- Automated scans
- Refactoring PRs
- CI checks

---

## Project Status Tracking

### Active Projects

Stored in `~/clawd/ACTIVE_PROJECTS.md`:
```markdown
| Project | Phase | Lead | Status | ETA |
|---------|-------|------|--------|-----|
| [Name]  | [1-5] | [@] | [...] | [...] |
```

### Phase Transitions

**Phase 1 → 2:** Human: "Proceed to deep research"

**Phase 2 → 3:** Human: "APPROVE" (after reviewing DEEP-DIVE.md)

**Phase 3 → 4:** Human: "APPROVE" (after reviewing spec.md)

**Phase 4 → 5:** Main Communicator: "[SIGN-OFF REQUIRED]"

**Phase 5 → Complete:** Human: "APPROVE" (merge to main)

---

## Quick Reference Commands

### Human Commands (in Slack)

```
@ResearchAgentAPP START PROJECT: [name]
  - Begin new project

@ResearchAgentAPP STATUS PROJECT: [name]
  - Check project status

@ResearchAgentAPP STOP PROJECT: [name]
  - Cancel/hold project
```

### Main Communicator Automation

All project management handled by Main Communicator:
- Creates directories
- Spawns workers
- Tracks progress
- Handles sign-offs
- Generates reports

---

**End of PROJECT-LIFECYCLE.md**

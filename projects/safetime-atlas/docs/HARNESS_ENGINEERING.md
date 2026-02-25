# Harness Engineering Methodology

**Source:** OpenAI "Harness Engineering: leveraging Codex in an agent-first world"
**Date:** 2026-02-25
**Status:** MANDATORY for all research projects

---

## Core Philosophy

> Humans steer. Agents execute.

The primary job of human engineers is no longer to write code, but to:
1. Design environments
2. Specify intent
3. Build feedback loops that allow agents to do reliable work

---

## Key Principles

### 1. Progressive Disclosure

> Give agents a map, not a 1,000-page instruction manual.

**Do:**
- AGENTS.md is ~100 lines, serves as table of contents
- Deep details live in structured docs/ directory
- Specs are minimal, expanded just-in-time

**Don't:**
- Giant monolithic instruction files
- Everything marked "important" (nothing is then)
- Specs that rot instantly

### 2. Repository as System of Record

> Anything the agent can't access in-context effectively doesn't exist.

**Do:**
- All knowledge in repo, versioned
- External research captured as markdown
- Decisions documented as ADRs

**Don't:**
- Knowledge in Google Docs, chat threads, people's heads
- Unversioned external context

### 3. Mechanical Enforcement

> Enforce invariants, not micromanage implementations.

**Do:**
- Custom linters for architecture rules
- Structural tests for dependency direction
- Error messages that inject remediation instructions

**Don't:**
- Rely on humans to catch violations
- Subjective code review for mechanical rules

### 4. Ralph Loop (Self-Review)

> Agent produces → Reviewers attack → Agent fixes → Loop until ALL approve

**Do:**
- Workers submit to Ralph Loop automatically
- 2-3 hostile reviewers (code, tests, spec compliance)
- Iterate until all APPROVE

**Don't:**
- Block on human review for routine work
- Allow human bottlenecks in iteration

### 5. Minimal Blocking Gates

> Corrections are cheap, waiting is expensive.

**Sign-off required ONLY for:**
- External actions (publication, releases, public posts)
- Expensive compute (GPU jobs >1hr)
- Architecture changes (modifying core abstractions)

**NOT required for:**
- Routine implementation
- Bug fixes
- Refactoring
- Documentation updates

### 6. Continuous Garbage Collection

> Technical debt is like a high-interest loan: pay it down continuously.

**Do:**
- Recurring cleanup agent scans for drift
- Small refactoring PRs automerged
- "Golden principles" encoded mechanically

**Don't:**
- Weekly "cleanup days"
- Let debt compound
- Rely on humans to notice drift

---

## Workflow

```
Human Intent ──▶ Minimal Spec ──▶ Agent Executes
     │               │                   │
     │               ▼                   ▼
     │        Worker produces ──▶ Ralph Loop Review
     │                                  │
     │                    ┌─────────────┴─────────────┐
     │                    ▼                           ▼
     │               APPROVE                    REJECT
     │                    │                           │
     │                    ▼                           │
     │              Merge/Proceed                    │
     │                    │                           │
     └────────────────────┴───────────────────────────┘
                                  │
                                  ▼
                         Garbage Collection
                        (recurring cleanup)
```

---

## Spec Philosophy

### Bad: Comprehensive Upfront Spec

```markdown
# 50-page spec with every detail

## Phase 1
- [ ] 50 tasks with full details
- [ ] Every edge case documented
- [ ] Complete API specification

## Phase 2
- [ ] 40 more tasks
...
```

**Problem:** Overwhelms context, rots before used, can't verify freshness.

### Good: Progressive Spec

```markdown
# phase-0.md (1-2 pages)

## Goal
Validate SAE loading works.

## Tasks
- [ ] Install dependencies
- [ ] Load Gemma Scope SAE
- [ ] Run basic inference

## Definition of Done
- sae.encode(activations) returns sparse tensor
```

**Benefit:** Focused, verifiable, expanded when needed.

---

## Agent Legibility

> The repository is optimized first for agent legibility.

**Make accessible:**
- UI via Chrome DevTools Protocol
- Logs via local observability stack
- Metrics via PromQL/LogQL
- Tests via executable harness

**Principle:** If the agent can't see it, it doesn't exist for the agent.

---

## Golden Principles for This Project

1. **Parse at boundaries** — Validate data shapes, don't guess
2. **Shared utilities over hand-rolled helpers** — Keep invariants centralized
3. **Strict layer dependency** — Enforce architectural boundaries
4. **Structured logging** — Machine-readable, queryable
5. **Test coverage >80%** — Agents can't verify correctness without tests

---

## Citation

```bibtex
@article{openai2025harness,
  title={Harness Engineering: leveraging Codex in an agent-first world},
  author={OpenAI},
  year={2025},
  url={https://openai.com/index/harness-engineering/}
}
```

---

*This methodology is mandatory for all research projects. Deviations require explicit sign-off.*

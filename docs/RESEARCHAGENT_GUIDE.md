# ResearchAgent Interaction Guide

**Purpose:** How to work effectively with the ResearchAgent without impeding work or causing confusion.

---

## Channel Routing

| Channel | Purpose | When to Use |
|---------|---------|-------------|
| `#research-planning` | Project planning, spec creation, strategic discussion | Starting new projects, discussing approach |
| `#research-chat` | Q&A, casual discussion, progress updates | Questions, status checks, quick sync |
| `#research-updates` | Progress updates, completions, worker summaries | Passive monitoring of agent work |
| `#research-handoffs` | Sign-off requests, approvals, critical decisions | When agent needs your approval |

**Rule of thumb:**
- Planning/spec work → `#research-planning`
- Questions/chat → `#research-chat`
- "Just checking in" → Read `#research-updates` (agent posts there)
- Approvals → `#research-handoffs`

---

## How to Give Instructions

### Good Instructions (Clear Intent)

```
Start Phase 0 with Ralph Loop autonomy
```
```
Research Gemma Scope 2 and document in research/
```
```
Spawn a worker to implement the SAE validation script
```

**Why these work:**
- Clear intent, not micromanagement
- Agent figures out the "how"
- Result is verifiable

### Bad Instructions (Micromanagement)

```
Create a file called validate_sae.py and add these imports...
```
```
Run these exact commands in sequence...
```

**Why these fail:**
- Agent is better at implementation details than you
- Over-specifying limits agent's ability to adapt
- Creates confusion when agent makes reasonable deviations

---

## What to Expect

### Agent Autonomy Levels

| Level | Description | Human Role |
|-------|-------------|------------|
| **Full autonomy** | Agent plans, executes, reviews, commits | Monitor `#research-updates` |
| **Guided** | Agent proposes, you approve direction | Respond in planning channel |
| **Interactive** | Agent asks questions, you provide answers | Real-time collaboration |

### Default Mode: Full Autonomy with Ralph Loop

For most work:
1. You state intent
2. Agent spawns workers
3. Workers self-review via Ralph Loop
4. Agent commits and reports to `#research-updates`
5. You only intervene if something goes wrong

### When Agent Will Escalate to You

Agent will **proactively ask** when:
- Multiple valid approaches exist (needs judgment)
- External action required (publication, API calls)
- Expensive compute needed (GPU >1hr)
- Architecture change proposed
- Stuck after 3 Ralph Loop iterations

---

## Common Pitfalls to Avoid

### 1. Editing While Worker Runs

**Problem:** You edit files manually while a worker is working on them → conflicts, confusion

**Solution:** Wait for worker to complete and report, then provide feedback

### 2. Giving Multiple Conflicting Instructions

**Problem:** 
```
Start Phase 0
Actually wait, research this first
Never mind, just do the SAE thing
```

**Solution:** One clear instruction at a time. Let agent finish or explicitly cancel.

### 3. Asking "What are you doing?" Too Often

**Problem:** Constant check-ins interrupt agent flow

**Solution:** Check `#research-updates` for status. Agent posts there when milestones complete.

### 4. Responding to Heartbeats

**Problem:** Heartbeats are automated checks. Responding to them wastes your time.

**Solution:** Ignore heartbeat polls. Agent will reach out if something needs attention.

---

## Sign-Off Protocol

### What Needs Sign-Off

| Action | Command | Example |
|--------|---------|---------|
| GPU job | `SIGN job-XXX` | `SIGN job-005-oracle-training` |
| External action | `SIGN action-XXX` | `SIGN action-001-publish-paper` |
| Architecture change | `SIGN arch-XXX` | `SIGN arch-001-new-layer` |

### How Sign-Off Works

1. Agent posts request to `#research-handoffs`
2. You respond with `SIGN <id>` or `REJECT <id> [reason]`
3. Agent proceeds or adjusts

**Important:** Sign-off requests are blocking. Agent waits for your response.

---

## Monitoring Long-Running Work

### For Workers (Background Tasks)

Agent will:
- Post to `#research-updates` when starting
- Post milestones as they complete
- Post final result when done

You should:
- Read `#research-updates` periodically
- Only intervene if something clearly wrong

### For GPU Jobs

Agent will:
- Register job in `heartbeat-state.json`
- Check status every heartbeat
- Deliver scheduled reports automatically

You should:
- Trust the monitoring system
- Only ask if report is overdue

---

## Effective Communication Patterns

### Starting a New Project

```
#research-planning
@ResearchAgent There's a new project in projects/<name>. 
Read init.md and create a spec with Definition of Done.
```

Agent will:
1. Read the research
2. Ask clarifying questions if needed
3. Create spec in `docs/phases/phase-0.md`
4. Request sign-off if needed

### Checking Progress

```
#research-chat
@ResearchAgent Status on SafeTime-Atlas?
```

Agent will:
1. Check worker status
2. Summarize progress
3. Highlight blockers if any

### Providing Feedback

```
#research-planning
@ResearchAgent The spec looks good, but prioritize Gemma 3 over Gemma 2.
```

Agent will:
1. Update spec
2. Re-request sign-off if major change

### Stopping Work

```
#research-chat
@ResearchAgent Stop the Phase 0 worker.
```

Agent will:
1. Kill the worker session
2. Preserve any completed work
3. Report status

---

## The Harness Engineering Mindset

### Your Role: Orchestrator

You are **not** the implementer. You:
- Define **what** needs to be done
- Specify **why** it matters
- Provide **judgment** when choices exist
- Review **outcomes** not implementations

### Agent's Role: Executor

Agent:
- Figures out **how** to do it
- Handles **implementation details**
- **Self-reviews** via Ralph Loop
- **Escalates** only when needed

### Trust the Loop

```
You: Intent → Agent: Plan → Workers: Execute → Reviewers: Attack → Loop → Done
```

Your job is the **intent**. Trust the agent for the rest.

---

## Quick Reference Card

| You Want | Channel | What to Say |
|----------|---------|-------------|
| Start new project | `#research-planning` | "New project in projects/X, read init.md" |
| Check progress | `#research-chat` | "Status?" |
| Approve something | `#research-handoffs` | `SIGN <id>` |
| Stop work | `#research-chat` | "Stop the worker" |
| Change direction | `#research-planning` | "Pivot to X instead" |
| Ask a question | `#research-chat` | Just ask |

---

## Emergency Contacts

If agent is:
- **Stuck in loop** → `#research-chat` → "Kill worker and restart"
- **Going wrong direction** → `#research-chat` → "Stop. New direction: X"
- **Not responding** → Check `#research-updates` for last activity, then escalate

---

*This guide will evolve as we learn what works. Suggest updates in `#research-chat`.*

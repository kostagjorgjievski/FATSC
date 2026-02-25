---
name: gpu-jobs
description: "Managing GPU training jobs with sign-off protocol. Use when: (1) worker proposes GPU job, (2) monitoring active GPU jobs, (3) delivering GPU job reports. Requires human SIGN before execution."
metadata:
  { "openclaw": { "emoji": "🎮", "requires": { "anyBins": ["ssh", "nvidia-smi"] } } }
---

# GPU Jobs Skill

## When to Use

- Worker proposes GPU job >1hr
- Monitoring active GPU jobs
- Delivering scheduled reports

## Sign-Off Required

**NEVER start GPU job without SIGN.**

Human must respond:
- `SIGN job-XXX` → Execute
- `REJECT job-XXX [reason]` → Cancel

## Protocol

### 1. Worker Proposes

Worker creates: `~/clawd/gpu-jobs/pending/job-XXX.md`

Contains:
- Command
- Duration
- GPU count
- Purpose
- Dependencies

### 2. Orchestrator Requests Sign-Off

Post to `#research-handoffs`:
```
[SIGN-OFF REQUIRED] GPU Job Proposed
Job: job-XXX
Project: [name]
Duration: [time]
Awaiting: SIGN or REJECT
```

### 3. After SIGN

**IMMEDIATELY:**
1. Execute job
2. Register in `heartbeat-state.json`:
```json
{
  "activeProjects": [{
    "jobId": "job-XXX",
    "status": "running",
    "startedAt": "[timestamp]",
    "reportSchedule": "[time]"
  }]
}
```
3. Confirm: "Job started. Report at [time]."

### 4. Monitoring (Every Heartbeat)

- SSH to GPU server
- Run `nvidia-smi`
- If GPUs idle → JOB COMPLETE → **GENERATE REPORT IMMEDIATELY**

### 5. Report Delivery

Post to `#research-updates`:
- Duration
- Results
- Next steps

## Never

- Start without SIGN
- Auto-retry failed jobs
- Reply HEARTBEAT_OK if report overdue

## References

- [references/examples.md](references/examples.md) - Canonical examples of job proposals, sign-offs, and reports

## Job Queue

```
~/clawd/gpu-jobs/
├── pending/    # Awaiting SIGN
├── approved/   # Signed, running
├── completed/  # Done
└── rejected/   # Rejected with reason
```

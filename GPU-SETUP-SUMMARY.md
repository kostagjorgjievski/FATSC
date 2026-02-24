# GPU Setup Summary

**Date:** 2026-02-24

---

## What Was Added

### 1. Main Communicator Can Setup sp-1 ✅

**Skill Created:** `~/clawd/skills/setup-sp1-remote.md`

When you say:
```
@ResearchAgentAPP Set up sp-1 access
```

Main Communicator will:
1. Generate SSH key (`~/.ssh/openclaw_sp1`)
2. Copy key to sp-1 using password
3. Test connection and GPU availability
4. Install sandbox scripts on remote
5. Report success

**No manual setup needed** - agent handles it all.

---

### 2. GPU Job Handoff & Signature System ✅

**System:** `~/clawd/skills/gpu-job-handoff.md`
**Config:** `~/clawd/config/gpu-job-queue.yaml`
**Queue:** `~/clawd/gpu-jobs/{pending,approved,running,completed,failed,rejected}/`

**How It Works:**

**Step 1: Worker Proposes Job**
```
Worker creates proposal with:
- Command: python train.py --epochs 100
- GPU Count: 1
- Duration: ~24 hours
- Purpose: [what this accomplishes]
- Dependencies: [data, config, etc.]
- Risks: [potential issues]
```

**Step 2: Main Communicator Requests Signature**
```
@here [SIGN-OFF REQUIRED] GPU Job Proposed

Job: job-20260224-103000
Project: transformer-training
Command: python train.py --epochs 100
GPUs: 1
Duration: ~24 hours
Cost: 24 GPU-hours

Review: ~/clawd/gpu-jobs/pending/job-20260224-103000.md

Awaiting: SIGN job-20260224-103000
Or: REJECT job-20260224-103000 [reason]
```

**Step 3: Human Signs**
```
@ResearchAgentAPP SIGN job-20260224-103000
```

**Step 4: Main Communicator Executes**
```
✅ Job APPROVED - Starting NOW...
GPU Assigned: 0
Monitor: @ResearchAgentAPP STATUS GPU job-20260224-103000
```

**Step 5: Monitor Until Complete**
- GPU utilization checks
- Progress updates
- Completion notification

---

## Key Rules

### Workers CANNOT:
- ❌ Start GPU jobs without SIGN
- ❌ Modify approved jobs without new SIGN
- ❌ Use unassigned GPUs
- ❌ Auto-retry failed GPU jobs (wastes resources)

### Workers CAN:
- ✅ Propose GPU jobs with details
- ✅ Run CPU tests autonomously
- ✅ Prepare and validate data
- ✅ Monitor their approved jobs

### Human Controls:
- ✅ Must SIGN all GPU jobs
- ✅ Can REJECT with reason
- ✅ Can MODIFY before signing
- ✅ Full visibility into queue

---

## No Random Experiments

**Before:** Worker could start training immediately
**After:** Worker must propose → human reviews → human signs → then starts

**This prevents:**
- Accidentally running 1000 epoch jobs
- Training with wrong hyperparameters
- Wasting GPU time on buggy code
- Multiple jobs starting simultaneously

---

## Quick Commands

### For Human
```
@ResearchAgentAPP Set up sp-1 access           # One-time setup
@ResearchAgentAPP LIST GPU JOBS pending        # See proposed jobs
@ResearchAgentAPP SIGN job-20260224-103000     # Approve job
@ResearchAgentAPP REJECT job-id "reason"       # Reject job
@ResearchAgentAPP STATUS GPU job-id            # Monitor job
```

### For Workers
```python
# Propose GPU job
create_gpu_job_proposal(
    project="my-project",
    command="python train.py --epochs 100",
    gpu_count=1,
    duration="24 hours",
    purpose="Train baseline model"
)

# DO NOT just run:
# subprocess.run(["python", "train.py"])  # WRONG - blocked!
```

---

## Status

| Component | Status |
|-----------|--------|
| sp-1 SSH setup skill | ✅ Ready |
| GPU job queue system | ✅ Configured |
| Signature workflow | ✅ Implemented |
| Worker restrictions | ✅ Enforced |
| Job tracking | ✅ Active |

---

**Next Time You Need GPU Training:**

1. Worker proposes job with details
2. Main Communicator posts to Slack for signature
3. You review and SIGN or REJECT
4. Job executes only after SIGN

**No random experiments. No wasted GPU time. You're in control.**

# GPU Job Handoff & Signature System

**Purpose:** Prevent random experiments from running on GPUs without explicit human approval

---

## Handoff Workflow

### 1. Worker Proposes GPU Job

**Worker creates proposal:**
```
[SIGN-OFF REQUIRED] GPU Job Proposal

Project: [project-name]
Job Type: [training/experiment/evaluation]
Command: python train.py --epochs 100 --lr 0.001
GPU Required: 1
Estimated Duration: 24 hours
Estimated Cost: GPU-hours, electricity
Purpose: [What this job accomplishes]

Dependencies:
- Data: /data/dataset (verified exists)
- Checkpoint: None (starting fresh)
- Config: configs/base.yaml (validated)

Risks:
- [Potential issue 1]
- [Potential issue 2]

Human Approval Required: YES
Awaiting: SIGN or REJECT
```

### 2. Human Reviews and Signs

**Human options:**

```
SIGN [job-id]              # Approve and execute
SIGN [job-id] --gpu=0      # Approve with specific GPU
REJECT [job-id] [reason]   # Reject with reason
MODIFY [job-id] [changes]  # Request modifications
```

### 3. Main Communicator Executes

**Only after SIGN received:**
```
[GPU JOB STARTING] Job: [job-id]
Project: [project-name]
GPU Assigned: [gpu-id]
Command: [command]
Started: [timestamp]
Estimated Completion: [timestamp]

Monitor: @ResearchAgentAPP STATUS GPU [job-id]
```

---

## Approval Gates

### Requires SIGN (Human Approval):

| Action | Reason | Approval |
|--------|--------|----------|
| Start training job | Consumes GPU time | ✅ SIGN required |
| Run experiment sweep | Multi-GPU usage | ✅ SIGN required |
| Resume interrupted training | May be wasted if buggy | ✅ SIGN required |
| Change hyperparameters | Affects results | ✅ SIGN required |
| >1 hour training | Expensive compute | ✅ SIGN required |

### Autonomous (No Approval):

| Action | Reason | Approval |
|--------|--------|----------|
| Test code (CPU) | Quick validation | ❌ Autonomous |
| Quick debug runs | <5 minutes | ❌ Autonomous |
| Data validation | Prepares for training | ❌ Autonomous |
| Code review | Quality check | ❌ Autonomous |
| Dry-run training | Validates config | ❌ Autonomous |

---

## Job Queue System

### Pending Approval (Stored in `~/clawd/gpu-jobs/pending/`)

```
job-20260224-001-pending.md:
  - Proposed by: worker-gpu-001
  - Project: transformer-training
  - Command: python train.py --epochs 100
  - Status: AWAITING_SIGNATURE
```

### Approved (Stored in `~/clawd/gpu-jobs/approved/`)

```
job-20260224-001-approved.md:
  - Proposed: 2026-02-24 10:30:00
  - Signed: 2026-02-24 10:35:00
  - Signed by: @human
  - GPU Assigned: 0
  - Status: RUNNING
```

### Completed (Stored in `~/clawd/gpu-jobs/completed/`)

```
job-20260224-001-complete.md:
  - Started: 2026-02-24 10:40:00
  - Completed: 2026-02-25 08:20:00
  - Duration: 21h 40m
  - Exit Code: 0
  - GPU Used: 0
  - Status: SUCCESS
```

---

## Main Communicator Workflow

### When Worker Requests GPU Job:

1. **Validate Request:**
   ```python
   def validate_gpu_job(proposal):
       # Check command is safe
       assert not contains_destructive_commands(proposal.command)

       # Check data exists
       assert path_exists(proposal.data_path)

       # Check GPU availability
       assert gpu_available(proposal.gpu_count)

       # Estimate cost
       cost = estimate_cost(proposal.duration)
       proposal.estimated_cost = cost

       return True
   ```

2. **Create Proposal Document:**
   ```bash
   cat > ~/clawd/gpu-jobs/pending/job-$(date +%Y%m%d-%H%M%S).md << EOF
   # GPU Job Proposal

   **Job ID:** job-$(date +%Y%m%d-%H%M%S)
   **Project:** $project_name
   **Worker:** $worker_id

   ## Job Details
   **Command:** $command
   **GPU Count:** $gpu_count
   **Estimated Duration:** $duration
   **Estimated Cost:** $cost

   ## Purpose
   $purpose

   ## Dependencies
   - Data: $data_path ✓
   - Config: $config_path ✓
   - Checkpoint: $checkpoint_path

   ## Risks
   $risks

   ---

   **Awaiting Human Signature**
   **Status:** AWAITING_SIGNATURE
   EOF
   ```

3. **Request Signature:**
   ```
   @ResearchAgentAPP [SIGN-OFF REQUIRED] GPU Job Proposed

   Job: job-20260224-103000
   Project: transformer-training
   Command: python train.py --epochs 100
   GPUs: 1
   Duration: ~24 hours
   Cost: 24 GPU-hours

   Full proposal: ~/clawd/gpu-jobs/pending/job-20260224-103000.md

   Awaiting: SIGN or REJECT
   ```

4. **Wait for Signature:**
   - Do NOT start job
   - Monitor for human response
   - If timeout (1 hour): Remind human

5. **After SIGN:**
   - Move proposal to `approved/`
   - Assign GPU(s)
   - Execute on sp-1
   - Monitor progress
   - Report completion

---

## Human Commands

### Review Pending Jobs
```
@ResearchAgentAPP LIST GPU JOBS pending
```

**Response:**
```
Pending GPU Jobs (awaiting signature):

1. job-20260224-103000
   Project: transformer-training
   Command: python train.py --epochs 100
   GPUs: 1
   Duration: ~24h
   Proposed: 5 minutes ago

2. job-20260224-104500
   Project: diffusion-training
   Command: python train.py --epochs 50
   GPUs: 2
   Duration: ~12h
   Proposed: 2 minutes ago
```

### Approve Job
```
@ResearchAgentAPP SIGN job-20260224-103000
```

**Response:**
```
✅ Job job-20260224-103000 SIGNED

Project: transformer-training
GPU Assigned: 0
Starting NOW...

Monitor: @ResearchAgentAPP STATUS GPU job-20260224-103000
```

### Reject Job
```
@ResearchAgentAPP REJECT job-20260224-103000 "Too many epochs, reduce to 50"
```

**Response:**
```
❌ Job job-20260224-103000 REJECTED

Reason: Too many epochs, reduce to 50
Worker notified to resubmit with modifications
```

### Monitor Job
```
@ResearchAgentAPP STATUS GPU job-20260224-103000
```

**Response:**
```
GPU Job Status: job-20260224-103000

State: RUNNING
Started: 2026-02-24 10:40:00
Elapsed: 2h 15m
ETA: 2026-02-25 08:20:00
GPU: 0 (NVIDIA 3080 TI, 11.2GB/12GB used)
Loss: 0.0234 (↓ 15% from start)
Latest checkpoint: outputs/checkpoints/epoch_10.pt

No issues detected
```

---

## Worker Behavior

### Worker CAN:

1. **Propose GPU jobs** with full details
2. **Run CPU tests** to validate code
3. **Prepare data** for training
4. **Validate configs** before proposing
5. **Monitor their own jobs** after approval
6. **Request modifications** to rejected proposals

### Worker CANNOT:

1. **Start GPU jobs** without SIGN
2. **Modify approved jobs** without new SIGN
3. **Use unassigned GPUs**
4. **Run jobs >1 hour** without approval
5. **Submit jobs** without proposal document

---

## Ralph Loop Modification for GPU Jobs

**Standard Ralph Loop:** Auto-retry until tests pass

**GPU Ralph Loop:**
```
while ! job_complete; do
    if job_failed; then
        # DO NOT auto-restart GPU jobs
        notify_human "GPU job failed, review required"
        create_failure_report
        break
    fi
done
```

**Why:** GPU jobs are expensive and failures may require investigation. Auto-retry could waste GPU time.

---

## Configuration

### Job Queue Directory
```bash
mkdir -p ~/clawd/gpu-jobs/{pending,approved,completed,rejected}
```

### Environment Variables
```bash
export OPENCLAW_GPU_JOB_QUEUE="$HOME/clawd/gpu-jobs"
export OPENCLAW_GPU_AUTO_APPROVE="false"  # Never auto-approve GPU jobs
export OPENCLAW_GPU_MAX_DURATION="48h"    # Max job duration
export OPENCLAW_GPU_MAX_CONCURRENT="10"   # Max concurrent jobs
```

### Slack Notifications
```
[GPU JOB AWAITING SIGNATURE]
Job: job-20260224-103000
Project: transformer-training
Review: ~/clawd/gpu-jobs/pending/job-20260224-103000.md

Approve: @ResearchAgentAPP SIGN job-20260224-103000
Reject: @ResearchAgentAPP REJECT job-20260224-103000 [reason]
```

---

## Example Complete Flow

### 1. Worker Creates Proposal

**Worker (gpu-worker-001):**
```python
# After validating code and data
create_gpu_job_proposal(
    project="transformer-training",
    command="python train.py --epochs 100 --batch-size 32",
    gpu_count=1,
    estimated_duration="24 hours",
    purpose="Train baseline transformer model"
)
```

### 2. Main Communicator Reviews and Posts

**Main Communicator posts to Slack:**
```
@here [SIGN-OFF REQUIRED] GPU Job Proposed

Job: job-20260224-103000
Project: transformer-training
Command: python train.py --epochs 100 --batch-size 32
GPU Count: 1
Estimated Duration: 24 hours
Estimated Cost: 24 GPU-hours (~$X in electricity)

Purpose: Train baseline transformer model on custom dataset

Worker: gpu-worker-001
Proposal: ~/clawd/gpu-jobs/pending/job-20260224-103000.md

Review full proposal before signing

Awaiting: SIGN job-20260224-103000
Or: REJECT job-20260224-103000 [reason]
```

### 3. Human Reviews and Signs

**Human:**
```
@ResearchAgentAPP SIGN job-20260224-103000
```

### 4. Main Communicator Executes

**Main Communicator:**
```
✅ Job job-20260224-103000 APPROVED

GPU Assigned: 0 (NVIDIA 3080 TI)
Starting NOW...

Project: transformer-training
Command: python train.py --epochs 100 --batch-size 32
Working Directory: /home/kosta/projects/transformer-training
Monitor: @ResearchAgentAPP STATUS GPU job-20260224-103000
```

**Executes on sp-1:**
```bash
ssh sp-1 << 'EOF'
cd /home/kosta/projects/transformer-training
source venv/bin/activate
export CUDA_VISIBLE_DEVICES=0
nohup python train.py --epochs 100 --batch-size 32 \
    > outputs/logs/job-20260224-103000.log 2>&1 &
EOF
```

### 5. Monitor Until Complete

**Main Communicator monitors:**
- GPU utilization (nvidia-smi)
- Log files for errors
- Checkpoints being saved
- Progress every 30 minutes

**Status updates:**
```
[GPU JOB UPDATE] job-20260224-103000
Progress: 45% (epoch 45/100)
Loss: 0.0198 (↓ 80% from start)
GPU: 0 (85% utilization, 10.2GB/12GB)
ETA: 2026-02-25 06:30:00
```

### 6. Completion

**Main Communicator posts:**
```
[GPU JOB COMPLETE] job-20260224-103000

Project: transformer-training
Duration: 22h 15m
Exit Code: 0
Final Loss: 0.0034
Checkpoint: outputs/checkpoints/final.pt
Results: outputs/results/final_results.json

✅ Training successful

Review: @ResearchAgentAPP REVIEW job-20260224-103000
```

---

**This system ensures:**
- ✅ No random experiments run without approval
- ✅ Humans see all GPU job proposals before execution
- ✅ Clear audit trail of all GPU jobs
- ✅ Workers can propose but not execute without SIGN
- ✅ Failed GPU jobs don't auto-retry (wastes resources)
- ✅ All GPU usage is tracked and monitored

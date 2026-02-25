# GPU Jobs Examples

Canonical examples for the gpu-jobs skill.

---

## Example 1: Job Proposal File

**Location:** `~/clawd/gpu-jobs/pending/job-042-oracle-training.md`

```markdown
# GPU Job Proposal: job-042-oracle-training

## Purpose
Train oracles for FATSC project on ETTh1 dataset.

## Command
```bash
cd /home/kosta/projects/FATSC
python run.py --model TimesNet --dataset ETTh1 --gpus 4
```

## Duration
~6 hours

## GPU Count
4x NVIDIA 3080 Ti

## Dependencies
- Data: ETTh1 dataset already downloaded
- Model: TimesNet config in configs/TimesNet_ETTh1.yaml

## Expected Output
- Trained oracle in `checkpoints/TimesNet_ETTh1/`
- Training log in `logs/TimesNet_ETTh1.log`

## Requested By
ResearchAgent (from Slack #research-planning)

## Timestamp
2026-02-25 10:30:00 UTC
```

---

## Example 2: Sign-Off Request (Slack)

**Channel:** `#research-handoffs`

```
[SIGN-OFF REQUIRED]
Job: job-042-oracle-training
Project: FATSC
Duration: ~6 hours
GPUs: 4x 3080 Ti
Purpose: Train TimesNet oracles on ETTh1

Command:
cd /home/kosta/projects/FATSC && python run.py --model TimesNet --dataset ETTh1 --gpus 4

Awaiting: SIGN job-042-oracle-training or REJECT job-042-oracle-training [reason]
```

---

## Example 3: Human Sign-Off (Slack)

**Channel:** `#research-handoffs`

```
SIGN job-042-oracle-training
```

---

## Example 4: Job Registration (heartbeat-state.json)

**After SIGN, immediately update:**

```json
{
  "lastChecks": {
    "slack_triage": 1771990800,
    "git_status": 1771990800
  },
  "activeProjects": [{
    "name": "FATSC",
    "type": "gpu-job",
    "jobId": "job-042-oracle-training",
    "location": "sp-1:/home/kosta/projects/FATSC",
    "status": "running",
    "startedAt": "2026-02-25T10:35:00+08:00",
    "expectedEnd": "2026-02-25T16:35:00+08:00",
    "reportSchedule": "16:35",
    "pendingAction": "deliver completion report"
  }]
}
```

---

## Example 5: Heartbeat Check (GPU Monitoring)

**Every heartbeat, SSH to sp-1 and run:**

```bash
ssh -i ~/.ssh/openclaw_sp1 kosta@sp-1 "nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader"
```

**Output interpretation:**
- `0%, 0%, 0%, 0%` → All GPUs idle → **JOB COMPLETE** → Generate report
- `95%, 92%, 88%, 91%` → GPUs busy → Continue monitoring
- `0%, 95%, 0%, 0%` → Only 1 GPU active → May indicate issue

---

## Example 6: Completion Report (Slack)

**Channel:** `#research-updates`

```
[GPU JOB COMPLETE]
Job: job-042-oracle-training
Project: FATSC
Duration: 5h 47m (started 10:35, ended 16:22)

Results:
• Trained 4 TimesNet oracles on ETTh1
• Best MSE: 0.412 (oracle-2)
• Checkpoints saved to sp-1:/home/kosta/projects/FATSC/checkpoints/

Logs: sp-1:/home/kosta/projects/FATSC/logs/TimesNet_ETTh1.log

Next Steps:
• Ready to evaluate on test set
• Need sign-off for ETTh2 training (job-043)
```

---

## Example 7: Rejection with Reason

**Channel:** `#research-handoffs`

```
REJECT job-042-oracle-training

Reason: ETTh1 dataset has known issues with missing values in February.
Please:
1. Run data validation first
2. Use ETTh2 instead, or
3. Add missing value handling to preprocessing

Resubmit with fix or alternative dataset.
```

---

## Example 8: Report Overdue (What NOT to Do)

**BAD:**
```
HEARTBEAT_OK
```

**GOOD:**
```
[ALERT] GPU job job-042 report overdue

Expected: 16:35
Current: 17:00

Checking status...
[results of nvidia-smi check]

If job complete: Generate report now
If job still running: Update expected end time
```

---

*These examples demonstrate the complete GPU job lifecycle.*

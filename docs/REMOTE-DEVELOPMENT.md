# Remote Development Guide - sp-1 GPU Server

**For:** Projects requiring GPU training on remote server

---

## Overview

The sp-1 server provides access to **10x NVIDIA 3080 TI GPUs** for training and inference. Workers are sandboxed to their project directories with security restrictions to prevent destructive operations.

---

## Remote Server Details

| Property | Value |
|----------|-------|
| **Hostname** | sp-1 |
| **User** | kosta |
| **Base Path** | /home/kosta/projects |
| **GPUs** | 10x NVIDIA 3080 TI (12GB each) |
| **SSH Key** | ~/.ssh/openclaw_sp1 |

---

## Security Model

### Worker Sandboxing

✅ **Workers CAN:**
- Access their project directory only
- Run Python scripts
- Use Git
- Install packages via pip
- Read/write project data
- Access assigned GPU

❌ **Workers CANNOT:**
- Access other project directories
- Run destructive commands (rm -rf /, dd, mkfs, etc.)
- Navigate outside project folder
- Execute arbitrary shell commands
- Access system directories

### Command Validation

All commands are validated before execution:

**Blocked Patterns:**
- `rm -rf /`
- `dd if=/dev`
- `mkfs.*`
- `shutdown`, `reboot`
- Path traversal (`../../../etc/passwd`)
- Absolute paths outside project

**Allowed Commands:**
- `python`, `python3`, `pip`
- `git`
- `pytest`
- `nvidia-smi`
- `cat`, `grep`, `ls`
- `cd` (within project only)

---

## Setup

### Initial Setup (One-Time)

**1. Configure SSH Access:**
```bash
cd ~/clawd/scripts
./setup-remote-access.sh
```

This will:
- Copy SSH public key to sp-1
- Test connection
- Configure SSH config

**2. Setup Sandbox on Remote:**
```bash
# SSH to sp-1
ssh kosta@sp-1

# Run sandbox setup
bash ~/clawd/scripts/remote/setup-sandbox-on-remote.sh
```

This will:
- Create restricted shell wrapper
- Setup command validator
- Create project management tools
- Configure GPU allocator

### Creating a Remote Project

**Option 1: Via Slack**
```
@ResearchAgentAPP START PROJECT: [name] --remote
```

**Option 2: Manual**
```bash
cd ~/clawd/scripts/remote
./remote-project-scaffolder.sh my-project 3.10
```

This creates:
- Remote directory: `/home/kosta/projects/my-project/`
- Python venv with PyTorch + CUDA
- Git repository
- Project structure (src/, tests/, data/, outputs/, checkpoints/)
- Local reference with SSH alias

---

## Usage

### Quick Start

```bash
# SSH directly to project (uses alias)
ssh project-my-project

# Or SSH and navigate
ssh sp-1
cd /home/kosta/projects/my-project
source venv/bin/activate
```

### GPU Management

```bash
# Check all GPUs
nvidia-smi

# Monitor in real-time
watch -n 1 nvidia-smi

# Using the GPU allocator
openclaw-gpu status
openclaw-gpu allocate worker-001
```

### Running Training

```bash
# Activate venv
source venv/bin/activate

# Set GPU (if not already set)
export CUDA_VISIBLE_DEVICES=0

# Run training
python train.py --epochs 100 --batch-size 32

# Or use the project manager
openclaw-project shell my-project
# Now in sandbox, run your training
```

### File Synchronization

```bash
# From local to remote
rsync -avz --progress src/ sp-1:/home/kosta/projects/my-project/src/

# From remote to local
rsync -avz --progress sp-1:/home/kosta/projects/my-project/outputs/ ./outputs/

# Using project alias
rsync -avz --progress src/ project-my-project:src/
```

---

## Project Lifecycle with Remote Development

### Phase 1: Discussion & Planning (Same)
- Discuss in Slack channel
- Define goals and success criteria
- **No change from local workflow**

### Phase 2: Deep Research (Same)
- Gemini Deep Research investigates
- Output: `research/DEEP-DIVE.md`
- **No change from local workflow**

### Phase 3: Specification (Modified)
- Main Communicator creates specs
- **New:** Select execution mode: `local` or `remote`
- If `remote`, specify:
  - GPU requirements
  - Estimated training time
  - Resource needs

### Phase 4: Implementation (Modified for Remote)

**If Remote:**

1. **Setup Remote Project**
   ```bash
   @ResearchAgentAPP Setup remote project
   ```

2. **Spawn GPU Workers**
   - Main Communicator spawns `gpu-worker` sessions
   - Workers connect to sp-1 via SSH
   - Workers execute in sandboxed project directory

3. **Execute Training**
   - Workers run training scripts
   - Main Communicator monitors progress
   - Outputs sync back to local

4. **Ralph Loop (Remote)**
   - If tests fail, workers auto-retry
   - Runs on remote GPU server
   - Logs sync back

### Phase 5: Review & Iteration (Same)
- Review results
- Approve or request changes
- **No change from local workflow**

---

## Worker Execution Modes

### Interactive Mode
**Purpose:** Development, debugging, experimentation
**Approval:** Not required
**Timeout:** None (until disconnected)

```bash
# Worker enters project shell
openclaw-project shell my-project

# Now in sandbox, can run commands interactively
python train.py --debug
```

### Batch Mode
**Purpose:** Long-running training jobs
**Approval:** Required
**Timeout:** Up to 48 hours

```bash
# Submit batch job
@ResearchAgentAPP Run training on sp-1
# Command: python train.py --epochs 1000

# Monitor progress
@ResearchAgentAPP Check job status
```

### Experiment Mode
**Purpose:** Automated experiments with retries
**Approval:** Required
**Max Concurrent:** 10 (one per GPU)
**Auto Retry:** Yes (up to 3 attempts)

```bash
# Run experiment suite
@ResearchAgentAPP Run experiments: sweep-learning-rates
# Will run all experiments, retry failures automatically
```

---

## Troubleshooting

### SSH Connection Issues

**Problem:** Cannot connect to sp-1
```bash
# Check SSH key
ls -la ~/.ssh/openclaw_sp1*

# Test connection
ssh -v sp-1

# Re-setup if needed
cd ~/clawd/scripts
./setup-remote-access.sh
```

**Problem:** Permission denied
```bash
# Verify key on remote
ssh sp-1 "cat ~/.ssh/authorized_keys | grep openclaw"

# If missing, re-run setup
./setup-remote-access.sh
```

### GPU Issues

**Problem:** CUDA out of memory
```bash
# Check GPU memory
nvidia-smi

# Use smaller batch size
export CUDA_VISIBLE_DEVICES=0
python train.py --batch-size 16

# Clear GPU cache
python -c "import torch; torch.cuda.empty_cache()"
```

**Problem:** GPU not available
```bash
# Check GPU count
nvidia-smi --query-gpu=count --format=csv,noheader

# Check CUDA
python -c "import torch; print(torch.cuda.is_available())"

# Reinstall PyTorch with CUDA
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

### Sandbox Issues

**Problem:** Command blocked
```bash
# Check why command was blocked
# Review security-wrapper.sh blocked patterns

# Use allowed command alternative
# Instead of: rm -rf data/
# Use: rm -r data/ (with confirmation)
```

**Problem:** Cannot access file
```bash
# Check you're in project directory
pwd
# Should show: /home/kosta/projects/my-project

# Check file exists
ls -la

# Check permissions
ls -la file.txt
```

### Performance Issues

**Problem:** Training slow
```bash
# Check GPU utilization
nvidia-smi

# If GPU utilization < 80%:
# - Increase batch size
# - Check for CPU bottleneck
# - Use DataLoader with num_workers

# Monitor during training
watch -n 1 nvidia-smi
```

**Problem:** SSH slow/laggy
```bash
# Use SSH config with compression
# Add to ~/.ssh/config:
Host sp-1
    Compression yes
    Ciphers aes128-ctr,aes192-ctr,aes256-ctr
```

---

## Best Practices

### DO ✅

1. **Always activate venv** before running scripts
   ```bash
   source venv/bin/activate
   ```

2. **Use GPU allocator** for fair resource sharing
   ```bash
   openclaw-gpu allocate worker-001
   ```

3. **Monitor training** with TensorBoard or W&B
   ```bash
   tensorboard --logdir outputs/logs
   wandb login
   ```

4. **Sync files regularly** between local and remote
   ```bash
   rsync -avz src/ sp-1:~/projects/my-project/src/
   ```

5. **Check GPU status** before starting long jobs
   ```bash
   nvidia-smi
   ```

### DON'T ❌

1. **Don't run without venv** (system Python may be outdated)
   ```bash
   # Wrong
   python train.py

   # Right
   source venv/bin/activate
   python train.py
   ```

2. **Don't use all GPUs** without checking (others may be training)
   ```bash
   # Wrong
   CUDA_VISIBLE_DEVICES=""  # Uses all GPUs

   # Right
   export CUDA_VISIBLE_DEVICES=0  # Use specific GPU
   ```

3. **Don't leave training running** when done wasting GPU
   ```bash
   # Check your processes
   nvidia-smi

   # Kill if done
   pkill -9 python
   ```

4. **Don't store large files** in project (use /data or scratch)
   ```bash
   # Wrong
   cp /huge/dataset.tar.gz ~/projects/my-project/

   # Right
   ln -s /data/datasets/huge ~/projects/my-project/data
   ```

5. **Don't use destructive commands** (they're blocked anyway)
   ```bash
   # Blocked
   rm -rf /home/kosta/projects/

   # Use project manager instead
   openclaw-project shell my-project
   # Now safely rm within project
   ```

---

## Advanced Usage

### Custom SSH Config

```bash
# Add to ~/.ssh/config
Host project-my-project
    HostName sp-1
    User kosta
    IdentityFile ~/.ssh/openclaw_sp1
    RemoteCommand cd /home/kosta/projects/my-project && exec \$SHELL
    RequestTTY yes
```

Now `ssh project-my-project` drops you directly in the project.

### Batch Script Submission

```bash
# Create batch script
cat > ~/clawd/scripts/train-remote.sh << 'EOF'
#!/bin/bash
ssh sp-1 << 'REMOTE'
cd /home/kosta/projects/my-project
source venv/bin/activate
export CUDA_VISIBLE_DEVICES=0
python train.py --epochs 100
REMOTE
EOF

chmod +x ~/clawd/scripts/train-remote.sh
./train-remote.sh
```

### Parallel Experiments

```bash
# Run on multiple GPUs in parallel
for gpu in {0..4}; do
    ssh sp-1 "
        cd /home/kosta/projects/my-project
        source venv/bin/activate
        export CUDA_VISIBLE_DEVICES=$gpu
        nohup python train.py --lr 0.0$((gpu+1)) > outputs/gpu_$gpu.log 2>&1 &
    " &
done
```

---

## Monitoring and Logging

### Training Logs

```bash
# View live logs
ssh sp-1 "tail -f /home/kosta/projects/my-project/outputs/train.log"

# Or use project alias
ssh project-my-project "tail -f outputs/train.log"
```

### TensorBoard

```bash
# Start TensorBoard on remote
ssh sp-1 << 'EOF'
cd /home/kosta/projects/my-project
source venv/bin/activate
tensorboard --logdir outputs/logs --host 0.0.0.0 --port 6006
EOF

# Forward to local
ssh -L 6006:localhost:6006 sp-1
# Now open http://localhost:6006
```

### W&B Integration

```bash
# In training script
import wandb
wandb.init(project="my-project", entity="your-team")

# Sync automatically
```

---

## Resource Limits

| Resource | Limit | Notes |
|----------|-------|-------|
| Max memory per worker | 64GB | System RAM |
| Max GPUs per worker | 1 | Fair allocation |
| Max training duration | 48h | For batch jobs |
| Max concurrent workers | 10 | One per GPU |
| Project disk quota | None* | *Use responsibly |

---

## Security Audit

### What's Logged

- All SSH connections
- All commands executed (via `openclaw-validate-cmd`)
- GPU allocations
- Project creation/deletion

### Log Locations

- **Local:** `~/clawd/logs/`
- **Remote:** `/var/log/openclaw-sandbox.log`

### Incident Response

If security breach detected:
1. Immediately: `ssh sp-1 "pkill -9 -u kosta"`
2. Review logs: `ssh sp-1 "sudo cat /var/log/openclaw-sandbox.log"`
3. Report: Message in `#research-updates`
4. Recovery: Re-run `setup-sandbox-on-remote.sh`

---

**Version:** 1.0.0
**Last Updated:** 2026-02-24
**Status:** Ready for Use

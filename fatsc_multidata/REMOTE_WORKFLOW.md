# Remote GPU Workflow (sp-1)

This project trains on the GPU server and syncs results back locally.

## One-time setup (remote)
1) SSH:
   ```bash
   ssh kosta@sp-1
   ```
2) Clone repo:
   ```bash
   mkdir -p ~/projects
   cd ~/projects
   git clone git@github.com:kostagjorgjievski/FATSC.git
   cd FATSC
   ```
3) (Optional) Create venv / install deps per your standard.

## Routine training flow
### A) Start locally
- Commit and push local changes:
  ```bash
  git status -sb
  git add -A
  git commit -m "..."
  git push
  ```

### B) Train remotely
- SSH and pull:
  ```bash
  ssh kosta@sp-1
  cd ~/projects/FATSC
  git pull
  ```
- Run training (example):
  ```bash
  cd ~/projects/FATSC/fatsc_multidata
  # activate venv if used
  # run your script
  python scripts/02_train_oracles.py --dataset ETTh1 --horizon 96
  ```
- Ensure each run writes to `runs/<run_id>/` and ends with DONE/FAILED.

### C) Sync results back locally
From local machine:
```bash
rsync -av --progress kosta@sp-1:~/projects/FATSC/fatsc_multidata/runs/ ./fatsc_multidata/runs/
```

## Data handling
- Raw datasets should be staged on the remote server as well.
- Keep raw data out of git; sync via rsync or re-download with the HF script.

## Suggested rsync filters (optional)
To avoid pulling huge checkpoints unless needed:
```bash
rsync -av --progress \
  --exclude 'artifacts/*.pth' \
  kosta@sp-1:~/projects/FATSC/fatsc_multidata/runs/ \
  ./fatsc_multidata/runs/
```

## Troubleshooting
- If results look stale, confirm the remote `git log -1` matches local.
- If a run failed, keep the folder and mark FAILED.txt for auditability.

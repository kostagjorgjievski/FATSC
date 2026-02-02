# RUNBOOK

This runbook defines the exact commands and expected outputs. Keep it updated as scripts land.

## 0) Environment check
- Python version, CUDA, dependencies
- Expected output: imports succeed

## 0.1) Fetch datasets (Hugging Face)
- Command: `python scripts/00_fetch_datasets.py`
- Output: `data/raw/<dataset_name>/*.csv`
- Note: sources listed in `DATASETS.md`

## 1) Data preparation
- Command: `python scripts/01_prepare_data.py --dataset <name>`
- Output: `data/processed/<dataset_name>/` populated
- Log: run ID in `WORKLOG.md`

## 2) Train oracles (H96)
- Command: `python scripts/02_train_oracles.py --dataset <name> --horizon 96`
- Output: checkpoints in `runs/<run_id>/artifacts/`

## 3) Select teacher
- Command: `python scripts/03_select_teacher.py --dataset <name> --horizon 96`
- Output: `runs/results/teacher_leaderboard.csv` (append)

## 4) Train codec (H96)
- Command: `python scripts/04_train_codec.py --dataset <name> --horizon 96 --cz <Cz> --lambda <val>`
- Output: codec checkpoints in run folder

## 5) Cross-oracle + cross-horizon eval
- Command: `python scripts/05_eval_cross_oracle.py --dataset <name> --horizons 96 192 336 720`
- Output: `runs/results/master_results.csv` (append)

## 6) Feature loss analysis
- Command: `python scripts/06_feature_loss.py --dataset <name>`
- Output: feature deltas appended to `master_results.csv`

## 7) Aggregate and figures
- Command: `python scripts/07_aggregate_results.py`
- Output: summary CSVs in `runs/results/` + figs in `runs/figs/`

## 8) Paper artifacts
- Command: `python scripts/08_make_figures.py && python scripts/09_make_tables.py`
- Output: `paper/figs/` and `paper/tables/`

## Notes
- All scripts must be idempotent and use `runs/<run_id>/`.
- If a step already has DONE, do not re-run unless explicitly requested.

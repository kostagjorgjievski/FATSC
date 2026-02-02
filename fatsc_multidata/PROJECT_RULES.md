# Project Rules (Storage, Planning, Work Logging, Crash Recovery)

## 1) Storage locations (authoritative)
- Raw datasets live in `data/raw/<dataset_name>/`
- Processed datasets live in `data/processed/<dataset_name>/`
- Experiment configs live in `configs/`
- Code lives in `src/` (library code) and `scripts/` (entry points)
- Run outputs live in `runs/<run_id>/`
- Aggregated results live in `runs/results/` and are append-only CSVs
- Figures live in `runs/figs/`
- Paper artifacts live in `paper/` (LaTeX + copied or symlinked figs)

## 2) Run ID convention (required)
Use a stable, greppable run folder name:

`runs/YYYY-MM-DD_HHMMSS_<dataset>_<horizon>_<oracle>_cz<Cz>_lam<lambda>_seed<seed>/`

Each run folder must contain:
- `config.yaml` (full config snapshot)
- `stdout.log` (full console log)
- `metrics.json` (scalar metrics)
- `artifacts/` (checkpoints, plots)
- `DONE.txt` or `FAILED.txt`

## 3) Idempotent scripts (must)
Every script must:
- Check if output already exists for a run ID
- Skip if DONE exists
- Never delete or overwrite previous runs

## 4) Results schema (append-only)
All metrics roll up into a single CSV file (append-only). Minimum columns:
- Identifiers: dataset, split, horizon, lookback_len, freq, D
- Oracle: oracle_name, oracle_seed, oracle_ckpt_path
- Teacher: teacher_name, teacher_val_mse
- Codec: codec_name, codec_seed, codec_ckpt_path
- Rate: Cz, ds, quant, lambda, rate_bits, bytes_payload, bytes_header, bytes_total
- Metrics: mse_raw, mse_codec, degradation_pct, recon_mse, (optional mae_raw, mae_codec)
- Feature loss: acf_l2, pacf_l2, psd_l2, xcorr_l2, diff_dist_kl, ...

## 5) Planning + work logging
- `RUNBOOK.md` contains the exact commands to reproduce every pipeline step.
- `WORKLOG.md` is a daily log with checkboxes and run IDs.
- If a run fails, record the run ID and summary in WORKLOG and keep the folder.

## 6) Crash recovery protocol (agent-safe)
When resuming after a crash or a new session:
1) Read `WORKLOG.md` (latest entry)
2) Check latest run folder(s) for DONE/FAILED
3) Resume from the next pending step in RUNBOOK
4) Never re-run completed run IDs unless explicitly requested

## 7) Legacy folders
- `paper_bundle/` and `tpc_workshop/` are legacy artifacts. Do not delete.
- If you copy artifacts into this workspace, record the source path in RUNBOOK.

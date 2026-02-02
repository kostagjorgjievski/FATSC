# Dataset Gathering Checklist

This file tracks dataset acquisition and storage. Place datasets under:
- `data/raw/<dataset_name>/`
- `data/processed/<dataset_name>/`

## Official sources (Time-Series-Library)
- Hugging Face: https://huggingface.co/datasets/thuml/Time-Series-Library
- Google Drive (preprocessed bundle): https://drive.google.com/drive/folders/13Cg1KYOlzM5C7K8gK8NfC-F3EYxkM3D2?usp=sharing
- Baidu Drive (preprocessed bundle): https://pan.baidu.com/s/1r3KhGd0Q9PJIUZdfEYoymg?pwd=i9iy

## Recommended path (automated)
Use `scripts/00_fetch_datasets.py` to pull datasets from Hugging Face into `data/raw/`:

```bash
python scripts/00_fetch_datasets.py
```

To fetch a subset:

```bash
python scripts/00_fetch_datasets.py --datasets ETTh1 ETTh2 ETTm1 ETTm2
```

## Target datasets (current focus)
- ETT: ETTh1, ETTh2, ETTm1, ETTm2
- Electricity
- Traffic
- Weather
- Exchange (config name: `exchange_rate`)
- ILI (config name: `national_illness`)
## Later (not pulled yet)
- Solar
- PEMS04 or PEMS08
- Optional: Taxi, Bitcoin/SP500 (only if pipelines are stable)

## Notes on Hugging Face configs
- Exchange is named `exchange_rate` in the HF dataset config.
- ILI is named `national_illness` in the HF dataset config.
- `solar` is not listed in the HF configs; may require Google Drive bundle.
- `PEMS04/PEMS08` are not listed in the HF configs; consider other sources or the Drive bundle.

## Checklist (fill as you acquire)
- [x] ETTh1
- [x] ETTh2
- [x] ETTm1
- [x] ETTm2
- [x] Electricity
- [x] Exchange
- [x] Traffic
- [x] Weather
- [x] ILI (national_illness)
- [ ] Solar
- [ ] PEMS04
- [ ] PEMS08
- [ ] Taxi (optional)
- [ ] Bitcoin/SP500 (optional)

## Storage notes
- Keep original archives in `data/raw/<dataset_name>/archive/`
- Keep checksum or source URL in `data/raw/<dataset_name>/SOURCE.txt`
- Record preprocessing steps in `data/processed/<dataset_name>/PROCESSING.md`

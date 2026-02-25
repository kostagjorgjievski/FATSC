# Reproducibility Stamp

**Generated**: 2026-02-24 11:32:23 UTC
**Git Commit**: `db7d974d0d88c74526e636a877bfa7df9ca2e84b`
**Git Status**: 13 uncommitted change(s)
**Command**: `./scripts/10_build_paper_bundle.sh `

## Bundle Contents

- **Figures**: 1 file(s)
- **Tables**: 1 file(s)
- **Results CSV**: 512

## Directory Structure

```
/home/kosta/projects/FATSC/fatsc_multidata/paper/
├── figs/           # Figure files
├── tables/         # Table files
├── data/           # Data files
│   └── aggregated_results.csv
├── bundle_manifest.txt
└── REPRO_STAMP.md
```

## Verification

To verify the bundle contents:
```bash
# Check figures
ls -la /home/kosta/projects/FATSC/fatsc_multidata/paper/figs/

# Check tables
ls -la /home/kosta/projects/FATSC/fatsc_multidata/paper/tables/

# Check results CSV
wc -l /home/kosta/projects/FATSC/fatsc_multidata/paper/data/aggregated_results.csv

# View manifest
cat /home/kosta/projects/FATSC/fatsc_multidata/paper/bundle_manifest.txt
```

---

**Stamp Generated**: 2026-02-24 11:32:23 UTC

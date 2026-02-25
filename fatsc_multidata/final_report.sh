#!/bin/bash
cd /home/kosta/projects/FATSC/fatsc_multidata

echo "=== Oracle Training Final Report ==="
echo "Generated at: $(date)"
echo

echo "Total runs in leaderboard:"
wc -l runs/results/oracle_leaderboard.csv

echo
echo "Successful runs:"
grep ',done$' runs/results/oracle_leaderboard.csv | wc -l

echo
echo "Failed runs:"
grep ',failed$' runs/results/oracle_leaderboard.csv | wc -l

echo
echo "Models by dataset (successful):"
python3 << 'PYEOF'
import pandas as pd

df = pd.read_csv('runs/results/oracle_leaderboard.csv')
successful = df[df['status'] == 'done']

for dataset in sorted(successful['dataset'].unique()):
    models = successful[successful['dataset'] == dataset]['model'].tolist()
    print(f'  {dataset}: {, .join(sorted(models))}')

print(f'\nTotal successful models: {len(successful)}')

# Check missing
all_datasets = ['ETTh1', 'ETTh2', 'ETTm1', 'ETTm2', 'electricity', 'traffic', 'weather', 'exchange', 'ILI']
all_models = ['DLinear', 'PatchTST', 'TimesNet', 'iTransformer']

successful_pairs = set((d, m) for d, m in zip(successful['dataset'], successful['model']))
all_pairs = set((d, m) for d in all_datasets for m in all_models)
missing = all_pairs - successful_pairs

if missing:
    print(f'\nMissing models ({len(missing)}):')
    for d, m in sorted(missing):
        print(f'  {d}: {m}')
else:
    print('\nAll models trained successfully!')
PYEOF

echo
echo "Latest 10 runs:"
ls -lt runs/ | grep '_seed42' | head -10 | awk '{print "  " $NF " (" $6 " " $7 " " $8 ")"}'

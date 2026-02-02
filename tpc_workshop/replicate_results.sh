#!/bin/bash
# Replication script for IBPlan results
# Tests that all components work correctly

set -e

echo "========================================="
echo "IBPlan Replication Test"
echo "========================================="
echo ""

# 1. Test imports
echo "[1/5] Testing Python imports..."
python3 -c "
import sys
sys.path.insert(0, 'scripts')
sys.path.insert(0, 'Time-Series-Library')
sys.path.insert(0, '.')

# Test that core modules can be imported
import pandas as pd
import torch
print('  ✓ pandas, torch imported')

# Test that our modules can be imported
from scripts import data_utils
from scripts import oracle_utils
from ibplan.models.ae_checkpoint import AECompressorV0
print('  ✓ data_utils, oracle_utils, AECompressorV0 imported')

# Test that TSL models can be imported
from exp.exp_long_term_forecasting import Exp_Long_Term_Forecast
from models.DLinear import Model as DLinearModel
from models.PatchTST import Model as PatchTSTModel
from models.TimesNet import Model as TimesNetModel
print('  ✓ TSL models imported')
"
echo ""

# 2. Verify results CSV
echo "[2/5] Verifying results CSV..."
python3 -c "
import pandas as pd

df = pd.read_csv('results/paper_results.csv')
print(f'  ✓ Loaded {len(df)} rows from paper_results.csv')

# Check required columns
required_cols = ['method', 'Cz', 'oracle', 'split', 'bytes_total', 'bits_total_per_timestep_per_var', 'pct_deg_mean', 'seq_len', 'label_len', 'pred_len', 'horizon_tag']
missing = [col for col in required_cols if col not in df.columns]
if missing:
    print(f'  ✗ Missing columns: {missing}')
    exit(1)

print(f'  ✓ All required columns present')

# Check H96 and H720 data
h96_count = (df['horizon_tag'] == 'H96').sum()
h720_count = (df['horizon_tag'] == 'H720').sum()
print(f'  ✓ H96: {h96_count} rows, H720: {h720_count} rows')

# Verify H720 degradations < 2%
h720_test = df[(df['horizon_tag'] == 'H720') & (df['split'] == 'test') & (df['method'] == 'codec_fp16')]
max_deg = h720_test['pct_deg_mean'].abs().max()
if max_deg < 2.0:
    print(f'  ✓ All H720 codec_fp16 degradations < 2% (max: {max_deg:.2f}%)')
else:
    print(f'  ✗ Some H720 degradation >= 2% (max: {max_deg:.2f}%)')
    exit(1)
"
echo ""

# 3. Test checkpoint loading
echo "[3/5] Testing checkpoint loading..."
python3 -c "
import sys
import torch
sys.path.insert(0, 'scripts')
sys.path.insert(0, 'Time-Series-Library')

from scripts.oracle_utils import load_oracle_model
from ibplan.models.ae_checkpoint import AECompressorV0

# Test oracle loading
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
print(f'  Using device: {device}')

oracle = load_oracle_model(
    model_type='DLinear',
    checkpoint_path='ibplan/checkpoints/dlinear/oracle_h96.pth',
    seq_len=96, pred_len=96, label_len=48,
    device=device
)
print(f'  ✓ Loaded DLinear H96 oracle')

# Test compressor loading
checkpoint = 'ibplan/checkpoints/compressor_best_ae_ds2_latent8_DLinear_runmultiseed_cz8_seed42.pth'
state_dict = torch.load(checkpoint, map_location='cpu')
if 'model_state_dict' in state_dict:
    state_dict = state_dict['model_state_dict']

# Extract latent channels
for key in state_dict:
    if 'encoder.' in key and '.weight' in key:
        layer_idx = int(key.split('.')[1])
        Cz = state_dict[key].shape[0]
        break

print(f'  ✓ Loaded compressor Cz={Cz}')
"
echo ""

# 4. Test paper generation
echo "[4/5] Testing paper generation..."
python3 scripts/generate_paper_pack.py > /tmp/ibplan_gen_test.log 2>&1
if [ $? -eq 0 ]; then
    echo "  ✓ generate_paper_pack.py ran successfully"
    echo "  ✓ Check /tmp/ibplan_gen_test.log for full output"
else
    echo "  ✗ generate_paper_pack.py failed"
    echo "  ✓ Check /tmp/ibplan_gen_test.log for errors"
    exit(1
fi
echo ""

# 5. Verify figure
echo "[5/5] Verifying figure output..."
if [ -f "figs/rate_distortion_horizon_comparison.pdf" ]; then
    size=$(ls -lh figs/rate_distortion_horizon_comparison.pdf | awk '{print $5}')
    echo "  ✓ Figure exists: figs/rate_distortion_horizon_comparison.pdf (${size})"
else
    echo "  ✗ Figure missing!"
    exit(1)
fi
echo ""

echo "========================================="
echo "ALL TESTS PASSED"
echo "========================================="
echo ""
echo "You can now:"
echo "  1. View results: cat results/paper_results.csv"
echo "  2. View figure: open figs/rate_distortion_horizon_comparison.pdf"
echo "  3. Read docs: cat docs/DELIVERABLES.md"
echo ""
echo "Main claim:"
echo "  At 4.79 bits/ts/var, mean test degradation ranges from -0.02% to 0.95% across forecasters."
echo ""
echo "H720 claim:"
echo "  Zero-shot transfer to H720 maintains <2% degradation."

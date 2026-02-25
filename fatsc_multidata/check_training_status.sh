#!/bin/bash
cd /home/kosta/projects/FATSC/fatsc_multidata

echo "=== Training Progress ==="
echo
echo "Running Python processes:"
ps aux | grep 'python.*03_train_oracles_h96_all_with_itr' | grep -v grep | while read line; do
    echo "  $line"
done
echo
echo "GPU Usage:"
nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader 2>/dev/null || echo "  No GPU processes"
echo
echo "Latest completed runs:"
ls -lt runs/*_seed42/ 2>/dev/null | grep -E '(DONE|FAILED)' | head -10 | awk '{print "  " $NF " (" $6 " " $7 " " $8 ")"}' || echo "  No completed runs yet"
echo
echo "Training log (last 10 lines):"
tail -10 logs/training_all.log 2>/dev/null || echo "  Log file not found"

#!/bin/bash
set -e

cd /home/kosta/projects/FATSC/fatsc_multidata
source /home/kosta/projects/FATSC/.venv/bin/activate

mkdir -p logs

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
LOGFILE="logs/h720_training_${TIMESTAMP}.log"

echo "Starting H720 oracle training at $(date)" | tee "$LOGFILE"

run_model() {
    local dataset=$1
    local model=$2
    local gpu=$3
    local batch_size=$4
    
    echo "Starting: $dataset $model H720 on GPU $gpu (bs=$batch_size)" | tee -a "$LOGFILE"
    
    timeout 3600 python scripts/04_train_oracles_h720.py \
        --datasets $dataset \
        --models $model \
        --gpu-start $gpu \
        --batch-size $batch_size \
        --pred-len 720 \
        >> "$LOGFILE" 2>&1
    
    local exit_code=$?
    if [ $exit_code -eq 0 ]; then
        echo "  DONE: $dataset $model H720" | tee -a "$LOGFILE"
    else
        echo "  FAILED: $dataset $model H720 (code $exit_code)" | tee -a "$LOGFILE"
    fi
}

# 3 models x 8 datasets = 24 runs
# Run in parallel batches

echo "=== Phase 1: DLinear (all 8 datasets) ===" | tee -a "$LOGFILE"
run_model ETTh1 DLinear 0 16 &
run_model ETTh2 DLinear 1 16 &
run_model ETTm1 DLinear 2 16 &
run_model ETTm2 DLinear 3 16 &
run_model electricity DLinear 4 8 &
run_model traffic DLinear 5 4 &
run_model weather DLinear 6 16 &
run_model exchange DLinear 7 16 &
wait

echo "=== Phase 2: PatchTST (all 8 datasets) ===" | tee -a "$LOGFILE"
run_model ETTh1 PatchTST 0 16 &
run_model ETTh2 PatchTST 1 16 &
run_model ETTm1 PatchTST 2 16 &
run_model ETTm2 PatchTST 3 16 &
run_model electricity PatchTST 4 8 &
run_model traffic PatchTST 5 4 &
run_model weather PatchTST 6 16 &
run_model exchange PatchTST 7 16 &
wait

echo "=== Phase 3: iTransformer (all 8 datasets) ===" | tee -a "$LOGFILE"
run_model ETTh1 iTransformer 0 16 &
run_model ETTh2 iTransformer 1 16 &
run_model ETTm1 iTransformer 2 16 &
run_model ETTm2 iTransformer 3 16 &
run_model electricity iTransformer 4 8 &
run_model traffic iTransformer 5 4 &
run_model weather iTransformer 6 16 &
run_model exchange iTransformer 7 16 &
wait

echo "All H720 training jobs completed at $(date)" | tee -a "$LOGFILE"

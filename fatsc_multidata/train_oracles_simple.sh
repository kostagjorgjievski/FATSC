#!/bin/bash
set -e

cd /home/kosta/projects/FATSC/fatsc_multidata
source /home/kosta/projects/FATSC/.venv/bin/activate

mkdir -p logs

echo "Starting training at $(date)" | tee -a logs/training_simple.log

run_model() {
    local dataset=$1
    local model=$2
    local gpu=$3
    local batch_size=$4
    
    echo "Starting: $dataset $model on GPU $gpu (bs=$batch_size)" | tee -a logs/training_simple.log
    
    timeout 1800 python scripts/03_train_oracles_h96_all_with_itr.py \
        --datasets $dataset \
        --models $model \
        --gpu-start $gpu \
        --batch-size $batch_size \
        > logs/${dataset}_${model}.log 2>&1
    
    local exit_code=$?
    if [ $exit_code -eq 0 ]; then
        echo "  DONE: $dataset $model" | tee -a logs/training_simple.log
    else
        echo "  FAILED: $dataset $model (code $exit_code)" | tee -a logs/training_simple.log
    fi
}

# Skip ILI due to data loading issues
# Train ETT datasets (TimesNet, iTransformer)
echo "=== Priority: ETT TimesNet (batch_size=16) ===" | tee -a logs/training_simple.log
run_model ETTh1 TimesNet 5 16 &
run_model ETTh2 TimesNet 6 16 &
run_model ETTm1 TimesNet 7 16 &
run_model ETTm2 TimesNet 8 16 &
wait

echo "=== Priority: ETT iTransformer (batch_size=16) ===" | tee -a logs/training_simple.log
run_model ETTh1 iTransformer 5 16 &
run_model ETTh2 iTransformer 6 16 &
run_model ETTm1 iTransformer 7 16 &
run_model ETTm2 iTransformer 8 16 &
wait

echo "=== Priority: Non-ETT PatchTST (batch_size=16) ===" | tee -a logs/training_simple.log
run_model electricity PatchTST 1 16 &
run_model traffic PatchTST 2 8 &
run_model weather PatchTST 3 16 &
run_model exchange PatchTST 4 16 &
wait

echo "=== Priority: Non-ETT TimesNet (batch_size=8) ===" | tee -a logs/training_simple.log
run_model electricity TimesNet 1 8 &
run_model traffic TimesNet 2 8 &
run_model weather TimesNet 3 8 &
run_model exchange TimesNet 4 8 &
wait

echo "=== Priority: Non-ETT iTransformer (batch_size=8) ===" | tee -a logs/training_simple.log
run_model electricity iTransformer 1 8 &
run_model traffic iTransformer 2 8 &
run_model weather iTransformer 3 8 &
run_model exchange iTransformer 4 8 &
wait

echo "All training jobs completed at $(date)" | tee -a logs/training_simple.log

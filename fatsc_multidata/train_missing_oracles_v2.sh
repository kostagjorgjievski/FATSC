#!/bin/bash
set -e

cd /home/kosta/projects/FATSC/fatsc_multidata
source /home/kosta/projects/FATSC/.venv/bin/activate

mkdir -p logs

echo "Starting training at $(date)"

# Priority 1: ILI (all 4 oracles) - using small batch sizes
echo "Priority 1: ILI models on GPU 0"
run_training() {
    local dataset=$1
    local model=$2
    local gpu=$3
    local batch_size=$4
    
    echo "Starting: $dataset $model on GPU $gpu (batch_size=$batch_size)"
    
    python scripts/03_train_oracles_h96_all_with_itr.py \
        --datasets $dataset \
        --models $model \
        --gpu-start $gpu \
        --batch-size $batch_size \
        > logs/${dataset}_${model}.log 2>&1
    
    local exit_code=$?
    if [ $exit_code -eq 0 ]; then
        echo "Completed: $dataset $model on GPU $gpu"
    else
        echo "FAILED: $dataset $model on GPU $gpu (exit code $exit_code)"
    fi
    return $exit_code
}

# ILI: DLinear (32), PatchTST (16), TimesNet (8), iTransformer (8)
run_training ILI DLinear 0 32
run_training ILI PatchTST 0 16
run_training ILI TimesNet 0 8
run_training ILI iTransformer 0 8

echo "Priority 2: Non-ETT PatchTST on GPUs 1-4"
# electricity: PatchTST (8) - high dimensionality (321)
# traffic: PatchTST (4) - very high dimensionality (862)
# weather: PatchTST (16) - medium dimensionality (21)
# exchange: PatchTST (16) - low dimensionality (8)

run_training traffic PatchTST 2 4 &
run_training electricity PatchTST 1 8 &
run_training weather PatchTST 3 16 &
run_training exchange PatchTST 4 16 &

wait

echo "Priority 3: Non-ETT TimesNet on GPUs 1-4"
run_training traffic TimesNet 2 4 &
run_training electricity TimesNet 1 8 &
run_training weather TimesNet 3 16 &
run_training exchange TimesNet 4 16 &

wait

echo "Priority 4: Non-ETT iTransformer on GPUs 1-4"
run_training traffic iTransformer 2 4 &
run_training electricity iTransformer 1 8 &
run_training weather iTransformer 3 16 &
run_training exchange iTransformer 4 16 &

wait

echo "Priority 5: ETT TimesNet on GPUs 5-9"
run_training ETTh1 TimesNet 5 16 &
run_training ETTh2 TimesNet 6 16 &
run_training ETTm1 TimesNet 7 16 &
run_training ETTm2 TimesNet 8 16 &

wait

echo "Priority 6: ETT iTransformer on GPUs 5-9"
run_training ETTh1 iTransformer 5 16 &
run_training ETTh2 iTransformer 6 16 &
run_training ETTm1 iTransformer 7 16 &
run_training ETTm2 iTransformer 8 16 &

wait

echo "All training jobs completed at $(date)!"

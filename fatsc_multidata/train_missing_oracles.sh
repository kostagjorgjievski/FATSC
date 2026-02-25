#!/bin/bash
set -e

cd /home/kosta/projects/FATSC/fatsc_multidata
source /home/kosta/projects/FATSC/.venv/bin/activate

# Function to run training
run_training() {
    local dataset=$1
    local model=$2
    local gpu=$3
    local batch_size=$4
    
    echo "Starting: $dataset $model on GPU $gpu"
    
    python scripts/03_train_oracles_h96_all_with_itr.py         --datasets $dataset         --models $model         --gpu-start $gpu         --batch-size $batch_size         > logs/${dataset}_${model}.log 2>&1
    
    echo "Completed: $dataset $model on GPU $gpu"
}

mkdir -p logs

# Priority 1: ILI (all 4 oracles) on GPU 0
# Note: These will run sequentially since they share GPU 0
run_training ILI DLinear 0 32
run_training ILI PatchTST 0 32
run_training ILI TimesNet 0 16
run_training ILI iTransformer 0 32

# Priority 2: Non-ETT PatchTST on GPUs 1-4 (parallel)
run_training electricity PatchTST 1 32 &
run_training traffic PatchTST 2 32 &
run_training weather PatchTST 3 32 &
run_training exchange PatchTST 4 32 &

wait

# Priority 3: Non-ETT TimesNet/iTransformer on GPUs 1-4 (parallel)
run_training electricity TimesNet 1 16 &
run_training traffic TimesNet 2 16 &
run_training weather TimesNet 3 16 &
run_training exchange TimesNet 4 16 &

wait

run_training electricity iTransformer 1 32 &
run_training traffic iTransformer 2 32 &
run_training weather iTransformer 3 32 &
run_training exchange iTransformer 4 32 &

wait

# Priority 4: ETT family TimesNet/iTransformer on GPUs 5-9
run_training ETTh1 TimesNet 5 16 &
run_training ETTh2 TimesNet 6 16 &
run_training ETTm1 TimesNet 7 16 &
run_training ETTm2 TimesNet 8 16 &

wait

run_training ETTh1 iTransformer 5 32 &
run_training ETTh2 iTransformer 6 32 &
run_training ETTm1 iTransformer 7 32 &
run_training ETTm2 iTransformer 8 32 &

wait

echo "All training jobs completed!"

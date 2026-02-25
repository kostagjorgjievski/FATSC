#!/bin/bash
# H720 Oracle Training - job-005-h720-oracles (corrected)

cd /home/kosta/projects/FATSC/fatsc_multidata
source /home/kosta/projects/FATSC/.venv/bin/activate

HORIZON=720
SEQ_LEN=720
LABEL_LEN=360

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1"; }

run_model() {
  local model=$1
  local ds=$2
  local root=$3
  local datafile=$4
  local bs=$5
  local gpu=$6
  
  CUDA_VISIBLE_DEVICES=$gpu python third_party/Time-Series-Library/run.py \
    --task_name long_term_forecast \
    --is_training 1 \
    --model_id ${ds}_h720_${model} \
    --model $model \
    --data custom \
    --root_path $root \
    --data_path $datafile \
    --features M \
    --seq_len $SEQ_LEN \
    --label_len $LABEL_LEN \
    --pred_len $HORIZON \
    --train_epochs 10 \
    --patience 3 \
    --batch_size $bs \
    --learning_rate 0.0001 \
    --use_gpu 1 \
    --gpu 0 \
    --seed 42 &
}

log "=== Starting H720 Oracle Training ==="

# Phase 1: DLinear
log "=== Phase 1: DLinear ==="
run_model DLinear ETTh1 data/tsl/ETT-small ETTh1.csv 16 0
run_model DLinear ETTh2 data/tsl/ETT-small ETTh2.csv 16 1
run_model DLinear ETTm1 data/tsl/ETT-small ETTm1.csv 16 2
run_model DLinear ETTm2 data/tsl/ETT-small ETTm2.csv 16 3
run_model DLinear electricity data/tsl/ECL ECL.csv 8 4
run_model DLinear traffic data/tsl/Traffic Traffic.csv 4 5
run_model DLinear weather data/tsl/weather weather.csv 16 6
run_model DLinear exchange data/tsl/Exchange Exchange.csv 16 7
wait
log "Phase 1 complete"

# Phase 2: PatchTST
log "=== Phase 2: PatchTST ==="
run_model PatchTST ETTh1 data/tsl/ETT-small ETTh1.csv 16 0
run_model PatchTST ETTh2 data/tsl/ETT-small ETTh2.csv 16 1
run_model PatchTST ETTm1 data/tsl/ETT-small ETTm1.csv 16 2
run_model PatchTST ETTm2 data/tsl/ETT-small ETTm2.csv 16 3
run_model PatchTST electricity data/tsl/ECL ECL.csv 8 4
run_model PatchTST traffic data/tsl/Traffic Traffic.csv 4 5
run_model PatchTST weather data/tsl/weather weather.csv 16 6
run_model PatchTST exchange data/tsl/Exchange Exchange.csv 16 7
wait
log "Phase 2 complete"

# Phase 3: iTransformer
log "=== Phase 3: iTransformer ==="
run_model iTransformer ETTh1 data/tsl/ETT-small ETTh1.csv 16 0
run_model iTransformer ETTh2 data/tsl/ETT-small ETTh2.csv 16 1
run_model iTransformer ETTm1 data/tsl/ETT-small ETTm1.csv 16 2
run_model iTransformer ETTm2 data/tsl/ETT-small ETTm2.csv 16 3
run_model iTransformer electricity data/tsl/ECL ECL.csv 8 4
run_model iTransformer traffic data/tsl/Traffic Traffic.csv 4 5
run_model iTransformer weather data/tsl/weather weather.csv 16 6
run_model iTransformer exchange data/tsl/Exchange Exchange.csv 16 7
wait
log "Phase 3 complete"

log "=== All H720 training complete ==="

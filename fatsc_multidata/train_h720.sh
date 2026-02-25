#!/bin/bash
# H720 Oracle Training - job-005-h720-oracles

cd /home/kosta/projects/FATSC/fatsc_multidata
source /home/kosta/projects/FATSC/.venv/bin/activate

DATASETS_ETT="ETTh1 ETTh2 ETTm1 ETTm2"
DATASETS_OTHER="electricity traffic weather exchange"
MODELS="DLinear PatchTST iTransformer"
HORIZON=720
SEQ_LEN=720
LABEL_LEN=360
BATCH_SIZE_ETT=16
BATCH_SIZE_OTHER=8

log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1"; }

log "=== Starting H720 Oracle Training ==="

# Phase 1: DLinear (all datasets)
log "=== Phase 1: DLinear ==="
gpu=0
for ds in ETTh1 ETTh2 ETTm1 ETTm2; do
  log "Starting: $ds DLinear on GPU $gpu"
  CUDA_VISIBLE_DEVICES=$gpu python third_party/Time-Series-Library/run.py \
    --model DLinear --data custom \
    --root_path data/tsl/ETT-small --data_path ${ds}.csv \
    --features M --seq_len $SEQ_LEN --label_len $LABEL_LEN --pred_len $HORIZON \
    --train_epochs 10 --patience 3 --batch_size $BATCH_SIZE_ETT \
    --learning_rate 0.0001 --use_gpu 1 --gpu 0 --seed 42 \
    --run_name ${ds}_h720_DLinear_seed42 &
  gpu=$(( (gpu + 1) % 10 ))
done

for ds in electricity traffic weather exchange; do
  log "Starting: $ds DLinear on GPU $gpu"
  CUDA_VISIBLE_DEVICES=$gpu python third_party/Time-Series-Library/run.py \
    --model DLinear --data custom \
    --root_path data/tsl/$(echo $ds | sed 's/electricity/ECL/;s/traffic/Traffic/;s/weather/weather/;s/exchange/Exchange/') \
    --data_path $(echo $ds | sed 's/electricity/ECL/;s/traffic/Traffic/;s/weather/weather/;s/exchange/Exchange/').csv \
    --features M --seq_len $SEQ_LEN --label_len $LABEL_LEN --pred_len $HORIZON \
    --train_epochs 10 --patience 3 --batch_size $BATCH_SIZE_OTHER \
    --learning_rate 0.0001 --use_gpu 1 --gpu 0 --seed 42 \
    --run_name ${ds}_h720_DLinear_seed42 &
  gpu=$(( (gpu + 1) % 10 ))
done
wait
log "Phase 1 complete"

# Phase 2: PatchTST
log "=== Phase 2: PatchTST ==="
gpu=0
for ds in ETTh1 ETTh2 ETTm1 ETTm2; do
  log "Starting: $ds PatchTST on GPU $gpu"
  CUDA_VISIBLE_DEVICES=$gpu python third_party/Time-Series-Library/run.py \
    --model PatchTST --data custom \
    --root_path data/tsl/ETT-small --data_path ${ds}.csv \
    --features M --seq_len $SEQ_LEN --label_len $LABEL_LEN --pred_len $HORIZON \
    --train_epochs 10 --patience 3 --batch_size $BATCH_SIZE_ETT \
    --learning_rate 0.0001 --use_gpu 1 --gpu 0 --seed 42 \
    --run_name ${ds}_h720_PatchTST_seed42 &
  gpu=$(( (gpu + 1) % 10 ))
done

for ds in electricity traffic weather exchange; do
  log "Starting: $ds PatchTST on GPU $gpu"
  CUDA_VISIBLE_DEVICES=$gpu python third_party/Time-Series-Library/run.py \
    --model PatchTST --data custom \
    --root_path data/tsl/$(echo $ds | sed 's/electricity/ECL/;s/traffic/Traffic/;s/weather/weather/;s/exchange/Exchange/') \
    --data_path $(echo $ds | sed 's/electricity/ECL/;s/traffic/Traffic/;s/weather/weather/;s/exchange/Exchange/').csv \
    --features M --seq_len $SEQ_LEN --label_len $LABEL_LEN --pred_len $HORIZON \
    --train_epochs 10 --patience 3 --batch_size $BATCH_SIZE_OTHER \
    --learning_rate 0.0001 --use_gpu 1 --gpu 0 --seed 42 \
    --run_name ${ds}_h720_PatchTST_seed42 &
  gpu=$(( (gpu + 1) % 10 ))
done
wait
log "Phase 2 complete"

# Phase 3: iTransformer
log "=== Phase 3: iTransformer ==="
gpu=0
for ds in ETTh1 ETTh2 ETTm1 ETTm2; do
  log "Starting: $ds iTransformer on GPU $gpu"
  CUDA_VISIBLE_DEVICES=$gpu python third_party/Time-Series-Library/run.py \
    --model iTransformer --data custom \
    --root_path data/tsl/ETT-small --data_path ${ds}.csv \
    --features M --seq_len $SEQ_LEN --label_len $LABEL_LEN --pred_len $HORIZON \
    --train_epochs 10 --patience 3 --batch_size $BATCH_SIZE_ETT \
    --learning_rate 0.0001 --use_gpu 1 --gpu 0 --seed 42 \
    --run_name ${ds}_h720_iTransformer_seed42 &
  gpu=$(( (gpu + 1) % 10 ))
done

for ds in electricity traffic weather exchange; do
  log "Starting: $ds iTransformer on GPU $gpu"
  CUDA_VISIBLE_DEVICES=$gpu python third_party/Time-Series-Library/run.py \
    --model iTransformer --data custom \
    --root_path data/tsl/$(echo $ds | sed 's/electricity/ECL/;s/traffic/Traffic/;s/weather/weather/;s/exchange/Exchange/') \
    --data_path $(echo $ds | sed 's/electricity/ECL/;s/traffic/Traffic/;s/weather/weather/;s/exchange/Exchange/').csv \
    --features M --seq_len $SEQ_LEN --label_len $LABEL_LEN --pred_len $HORIZON \
    --train_epochs 10 --patience 3 --batch_size $BATCH_SIZE_OTHER \
    --learning_rate 0.0001 --use_gpu 1 --gpu 0 --seed 42 \
    --run_name ${ds}_h720_iTransformer_seed42 &
  gpu=$(( (gpu + 1) % 10 ))
done
wait
log "Phase 3 complete"

log "=== All H720 training complete ==="

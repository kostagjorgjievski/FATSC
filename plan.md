TSC Multi Dataset Cross Oracle Paper Plan
0) Paper goal, what we will prove, and what we will not claim
Core scientific claim (safe, strong)

A codec trained once on a single teacher at H96 preserves forecasting performance:

Cross oracle: evaluated on multiple forecasting models not used as teachers

Cross horizon: evaluated on longer horizons (192, 336, 720) without retraining the codec

Cross dataset: either within a family (ETT variants) or across domains when trained per dataset

Compression rate aware: show the rate distortion curves and the knee regime behavior

Mechanistic analysis: quantify what statistical structure is removed by compression and correlate with forecast degradation

Information bottleneck connection: the rate constraint induces an IB style tradeoff, and the knee corresponds to a capacity regime change where reconstruction dominates teacher supervision

What we should not say

Do not say “no forecasting information is lost” in an absolute sense.

Say “near zero degradation” or “no measurable degradation at X bits” with confidence intervals.

1) Locked experimental protocol

This is the protocol you should write in the paper and implement exactly.

1.1 Datasets

Target 10 to 15 datasets spanning multiple domains. Start with known long term forecasting benchmarks.

Suggested set, balanced but realistic:

ETT family: ETTh1, ETTh2, ETTm1, ETTm2

Electricity, Exchange, Traffic, Weather, Illness, Solar, PEMS04 or PEMS08

Optional if you have clean pipelines: Taxi, Bitcoin or SP500 minute returns (only if data handling is stable)

Rules:

Standard splits, no leakage

Always report input dimension D, frequency, normalization method

1.2 Horizons

Use the standard long term forecasting horizons:

H = 96, 192, 336, 720

Codec training is always at H96. Everything else is zero shot evaluation.

1.3 Oracles

Minimum oracle set:

DLinear

PatchTST

TimesNet

Add one more if compute allows:

iTransformer or Autoformer

Important: “Cross oracle” requires that non teacher oracles are trained normally and evaluated on decoded reconstructions.

1.4 Teacher selection per dataset at H96

For each dataset d:

Train all candidate oracles on H96.

Pick teacher T* = argmin validation MSE on H96.

Record:

teacher_name

teacher_val_mse

teacher_test_mse

This selection step is part of the paper story.

1.5 Codec training

For each dataset d:

Train FATSC codec using teacher T* at H96

Use your existing loss:

$$L = \lambda L_{task} + (1 - \lambda) L_{recon}$$

Use the same downsampling factor and quantization mechanism you already have, unless you explicitly decide to change them.

1.6 Rates

Use 3 rates so you can show the “three regimes”:

High quality: around 4.79 bits/ts/var (your Cz=8, ds=4 fp16 setting)

Knee: around 2.50 bits/ts/var (your Cz=4, ds=4 fp16 setting)

Optional higher rate: Cz=16 if it is cheap, or include Cz=2 as “hard” compression

Concrete set:

Cz in {2, 4, 8} as default

Cz in {1, 2, 4, 8, 16} if you want full curves

1.7 Evaluation metrics

Primary metric:

Forecast MSE on the standard evaluation protocol of the forecasting library you use

Degradation:

$$100 \times \frac{MSE_{codec} - MSE_{raw}}{MSE_{raw}}$$

Secondary:

MAE if your benchmark community expects it

Rate accounting in bits/ts/var including header

1.8 Cross oracle evaluation definition

For each dataset d, for each oracle o, for each horizon h:

Train oracle o on raw data for horizon h. (This is the baseline.)

Evaluate oracle o on raw inputs x: MSE_raw(o,h)

Evaluate oracle o on decoded inputs x_hat produced by the codec trained on H96: MSE_codec(o,h)

Compute degradation

This is the main table to sell the paper.

2) Baselines and controls that protect you from reviewer attacks

You already have uniform_ds. Keep it.

Add 2 critical controls:

2.1 Reconstruction only codec control

Train codec with lambda = 0.0 at each rate.
This lets you say:

At high rates, task aware training helps or matches

At the knee, reconstruction dominates, consistent with your existing finding

2.2 Teacher swap control (small but powerful)

On 2 or 3 representative datasets (ETTh1, Electricity, Weather):

Train codec with DLinear as teacher vs PatchTST as teacher (same rate)

Evaluate cross oracle and cross horizon

If both transfer similarly, you can argue the codec is not just encoding teacher quirks.

Optional:

Random teacher control is not necessary and can be confusing.

3) Feature loss analysis: what gets removed and what matters

This is the “essence of forecasting” part. Treat it as a quantitative correlation study.

3.1 What to compute on raw vs decoded series

For each dataset, window length, and rate:

Time domain:

Mean, variance per channel

Autocorrelation function distance: ACF up to lag L

Partial ACF distance: PACF up to lag L

Cross correlation matrix difference across variables

Trend and seasonal decomposition metrics (STL on each channel, store seasonal strength)

Frequency domain:

Power spectral density difference (Welch PSD)

Band energy ratios across frequency bands

Change and event structure:

Simple changepoint count or changepoint score difference (even a crude method is fine if consistent)

Distribution of first differences and volatility clustering metrics

Compression artifacts:

Reconstruction MSE per channel

Residual correlation structure

3.2 Link feature loss to forecast degradation

For each (dataset, oracle, horizon, rate):

You have degradation

You have feature deltas

Run a simple regression or correlation analysis:

Which feature deltas correlate most with degradation?

Does this vary by oracle family?

Your narrative:

“Forecasting performance is preserved as long as these structures are preserved”

“Compression that destroys ACF or PSD structure creates large degradation”

3.3 Output artifacts

A dataset level “feature retention radar” plot per rate

A global correlation plot: feature delta vs degradation

A table of top 5 predictive feature losses

This becomes a strong mechanistic section, not just benchmarking.

4) Information bottleneck framing that is consistent with your empirical results

You do not need heavy theory. Keep it aligned with what you already observe.

4.1 Connect rate to IB

Your codec rate is a hard constraint proxy on I(X;Z).

The teacher loss term is a proxy for preserving task relevant information.

You can say:

“Our objective is an IB inspired surrogate where the rate constraint limits representational capacity while the task term encourages predictive sufficiency.”

4.2 Explain the knee as a capacity regime change

Your observed phenomenon:

At low rate, lambda=0 works better than lambda=1

Interpretation:

When capacity is too limited, the teacher signal induces over specialized features that do not generalize.

Reconstruction forces retention of general temporal structure that multiple forecasters use.

You already have a perfect plot for this: results/weight_sweep_lambda_plot.png

Add one more piece:

show that teacher supervised training reduces reconstruction fidelity at fixed rate, and that fidelity correlates with cross oracle transfer.

That closes the loop.

5) Implementation plan
5.1 Repo reorg into a new clean folder

Make a new root so you can reboot after crashes without hunting.

Example:

/home/kosta/projects/fatsc_multidata/

Inside, keep a clean top level:

fatsc_multidata/
  README.md
  RUNBOOK.md
  Makefile
  pyproject.toml or requirements.txt
  configs/
    datasets/
    oracles/
    codec/
    sweeps/
  src/
    data/
    oracles/
    codec/
    eval/
    analysis/
    utils/
  scripts/
    00_env_check.sh
    01_prepare_data.py
    02_train_oracles.py
    03_select_teacher.py
    04_train_codec.py
    05_eval_cross_oracle.py
    06_feature_loss.py
    07_aggregate_results.py
    08_make_figures.py
    09_make_tables.py
    10_build_paper_bundle.sh
  runs/
    manifests/
    logs/
    results/
    figs/
  paper/
    main.tex
    references.bib
    figs/   (symlink or copied)

5.2 Reference and reuse your existing artifacts

From your current project, you already have:

results/paper_results.csv

figs/rate_distortion_comprehensive.pdf

results/weight_sweep_lambda_plot.png

LaTeX paper at paper_bundle/paper/main.tex

Do this:

Copy your current codec and evaluation code into src/codec/ and src/eval/

Copy your aggregation logic that produces paper_results.csv into scripts/07_aggregate_results.py

Keep the same schema so you can compare old vs new.

5.3 One command pipeline

Your goal is:

“I can rebuild every table and figure from scratch.”

In Makefile define:

make data

make train_oracles

make train_codec

make eval

make analyze

make paper_artifacts

make all

Even if under the hood you run only a subset, that interface makes rebooting easy.

5.4 Results schema

Define a single canonical results CSV, append only, never overwrite rows in place.

Minimum columns:

Identifiers:

dataset, split, horizon, lookback_len, freq, D

oracle_name, oracle_seed, oracle_ckpt_path

teacher_name, teacher_val_mse

codec_name, codec_seed, codec_ckpt_path

Cz, ds, quant, lambda, rate_bits, bytes_payload, bytes_header, bytes_total

Metrics:

mse_raw, mse_codec, degradation_pct

recon_mse

optional: mae_raw, mae_codec

Feature loss:

acf_l2, pacf_l2, psd_l2, xcorr_l2, diff_dist_kl, etc.

This prevents you from having to rerun anything just to answer a reviewer question.

6) Work tracking system so you never “lose the thread” after crashes

This is critical and simple.

6.1 The three files that keep you sane

RUNBOOK.md
Exact commands to reproduce the pipeline and where outputs go.

runs/manifests/manifest.yaml per experiment run
Contains the config hash, git commit, command, and outputs.

WORKLOG.md
A daily log with checkboxes and links to run IDs.

6.2 Run ID convention

Every run creates a folder:

runs/2026-02-02_134500_etth1_h96_teacherPatchTST_cz8_lam0p1_seed42/

Inside:

config.yaml

stdout.log

metrics.json

artifacts/ (checkpoints, plots)

DONE.txt or FAILED.txt

This makes partial progress usable. If an agent crashes, you still have a structured run directory.

6.3 “Idempotent scripts”

Each script should:

Check if its output already exists for that run ID

Skip if done

Never destroy previous runs

This is the key to rebooting.

7) Concrete milestone plan
Milestone A: Lock the pipeline on ETTh1

Deliverables:

Reproduce your existing ETTh1 figures and tables from the new repo

Confirm paper_results.csv matches old headline numbers at Cz=4 and Cz=8

Exit criteria:

You can run make all DATASETS=ETTh1 and regenerate:

rate distortion plot

weight sweep plot

tables 1 to 4

Milestone B: Multi dataset oracle training and teacher selection

Deliverables:

For each dataset, H96 oracle leaderboard and teacher selection output

A summary table: best teacher per dataset

Exit criteria:

results/teacher_leaderboard.csv exists and is stable

Milestone C: Multi dataset codec training at 2 to 3 rates

Deliverables:

Codec checkpoints per dataset per rate for lambda in {0.0, 0.1, 1.0} on a subset

Full lambda sweep only at knee rate on 2 datasets (for paper story)

Exit criteria:

All codecs trained with manifests and logged

Milestone D: Cross oracle cross horizon evaluation

Deliverables:

Master results CSV with all (dataset, oracle, horizon, rate) rows

Main figure: heatmap of degradation across oracles and horizons

Main table: average degradation at 4.79 bits across datasets and oracles

Exit criteria:

At least 10 datasets completed end to end

Milestone E: Feature loss analysis and IB narrative

Deliverables:

Feature deltas computed for every evaluation row

Correlation analysis figure and table

A short mechanistic section draft in markdown, ready to paste into LaTeX

Exit criteria:

You can answer: “what structural properties are most predictive of failure?”

Milestone F: Writing and claim hygiene

Deliverables:

Claims table auto generated from results CSV, like you already do

Paper updated:

stronger related work

new multi dataset results

cross oracle story

analysis section

Exit criteria:

Everything in the paper is backed by a row in the CSV

8) Paper outline aligned with the experiments

Introduction

bandwidth and storage motivation

task aware compression for forecasting

cross oracle cross horizon as “forecasting relevant structure” test

Method

codec architecture, rate accounting

teacher supervision objective

training protocol

Experimental setup

datasets, horizons, oracles, teacher selection

evaluation protocol and degradation metric

Results

rate distortion curves across datasets

cross oracle table at fixed rate

cross horizon transfer table

teacher weight sweep at knee

Analysis

what is lost: feature deltas

correlation with degradation

IB framing and knee regime explanation

Limitations

domains where transfer fails

oracle seed robustness

variable length sequences

Conclusion

9) What to do about Weather specifically

You already marked Weather as “deprecated due to evaluation bug” in your current ETTh1 paper bundle.

In the new plan, treat Weather as a first class target, but only after you implement a robust evaluation harness that prevents silent failures.

Concrete guardrails:

Always compute and log mse_raw and mse_codec on the same evaluation loader and same normalization.

Assert original_mse > 0 and compressed_mse > 0 as you already do.

Add a “sanity baseline” row: identity codec should yield near zero degradation.

Add a “shape check” and “inverse transform check” for Weather since Weather often has different normalization conventions and more channels.

Then Weather can re enter as a real result instead of a footnote.

10) Deliverable checklist you can paste into WORKLOG.md
Repo and reproducibility

 New repo created with clean structure

 Makefile targets exist and work

 Run manifests produced for every run

 Canonical results CSV schema locked

Modeling

 Oracles train and evaluate for all datasets at H96

 Teacher selection output saved

 Codec trains for all datasets at Cz in {2,4,8}

 Lambda control: {0.0, 0.1, 1.0} at least on knee and mid rate

Evaluation

 Cross oracle evaluation implemented and validated on ETTh1

 Cross horizon evaluation implemented and validated

 Baseline uniform_ds implemented for all datasets

Analysis

 Feature loss metrics computed for all rows

 Feature loss vs degradation correlation completed

 IB section drafted with knee explanation

Paper

 Figures generated from scripts, no manual edits

 Tables generated from scripts, no manual edits

 Claims table auto generated from CSV

 References updated with key related work
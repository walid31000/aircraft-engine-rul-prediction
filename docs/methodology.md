# Methodology

This document describes how the research was done: data handling, models, sensor reduction, the experiment
designs, the transfer test and the statistics. Each numerical statement cites the file it comes from.
Where a choice was made after seeing results, or where a protocol was declared, that is stated.

Contents: [1 Data](#1-data-and-preprocessing) · [2 Windows and targets](#2-rul-targets-and-windows) ·
[3 Features](#3-features) · [4 Evaluation sets](#4-evaluation-sets) · [5 Models](#5-models-and-model-selection) ·
[6 Sensor ranking and budgets](#6-sensor-ranking-and-budgets) · [7 Sensor-budget experiment](#7-the-sensor-budget-experiment-174-conditions) ·
[8 FD003 transfer](#8-fd001-to-fd003-zero-shot-transfer) · [9 RUL-stage analysis](#9-rul-stage-analysis) ·
[10 Statistics](#10-statistical-methodology) · [11 NASA score](#11-nasa-asymmetric-score) ·
[12 RUL-cap sensitivity](#12-rul-cap-sensitivity) · [13 Limits](#13-methodological-limits)

---

## 1. Data and preprocessing

Source: NASA C-MAPSS (see [data.md](data.md)). Configuration: `configs/session1_fd001.yaml`.

- **Subset used for training and selection:** FD001 only. The FD003 files are read only in the Session 8
  transfer study, and no model is trained on them.
- **Sensors:** 14 of the 21 sensors are kept. Sensors 1, 5, 6, 10, 16, 18 and 19 are dropped because they are
  constant or near-constant on FD001, and the three operational settings are dropped because FD001 has one
  operating condition. The pipeline fails if a selected sensor is constant on the training engines.
- **Engine-level split:** 20 % of the FD001 training engines (seed 42) form the validation set, giving
  80 training and 20 validation engines. Splitting by engine, not by window, prevents windows of one engine
  from appearing on both sides.
- **Scaling:** a scaler is fitted on the training engines only, then applied unchanged to validation and
  test data. In Session 8 the FD001 scaler is also applied to FD003 without refitting.
- **Sensor order:** the 14 sensors are kept in the order of the Session 1 configuration. The frozen sensor
  subsets refer to that order.

## 2. RUL targets and windows

- **RUL definition:** for a training cycle, `RUL = max_cycle - cycle` for the engine.
- **Cap:** the target is `min(RUL, 125)` (piecewise-linear cap, `rul.cap` in the configuration). The cap
  is declared before training and is kept in all FD001 and FD003 evaluations.
- **Windows:** 30 consecutive cycles of one engine, stride 1. The target is the capped RUL at the last
  cycle of the window.
- **Counts:** training 14,459 windows; FD001 validation 3,272 windows from 20 engines (source:
  `artifacts/session7/` report section 2 and `artifacts/session8/candidate_summary.csv`).
- **Official test sets:** one window per engine, taken from the last 30 cycles, labelled with the official
  RUL file. FD003 test: 100 windows, of which 29 have true RUL of 50 or less, 39 have 51 to 100, and 32
  have more than 100 (`artifacts/session8/stage_counts_fd003_test.csv`).

## 3. Features

- **Classical models** (random forest, gradient boosting): per sensor, six statistics over the 30-cycle
  window: last value, mean, standard deviation (population), minimum, maximum and the least-squares slope
  against the cycle index. This gives 14 x 6 = 84 columns, in sensor-major order named `<sensor>__<feature>`
  (`src/tabular_features.py`). For a sensor subset of size k, 6k columns are used.
- **Deep models** (LSTM, GRU, CNN/TCN, Transformer): the raw 30 x k window, with no hand-built features.

## 4. Evaluation sets

The study uses several sets that are not interchangeable:

| Set | Engines | Windows | Used for |
|---|---|---|---|
| FD001 training | 80 | 14,459 | fitting models |
| FD001 validation | 20 | 3,272 | model and hyperparameter selection; permutation ranking; sensor-budget study |
| FD001 official test | 100 | 100 (last window) | recorded in earlier sessions; quoted for context only |
| FD003 training trajectories | 100 | 21,820 | Session 8 secondary evaluation; not used for training |
| FD003 official test | 100 | 100 (last window) | Session 8 primary transfer evidence |

The FD001 official-test arrays were not reopened for the Session 8 transfer study. Its FD001 test values are
those recorded in Sessions 3 to 6 (see section 8 below).

## 5. Models and model selection

**Architectures** (frozen definitions in the study configurations and `artifacts/`):

| Model | Study | Definition |
|---|---|---|
| Random forest | Session 3 | 100 trees, max depth 20, min leaf 10, max features 0.3 |
| Gradient boosting | Session 3 | histogram boosting, 200 iterations, learning rate 0.03, max depth 6, L2 1.0, min leaf 20 |
| LSTM | Session 4 | hidden 32, 2 layers, dropout 0, last-step head |
| GRU | Session 4 | hidden 64, 1 layer, dropout 0.2, last-step head |
| TCN | Session 5 | 32 channels, kernel 3, dilations 1, 2, 4, 8; receptive field 61; dropout 0.1 |
| Transformer | Session 6 | d_model 64, 4 heads, 2 layers, feed-forward 128, last-step pooling, sinusoidal positions, pre-norm, dropout 0.1 |

Size counts: random forest 117,656 tree nodes and gradient boosting 12,196 tree nodes (tree counts, not
comparable with neural-network parameters); LSTM 14,625, GRU 15,425, TCN 23,617 and Transformer 68,097
parameters
(`artifacts/session6/selected_transformer.json`, `artifacts/session5/selected_tcn.json`,
`artifacts/session4/selected_gru.json`).

**Training of deep models** (frozen training protocol, identical across the deep families): Adam with
learning rate 0.001, batch size 256, at most 60 epochs, early stopping with patience 8 and minimum change
1e-5, gradient clipping at 1.0, learning-rate reduction on plateau (factor 0.5), target divided by 125,
seed 42, CPU.

**Stability gate** (Sessions 4 to 6, declared in the configurations): before each family's study, the
network must be able to fit 64 training windows (300 epochs, learning rate 0.01, training loss reduced by
at least half). A family that cannot fit a tiny batch would not be a meaningful comparison.

**Selection rule** (validation data only, declared before the studies):

- The candidate with the lowest validation RMSE is the reference.
- Candidates within 1 % of that RMSE are treated as equivalent.
- Among equivalent candidates the choice is the smallest model. The configurations state this as the fewest
  tree nodes (Session 3), and as the fewest parameters, then lower inference latency, then the declared grid
  order (Session 5; Session 6 applies the same rule with a latency tie-break).

The test set was evaluated for the selected models only. Session 3 records that test evaluation happened
once, for the selected models. Sessions 4 to 6 report official-test rows for their selected models, and
Session 6 states that those values were recorded and not used for selection. Section 13 covers what this
does and does not establish.

## 6. Sensor ranking and budgets

Two rankings are computed from training or validation data (`src/sensor_ranking.py`, Session 3 configuration):

- **Correlation ranking (training data only):** absolute Pearson correlation between each sensor's value at the
  last cycle of each training window and the capped RUL.
- **Permutation ranking (validation data):** the validation permutation importance of a fitted random forest,
  per feature column, summed over each sensor's six features. Because the validation engines are also used
  to report results, this ranking is **selection-contaminated** in the Session 7 and 8 analyses.

Budgets: k = 14 (all sensors), 10, 7, 4 and 2. A ranked subset is the top-k of its ranking. Subsets are
frozen in `artifacts/session3/sensor_subsets_topk.json`.

## 7. The sensor-budget experiment (174 conditions)

Design (Session 7; `configs/session7_main_experiment.yaml`, `artifacts/session7/experiment_plan.json`):

- Six architectures: random forest, gradient boosting, LSTM, GRU, TCN, Transformer.
- For each architecture: the full set (1 condition), correlation-ranked and permutation-ranked subsets at
  budgets 10, 7, 4 and 2 (8 conditions), and five random subsets at each of the same four budgets (20
  conditions). That is 29 per architecture and **174** in total.
- Training seed 42 only. Evaluation on FD001 validation only. The official test is not part of this
  experiment.
- **Reproducibility gate:** before the reduced matrix runs, the six full-sensor models are retrained from
  their frozen definitions and must reproduce the canonical validation predictions exactly (weights too,
  for deep models). The gate passed for all six (`artifacts/session7/reproducibility_gate.json`).
- **Tolerance:** "retains performance" means a relative RMSE increase of at most 5 %, declared in the
  configuration before the experiment.
- **Statistics:** Wilcoxon signed-rank tests, paired over the 20 validation engines (per-engine RMSE), two-sided,
  Holm correction within each family. Families: reduced against own full set, and ranked against the mean of
  the five random subsets. Bootstrap: 10,000 resamples, seed 12345.
- **Canonical status:** the Session 7 execution was made from a clean commit, `0b7d0b3`, and is the canonical
  execution for the frozen matrix. Its manifest records a code fingerprint that the current source does not
  reproduce, because later hardening changed the fingerprinted module list. See
  [provenance.md](provenance.md#why-the-fingerprints-differ).

Outputs: `artifacts/session7/master_summary.csv`, `statistics.csv`, `random_controls.csv`,
`ranked_vs_random.csv`, `robustness.csv`, `degradation.csv`, `pareto.json`, `conclusions.json`.

## 8. FD001-to-FD003 zero-shot transfer

Design (Session 8; `configs/session8_evaluation.yaml`, protocol version 1 in
`reports/session8_evaluation_protocol.md`):

- **Candidates:** 11 frozen models, chosen from FD001 validation results (`configs/session8_evaluation.yaml`,
  section `candidates`): the six full-sensor models, and five reduced models: GRU permutation 10, TCN
  permutation 7, gradient boosting random 10 (mean of five draws), GRU permutation 2, GRU correlation 2.
- **No retraining.** Weights, subsets and the FD001 scaler are used unchanged. The 174 canonical models were
  used for inference only, after each reproduced its stored FD001 predictions exactly.
- **Inputs:** the 14 FD001 sensors in the same order, FD003 windows of 30 cycles, the target
  `min(RUL, 125)`.
- **Primary evidence:** FD003 official test (100 engines, one window each). Secondary: FD003 training
  trajectories (21,820 windows from 100 engines, not used for training).
- **Label access:** the FD003 test labels are read under an explicit authorization, and every read is written to
  an access ledger. The access log records two label reads; the protocol said one. The second read rebuilt the
  tables from cached predictions to check determinism, and the report records that inference was not run again
  (`reports/session8_research_report.md`, section 13, item 11).
- **Metrics on each set:** RMSE, MAE, R2, NASA score, per-engine means, and 95 % bootstrap intervals for RMSE.

**Comparison with FD001 test.** The FD001 official-test values (RMSE 11.59 to 14.56 across the six
architectures) were recorded in Sessions 3 to 6 and are quoted in the Session 8 report, section 4. They were
known to the researcher before the Session 8 design. They are used only as context for the ratio between FD003
and FD001 terminal tests.

## 9. RUL-stage analysis

Errors are grouped by the **uncapped** true RUL of the window's last cycle:

| Stage | True RUL |
|---|---|
| near failure | 0 to 50 cycles |
| intermediate | 51 to 100 cycles |
| early life | 101 cycles and above |

Stages use the uncapped RUL, which is identical to the capped RUL below 125 cycles. Per-engine errors are
aggregated for each stage. Sources: `artifacts/session8/stage_metrics.csv`, `stage_full_vs_reduced.csv`,
`stage_counts_fd003_test.csv`. Figures 23 to 24.

Other error-analysis outputs: worst engines by absolute error, late-prediction share and mean signed error
(`worst_engines.csv`, `asymmetry.csv`), and agreement between the models' worst-engine sets
(`family_agreement.csv`). Figures 25 to 29.

## 10. Statistical methodology

**Session 7 (FD001 validation, 20 engines):** Wilcoxon signed-rank on per-engine RMSE, two-sided, Holm within
family. Two families of comparisons (reduced against full; ranked against the random mean).

**Session 8 (FD003 test, 100 engines):**

- Per-engine absolute error is paired between two candidates; Wilcoxon signed-rank, zeros dropped, two-sided.
- Holm correction within each declared family: family A (reduced against own full, five tests), family B
  (full against the Transformer, five tests), family C (ranked against the mean of five random draws; 48 tests:
  six models x four budgets x two rankings).
- Effect size: median paired difference, bootstrap 95 % interval (10,000 resamples, seed 12345) and rank-biserial
  correlation.
- **Post hoc checks** (`artifacts/session8/posthoc_checks.csv`, labelled *post hoc*): one Holm correction over
  all 58 declared tests, and an exact sign test. These were added after the first results were seen.

**Caveats on these tests.** The tests use per-engine absolute error, not RMSE, and the two can disagree. They
describe one trained instance of each model and say nothing about training-seed variation. Engines are shared
between paired comparisons. A non-significant result is not evidence of equivalence.

## 11. NASA asymmetric score

For each window, with `d = predicted - true` RUL:

- `score = exp(-d / 13) - 1` when `d < 0` (early prediction),
- `score = exp(d / 10) - 1` when `d >= 0` (late prediction).

Late predictions are penalised more heavily. The score is summed over windows, so it grows with the number of
windows. Compare it only between sets of equal size (the official test sets have 100 windows each; FD001
validation has 3,272). The implementation is in `src/metrics.py`.

## 12. RUL-cap sensitivity

The frozen training cap is 125 cycles. Session 8 tests two alternative training caps, 100 and 150, on seven
configurations: the six full-sensor models and the GRU permutation 10 subset. For each, a model is refit with
the alternative cap. The comparison uses FD001 validation windows whose target is the same under every cap,
namely those with true RUL of at most 100 (2,020 windows). The control refit at cap 125 must reproduce the
canonical predictions, and it did for all seven configurations (`artifacts/session8/sensitivity_cap.csv`).

Evaluation-target sensitivity: the FD003 test is scored against the capped target (125) and against the
uncapped target. RMSE changes by 0.1 to 1.2 cycles across the candidates
(`artifacts/session8/sensitivity_target.csv`). This document does not summarise the ranking comparisons in
`artifacts/session8/sensitivity_ranking.csv`; read that file and the Session 8 report, section 9, for them.
Figure 31 shows the cap study.

The cap study covers one dataset, one seed and two alternative caps. Its refits belong to the Session 8
execution record and are not reproduced here.

## 13. Methodological limits

- **One training seed** throughout. The report does not estimate seed variation.
- **Selection on FD001 validation** (architectures, hyperparameters, early stopping, permutation ranking, candidate
  list). The rankings and candidates were not chosen on FD003.
- **FD003 test is no longer untouched.** It has been read and analysed, and two label reads are logged.
- **Declared versus post hoc.** The configuration files were fixed before the relevant results, but the
  first draft of the Session 8 protocol was not preserved, and the access log is self-attested. The report
  labels each analysis as declared, secondary, *post hoc* or exploratory.
- **Simulated data with one operating condition** for FD001 and FD003.
- **Different protocols** on FD001 validation, FD003 trajectories and terminal windows. Their differences are not
  a pure generalisation gap.
- **Scaling is part of the transferred model**; no normalisation or domain adaptation was studied.

For the full list, see the Session 8 report, section 13, and the Session 7 report, section 16.

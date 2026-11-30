# Experiments

The research is organised by question, not by chronology. For each topic this page gives the question, the
evidence files, the result as the source reports state it, and the caveat that applies. Tables are linked, not
copied; open the CSV or report for the full numbers.

**Reading rule.** Three evaluation sets are used and must not be compared as identical:

- **FD001 validation** (20 engines, 3,272 windows): used for choices, so descriptive.
- **FD001 official test** (100 engines, one window each): recorded in earlier sessions; context only.
- **FD003 official test** (100 engines, one window each): zero-shot transfer; the primary transfer evidence.

Numbers quoted below come from `artifacts/` and `reports/`. The commands that produced the experiments are
listed in [README section 18](../README.md#18-command-line-usage-and-safety-notes). None of them is run by this
documentation.

## Contents

1. [Baseline model comparison](#1-baseline-model-comparison)
2. [Deep-learning architecture evaluation](#2-deep-learning-architecture-evaluation)
3. [Sensor-budget experiments](#3-sensor-budget-experiments)
4. [Correlation versus permutation ranking](#4-correlation-versus-permutation-ranking)
5. [Random baselines](#5-random-baselines)
6. [Robustness and computational efficiency](#6-robustness-and-computational-efficiency)
7. [Cross-domain generalisation](#7-cross-domain-generalisation)
8. [Error-stage behaviour](#8-error-stage-behaviour)
9. [Distribution shift](#9-distribution-shift)
10. [Statistical comparisons](#10-statistical-comparisons)
11. [Sensitivity analysis](#11-sensitivity-analysis)
12. [Index of artifacts and reports](#12-index-of-artifacts-and-reports)

---

## 1. Baseline model comparison

**Question.** What does a trivial or linear model achieve on the same windows, to anchor the other results?

**Design.** Two baselines run through the shared experiment engine: a constant predictor (training mean of the capped
RUL) and ordinary least squares on the last cycle's 14 sensor values. Configuration: `configs/session2_benchmark.yaml`
(entry point: `src/experiments/run_benchmark.py`).

**Evidence.** The baseline rows are stored in the git-ignored `results/benchmark_results.csv` and are not quoted in
this edition, because the tracked reports do not contain them. Reproduction level 3 is needed to read them.

**Caveat.** The baselines are included only as a reference for the scale of errors.

## 2. Deep-learning architecture evaluation

**Question.** Which sequence architecture works best on FD001 validation, and at what cost?

**Design.** LSTM and GRU (Session 4), CNN and TCN (Session 5), Transformer (Session 6), all on the 14 sensors. Each study
had a stability gate (the network must fit a 64-window batch), a candidate grid, and selection on validation RMSE with a
1 % equivalence band; among equivalent candidates the smaller model was chosen (see
[methodology.md, section 5](methodology.md#5-models-and-model-selection)).

**Evidence and results (FD001 validation, RMSE in cycles):**

| Study | Selected model | Validation RMSE | Report |
|---|---|---|---|
| Session 3 | Random forest (117,656 tree nodes) | 12.95 | `reports/session3_classical_ml_report.md` |
| Session 3 | Gradient boosting | 12.79 | same |
| Session 4 | LSTM (hidden 32, 2 layers) | 12.99 | `reports/session4_recurrent_report.md` |
| Session 4 | GRU (hidden 64, 1 layer) | 12.44 | same |
| Session 5 | TCN (32 channels, dilations 1-2-4-8) | 14.64 | `reports/session5_convolutional_report.md`, `artifacts/session5/architecture_study.csv` |
| Session 6 | Transformer (d_model 64, 2 layers, last pooling) | 12.32 | `reports/session6_transformer_report.md`, `artifacts/session6/architecture_study.csv` |

These are the values recorded by the studies. The Session 7 reproducibility gate retrained the six full-sensor models from
their frozen definitions and reproduced the same validation RMSE (`reports/session7_main_experiment_report.md`, section 6;
the values also appear in `artifacts/session8/candidate_summary.csv`).

**Results to note.**

- Transformer 12.32 and GRU 12.44 differ by 0.96 %. The Session 6 report states that this gap is inside its 1 %
  equivalence band and "should not be read as a difference" from one seed.
- The Session 6 selection reports "1 of 8 within 1 %" for the Transformer's candidate set.
- The TCN's validation RMSE is the highest of the six.

**Caveats.** One seed. Hyperparameters and architectures were chosen on the same validation engines that are used to
report the result. The FD001 official-test RMSEs (Transformer 12.92, GRU 14.30, TCN 14.56, LSTM 13.86) were recorded
in these studies; the Session 6 report states that they were not used for selection, but they were known.

## 3. Sensor-budget experiments

**Question.** How does validation error change as the sensor budget falls from 14 to 10, 7, 4 and 2?

**Design.** Six architectures; for each, the full set, two rankings and five random subsets at four budgets: 174 conditions
(`artifacts/session7/experiment_plan.json`). Training seed 42. Evaluation on FD001 validation only.

**Evidence.** `artifacts/session7/master_summary.csv` (one row per condition), `degradation.csv` (relative change from
the full set), `robustness.csv`, `pareto.json`, `conclusions.json`. Report: `reports/session7_main_experiment_report.md`,
sections 7, 8 and 16.

**Results (Session 7 report, as stated).**

- Error was higher at smaller budgets overall. It rose at every budget step in 17 of 18 model-and-strategy sequences.
- Within the 5 % tolerance, the mean of random subsets stayed within tolerance at 10 sensors for random forest,
  gradient boosting and TCN. Correlation subsets stayed within tolerance for no model.
- Permutation subsets stayed within tolerance at 10 sensors for random forest, gradient boosting and GRU, and at 7 for
  the TCN.
- Eight conditions are non-dominated in (RMSE, latency). The report reads the Pareto front practically as the full-sensor
  GRU (12.440 cycles, 3.1 ms) and the full-sensor Transformer (12.321 cycles, 8.6 ms); this reading was made after the
  results were seen.

**Caveats.** Permutation subsets are selection-contaminated (below). Latency is a single measurement on one laptop.
Within-model latency differences between sensor subsets are not interpretable.

## 4. Correlation versus permutation ranking

**Question.** Does a ranking computed from the data rank sensors better than the alternatives?

**Design.** Correlation: absolute Pearson correlation of each sensor with capped RUL on training windows. Permutation:
validation permutation importance of a fitted random forest. Both are computed in Session 3
(`artifacts/session3/sensor_ranking_correlation.csv`, `sensor_ranking_permutation.csv`,
`sensor_ranking_comparison.json`). The two rankings were then compared as subsets.

**Results.**

- **Agreement between the rankings is low.** Spearman correlation between the two rankings is -0.134 (p = 0.648), and
  neither is declared correct. Top-k Jaccard overlap is 0.43 at k = 10, 0.27 at k = 7, and 0.33 at k = 4 and k = 2
  (`reports/session3_classical_ml_report.md`, "Ranking agreement").
- Permutation subsets had lower FD001 validation RMSE than correlation subsets in 24 of 24 model-and-budget pairs
  (Session 7 report, section 16). This comparison is not independent: permutation ranking used the validation labels.
- Correlation subsets beat the random mean in 2 of 24 pairs on FD001 validation.

**Caveat (selection contamination).** The permutation ranking used the labels of the 20 validation engines on which
its subsets are then scored. These comparisons are descriptive. They do not show that permutation-based selection
generalises. On FD003 test, descriptively, the permutation-ranked subset had lower RMSE than the random mean in 19 of 24 pairs,
and the correlation-ranked subset in 11 of 24 (Session 8 report, section 12, question 5). The Session 8 report does not
take this as establishing a general advantage of either method. The significance counts are in section 5.

## 5. Random baselines

**Question.** Is an informed subset better than a random subset of the same size?

**Design.** Five random subsets per model and budget (seeds 101 to 105), compared against the mean of the five draws
(family "ranked versus random mean"). Evidence: `artifacts/session7/random_controls.csv`, `ranked_vs_random.csv`.

**Results.**

- On FD001 validation, no ranked-versus-random comparison was significant after Holm correction (0 of 24 for each
  ranking). The Session 7 report notes that this does not establish equivalence.
- On FD003 test, the Session 8 family C (48 tests) gives: permutation 13 of 24 significantly lower than the random mean
  and none higher; correlation 5 lower and 12 higher (`artifacts/session8/statistics.csv`).

**Caveat.** On FD003 test, 12 of 24 correlation-ranked comparisons are significantly *higher* (worse) than the random mean,
and 5 are significantly lower. The Session 8 report states that the mechanism is untested.

## 6. Robustness and computational efficiency

**Question.** How sensitive is each architecture to sensor removal, and what does each cost in latency and size?

**Design.** Relative RMSE increase over ranked subsets (Session 7 `robustness.csv`); latency, throughput, training time and
size (`master_summary.csv`, `master_results.csv`).

**Results (Session 8 section 11, FD001 validation RMSE and FD003 test RMSE):**

| Model (14 sensors) | FD001 val RMSE | FD003 test RMSE | Latency ms per 256 windows | Size, bytes |
|---|---|---|---|---|
| GRU | 12.44 | 27.52 | 3.1 | 65,645 |
| Gradient boosting | 12.79 | 20.98 | 3.5 | 875,517 |
| Random forest | 12.95 | 20.02 | 4.3 | 8,505,496 |
| LSTM | 12.99 | 23.41 | 5.0 | 63,262 |
| Transformer | 12.32 | 30.95 | 8.6 | 284,038 |
| TCN | 14.64 | 116.53 | 48.5 | 101,674 |

Source: `reports/session8_research_report.md`, section 11, and `artifacts/session8/master_results.csv`.

**Caveats.** Latency and training time were measured once, on one laptop, and not controlled for power or load. Parameter
counts and tree node counts are not the same kind of complexity. The report supports coarse family-level statements only.
The robustness index of the TCN (the least sensitive to sensor removal on FD001) is relative to a weak full model, and
says nothing about domain shift.

## 7. Cross-domain generalisation

**Question.** Do FD001-trained models, with frozen weights and the FD001 scaler, work on FD003?

**Design.** Eleven candidates (six full, five reduced) applied to FD003 test (100 engines, one window each) and to FD003
training trajectories (21,820 windows, not used for training). Evidence: `artifacts/session8/candidate_summary.csv`,
`master_results.csv`, `generalization_gap.csv`, `architecture_order.csv`.

**Results.**

- Every full-sensor model has a higher FD003 test error than FD001 test error: the ratio is 1.6 to 2.4 for all except the
  TCN, which is 8.0 (*post hoc* grouping; `generalization_gap.csv`).
- The TCN fails: its FD003 test RMSE is 116.5, with R2 of -7.85.
- Architecture order is not stable. Spearman correlation of the six models' ranks: FD001 validation with FD003 test 0.03;
  FD001 test with FD003 test 0.83; FD001 validation with FD001 test 0.31 (Session 8 report, section 5). Random forest is
  first on both terminal tests.
- The two-sensor permutation GRU has FD003 test RMSE 18.05 against 27.52 for the full GRU. The correlation-ranked
  two-sensor GRU has 19.99. Both are on the candidate list because they are the aggressive reductions; neither is a
  general finding (see [README section 13](../README.md#13-important-research-findings)).

**Caveats.** FD003 test has been read and analysed; it cannot serve again as untouched data. Six models and one seed make
the rank correlations uncertain. FD001 validation and FD003 test are different protocols.

## 8. Error-stage behaviour

**Question.** Where in the life of an engine do the models fail?

**Design.** Errors grouped by uncapped true RUL: near failure (0-50), intermediate (51-100), early life (101 and above).
Evidence: `stage_metrics.csv`, `stage_full_vs_reduced.csv`, `stage_counts_fd003_test.csv` (29, 39 and 32 engines). Figures 23
and 24.

**Results (Session 8 report, section 6, as stated).**

- On FD003 test, all six full-sensor models are strongly optimistic near failure.
- On the FD003 training trajectories, the largest errors of random forest, gradient boosting, LSTM and GRU fall in the
  intermediate stage, not near failure.
- The two-sensor permutation GRU's gain is concentrated near failure: MAE 8.3 against 30.5 for the full GRU. In early
  life it is slightly worse: 11.6 against 10.2.

**Caveat.** The near-failure group has 29 engines. Stage differences are descriptive.

## 9. Distribution shift

**Question.** Are some sensors transferred to FD003 in a way that changes model behaviour?

**Design.** Per-sensor distribution comparison of FD001 and FD003 channels (`input_shift.csv`, figure 32), and the
association between reduced subsets containing a sensor and their FD003 error (`exploratory_sensor_exposure.csv`).

**Results.**

- FD003 moves several channels far outside the FD001 range, most clearly sensors 7 and 12, in both the FD003 training file
  and the test windows.
- For every architecture, subsets containing sensor 7 or sensor 12 have higher FD003 error than subsets without them
  (for example, the TCN: 114.9 against 26.2 with sensor 7 and without it; Session 8 report, section 5).

**Caveat.** Explicitly exploratory and *post hoc*. Subsets differ in several sensors at once, and no controlled intervention
was part of the protocol. The shift is consistent with the second fault mode in FD003, but per-engine fault labels are not
available, so this cannot be attributed to that mode.

## 10. Statistical comparisons

**Question.** Which differences survive a multiple-comparison correction?

**Design.**

- Session 7: Wilcoxon signed-rank on per-engine RMSE over 20 FD001 validation engines, two-sided, Holm within family.
- Session 8: Wilcoxon signed-rank on per-engine absolute error over 100 FD003 test engines, zeros dropped, two-sided, Holm
  within family (families A: 5, B: 5, C: 48 tests); bootstrap intervals with 10,000 resamples and seed 12345.

**Evidence.** `artifacts/session7/statistics.csv`, `artifacts/session8/statistics.csv`, `posthoc_checks.csv`.

**Results.** Summarised in [README section 12](../README.md#12-statistical-evidence). Key points:

- Family A: GRU permutation 2 against GRU full is significant (adjusted p 0.0071); GRU permutation 10 and GRU correlation 2
  are not (0.61 and 0.40).
- Family B: all five full models differ significantly from the Transformer, the TCN with higher error.
- Post hoc, one correction over all 58 declared tests: the permutation GRU result remains significant (0.041); the GRU
  against Transformer difference does not (0.15).

**Caveats.** Per-engine absolute error, not RMSE, is tested, and the two can disagree. Tests describe one trained instance per
model. Non-significance is not equivalence. Session 7 tests on FD001 validation are selection-affected.

## 11. Sensitivity analysis

**Question.** Do the conclusions depend on the training cap (125 cycles), on the evaluation target, or on the ranking method?

**Design.**

- **Training cap:** the seven configurations (six full-sensor models and the GRU permutation 10) refitted at caps 100 and 150
  and compared with the frozen cap 125 on FD001 validation windows whose target is unchanged (2,020 windows). The cap-125
  control refit must reproduce the canonical predictions, and it did (`sensitivity_cap.csv`).
- **Evaluation target:** FD003 test scored against the capped (125) and uncapped target (`sensitivity_target.csv`). RMSE
  changes by 0.1 to 1.2 cycles.
- **Ranking method:** comparison of ranked and random subsets across three datasets (`sensitivity_ranking.csv`).

**Results.** The cap-125 control reproduced the canonical predictions for all seven configurations. The evaluation-target change
is small. The ranking-method comparison is in `sensitivity_ranking.csv`; this document does not summarise it.

**Caveats.** One dataset, one seed and two alternative caps. The refits belong to the Session 8 execution record and are not
reproduced here.

## 12. Index of artifacts and reports

| Topic | Tables and manifests | Reports and figures |
|---|---|---|
| Data and features | the Session 1 manifest is in the git-ignored `data/processed/fd001/` | `reports/session1_validation_report.md`, `session1_channel_diagnostics.csv`, figures 1 to 5 |
| Baselines | ignored: `results/benchmark_results.csv` | `reports/research/model_development.md` |
| Classical models and rankings | `artifacts/session3/*.csv`, `*.json` | `reports/session3_classical_ml_report.md`, figures 6 and 7 |
| Recurrent models | `artifacts/session4/*.json` | `reports/session4_recurrent_report.md`, figures 8 and 9 |
| Convolutional models | `artifacts/session5/*.csv`, `*.json` | `reports/session5_convolutional_report.md`, figures 10 to 12 |
| Transformer | `artifacts/session6/*.csv`, `*.json` | `reports/session6_transformer_report.md`, figures 13 to 16 |
| Sensor-budget study | `artifacts/session7/*.csv`, `*.json` | `reports/session7_main_experiment_report.md`, figures 17 to 21 |
| Generalisation and reliability | `artifacts/session8/*.csv`, `*.json` | `reports/session8_research_report.md`, figures 22 to 32 |
| Protocols and audits | — | `reports/session8_evaluation_protocol.md`, `session8_reproducibility.md`, `session8_audit_remediation.md`, `session8_integrity_review_note.md`, `reports/session7_followup/`, `reports/session7_incidents/` |
| Notebook | `notebooks/session8_error_analysis.ipynb` | reads `artifacts/session8/` |

Reader-facing indexes: [reports/research/](../reports/research/) and [reports/figures/README.md](../reports/figures/README.md).

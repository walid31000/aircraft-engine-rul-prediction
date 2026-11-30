# Research history: how the implementation was built, and why some names still say "session"

This is a reference document. The research was carried out in eight implementation stages, called Sessions 1 to 8
in the original repository. The stages were steps in building one research project, not separate products. The
public documentation is organised by research component ([README](../README.md), [experiments.md](experiments.md)).
This page maps the stages to components and files, for readers who need to trace a file or a result.

## Stage map

| Stage | Research component | Main code | Frozen outputs | Report |
|---|---|---|---|---|
| 1 | Data preparation: FD001 learning problem | `run_session1.py`, `data_loading.py`, `rul.py`, `splitting.py`, `scaling.py`, `windows.py`, `checks.py`, `diagnostics.py` | none in `artifacts/`; arrays in `data/processed/` (ignored) | `reports/session1_validation_report.md`, `session1_channel_diagnostics.csv` |
| 2 | Benchmark and experiment engine | `run_session2.py`, `experiment.py`, `evaluation.py`, `metrics.py`, `tracking.py`, `timing.py`, `environment.py`, `results.py`, `baselines.py`, `benchmark_config.py`, `benchmark_data.py` | results table and MLflow store (ignored) | none separate; described in the README and `session*` reports |
| 3 | Classical models and sensor intelligence | `run_session3.py`, `classical_models.py`, `tabular_features.py`, `tuning.py`, `sensor_ranking.py`, `session3_config.py`, `session3_outputs.py` | `artifacts/session3/` | `reports/session3_classical_ml_report.md`; figures 6–7 |
| 4 | Recurrent models (LSTM, GRU) | `run_session4.py`, `recurrent_models.py`, `recurrent_study.py`, `sequence_data.py`, `session4_config.py`, `session4_outputs.py` | `artifacts/session4/`; `checkpoints/session4/` (ignored) | `reports/session4_recurrent_report.md`; figures 8–9 |
| 5 | Convolutional models (CNN, TCN) | `run_session5.py`, `convolutional_models.py`, `convolutional_study.py`, `session5_config.py`, `session5_outputs.py` | `artifacts/session5/`; `checkpoints/session5/` (ignored) | `reports/session5_convolutional_report.md`; figures 10–12 |
| 6 | Transformer | `run_session6.py`, `transformer_models.py`, `transformer_study.py`, `session6_config.py`, `session6_outputs.py` | `artifacts/session6/`; `checkpoints/session6/` (ignored) | `reports/session6_transformer_report.md`; figures 13–16 |
| 7 | Sensor-budget × architecture study (174 conditions) | `run_session7.py`, `session7_plan.py`, `session7_models.py`, `session7_execution.py`, `session7_integrity.py`, `session7_canonical.py`, `session7_analysis.py`, `session7_outputs.py` | `artifacts/session7/`; records in `results/session7/` (ignored) | `reports/session7_main_experiment_report.md`; `reports/session7_followup/`; `reports/session7_incidents/`; figures 17–21 |
| 8 | FD001-to-FD003 generalisation, reliability and error analysis | `run_session8.py`, `session8_data.py`, `session8_guard.py`, `session8_inference.py`, `session8_sensitivity.py`, `session8_evaluate.py`, `session8_analysis.py`, `session8_evidence.py`, `session8_reporting.py`, `session8_report_text.py` | `artifacts/session8/`; `results/session8/` (ignored) | `reports/session8_research_report.md`; protocol, reproducibility, audit and integrity notes; figures 22–32; `notebooks/session8_error_analysis.ipynb` |

The Session 7 execution code reads the frozen selections and subsets of Sessions 3 to 6 (`src/session7_plan.py`),
through their manifests, and does not re-run those experiments. Session 8 imports Session 7 code to run inference.

## What each stage established

- **Stage 1.** The FD001 problem is built with an engine-level split and a training-only scaler. The RUL target is capped
  at 125 cycles. Constant sensors are removed.
- **Stage 2.** One evaluation and tracking layer, shared by every later model: the same metrics, the same timing
  protocol, the same MLflow experiment mechanism and the same results table. Two baselines were run.
- **Stage 3.** Classical models and two sensor rankings. Hyperparameters were chosen on validation data. The test set
  was used once, for the selected models. Frozen subsets for k = 14, 10, 7, 4 and 2 were produced.
- **Stages 4 to 6.** The three deep-learning families. Each passed a stability gate, then was selected on validation RMSE
  with a 1 % equivalence band. Each family's official-test rows were recorded after selection.
- **Stage 7.** The sensor-budget experiment. A reproducibility gate reproduced the six full-sensor models exactly, and
  174 conditions were run on FD001 validation. The result is the canonical execution of the frozen matrix.
- **Stage 8.** A zero-shot transfer test to FD003 with frozen models, a stage-wise error analysis, statistics,
  sensitivity checks, and an evidence seal. The execution is recorded as not canonical; see
  [provenance.md](provenance.md#why-session-8-remains-noncanonical).

## Why the historical file names still contain "session"

The file names are part of the scientific record in four ways:

1. **Hashes.** Manifests record the SHA-256 of configuration files (`config_sha256`) and of source modules
   (`report_source_hashes`, `derivation.source_hashes`), keyed by path. A renamed file has a different path, and the
   recorded hash is then no longer checked against the file the manifest names.
2. **Fingerprints.** The Session 7 code fingerprint is computed over the bytes of 23 named modules. Renaming one of them
   changes the fingerprint or makes it unreadable.
3. **Trusted reference.** `configs/session8_trusted_reference.json` names the source files and the output paths that
   the Session 8 review examined.
4. **Imports and runners.** The code imports these modules by name, and the runners are the implementation's
   command-line entry points.

Renaming any of them would change the record, not only its presentation. The approach taken is to keep the historical
names unchanged, and to provide concept-named public entry points (`src/experiments/`) and documentation that maps the
names to concepts, as above.

## Where the stage names are used on purpose

- In `artifacts/`, `configs/`, `reports/` and `results/`, names carry the stage in the path, because the manifests refer to
  those paths.
- In the test suite, names mirror the modules they test.
- In the MLflow experiment names (`cmapss_rul_session7`, `cmapss_rul_session8`), which are recorded in run metadata.

No file has been renamed in this edition.

## Reading the history

- The original repository's commit history records the stages in order: the Session 1 to 8 implementation commits, the
  Session 7 metadata and hardening commits, the Session 8 implementation, and the review records. See
  [provenance.md](provenance.md#historical-commits-and-their-roles).
- The stage reports are historical records. Where a report says "Session N", it refers to the stage in this table.

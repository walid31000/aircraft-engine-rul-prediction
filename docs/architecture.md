# Architecture

This document describes the repository as it is: what each part does, how data moves through it, and which
parts depend on material outside Git. It describes the code and folders that exist; it does not describe a
package design the code does not have.

## Contents

- [Layers](#layers)
- [Pipeline](#pipeline)
- [Module map](#module-map)
- [Data flow in detail](#data-flow-in-detail)
- [Configuration and paths](#configuration-and-paths)
- [Frozen artifacts and integrity mechanisms](#frozen-artifacts-and-integrity-mechanisms)
- [External local evidence](#external-local-evidence)
- [What the entry-point layer changes (and does not change)](#what-the-entry-point-layer-changes-and-does-not-change)

---

## Layers

| Layer | Location | Content | Changed by this edition? |
|---|---|---|---|
| Public entry points | `src/experiments/` | Six thin command-line wrappers and a shared forwarding helper | Added |
| Research implementation | `src/*.py` (`run_session*.py`, `session*_*.py`, and the shared modules) | Data handling, models, training, evaluation, sensor ranking, study runners, analysis, reporting | No (byte-identical) |
| Configuration | `configs/` | YAML study configurations; `session8_trusted_reference.json` (reviewed reference, read by code, never written by it) | No |
| Frozen experimental artifacts | `artifacts/session3/` to `artifacts/session8/` | Selections, rankings, subsets, study tables, manifests, the Session 8 evidence manifest | No |
| Reports and figures | `reports/` | Study reports, protocols, audit records, 32 figures; reader-facing indexes in `reports/research/` and `reports/figures/README.md` | Indexes added; existing files unchanged |
| Notebook | `notebooks/` | Session 8 error analysis (reads `artifacts/session8/` only) | No |
| Tests | `tests/` | Original tests (563 collected) and wrapper tests | Wrapper tests added |
| Documentation | `README.md`, `docs/` | This documentation set | Rewritten and added |
| Local evidence | `results/`, `mlruns/`, `checkpoints/`, `data/processed/` | Git-ignored; not in this edition | Not present in this edition |
| Raw data | `data/raw/` | NASA C-MAPSS files (local, excluded from publication); `NOTICE.md` (tracked) | Not published |

## Pipeline

```mermaid
flowchart LR
    RAW["NASA C-MAPSS raw files<br/>(local, not published)"] --> S1["Session 1 pipeline<br/>schema, RUL cap, engine split,<br/>scaler, windows"]
    S1 --> PROC[("data/processed/fd001<br/>(local, regenerated)")]
    PROC --> S2["Baselines and experiment engine"]
    PROC --> S3["Classical models<br/>and sensor rankings"]
    PROC --> S46["Deep models<br/>LSTM/GRU, CNN/TCN, Transformer"]
    S3 --> ART3[("artifacts/session3")]
    S46 --> ART46[("artifacts/session4..6")]
    ART3 --> S7["Sensor-budget study<br/>174 conditions, FD001 validation"]
    ART46 --> S7
    S7 --> ART7[("artifacts/session7<br/>+ canonical records (local)")]
    ART7 --> S8["FD001-to-FD003 transfer<br/>inference only, label reads logged"]
    S8 --> ART8[("artifacts/session8<br/>+ evidence (local)")]
    ART8 --> REP["Tables, figures, reports"]
```

Solid arrows show the order in which the studies were run. The Session 7 and Session 8 studies read frozen
outputs of the earlier studies; they do not retrain them.

## Module map

### Entry points (this edition)

| Command module | Calls | Purpose |
|---|---|---|
| `src/experiments/prepare_data.py` | `run_session1.main` | FD001 learning problem |
| `src/experiments/run_benchmark.py` | `run_session2.main` | Baselines through the experiment engine |
| `src/experiments/run_classical_models.py` | `run_session3.main(argv)` | Random forest, gradient boosting, rankings |
| `src/experiments/run_deep_learning.py` | `run_session4.main`, `run_session5.main` or `run_session6.main` | Study chosen by its first argument |
| `src/experiments/run_sensor_reduction.py` | `run_session7.main(argv)` | Sensor-budget study |
| `src/experiments/run_generalization.py` | `run_session8.main(argv)` | FD003 transfer and analysis |
| `src/experiments/_forward.py` | — | Passes arguments and restores `sys.argv`; no logic |
| `src/experiments/_policy.py` | — | Public-wrapper safety policy: stage classes, acknowledgment flags, option allow-list; no execution |

Each wrapper now applies the policy before forwarding: `--stage` is required for the two stage-based wrappers; mutating
stages need acknowledgment flags; unknown options, abbreviations and unknown stages are refused; the acknowledgment flags
are removed before forwarding. The historical `run_session*` modules are unchanged; their behaviour is the behaviour listed
in README section 18 under "Historical CLI behaviour".

### Implementation: data and features

| Module | Responsibility |
|---|---|
| `data_loading.py` | Reads the whitespace-separated raw files, validates 26 columns and schema |
| `rul.py` | RUL labels, piecewise-linear cap |
| `splitting.py` | Engine-level split of the training engines |
| `scaling.py` | Scaler fitted on training data; applied to other sets |
| `windows.py`, `sequence_data.py` | 30-cycle windows and sequence arrays |
| `tabular_features.py` | Six temporal features per sensor for classical models |
| `checks.py` | Sanity checks; the run stops on failure |
| `benchmark_data.py`, `benchmark_config.py` | Frozen benchmark data container; configuration loading; `PROJECT_ROOT` and `resolve_path` |

### Implementation: models and training

| Module | Responsibility |
|---|---|
| `classical_models.py` | Random forest and histogram gradient boosting |
| `recurrent_models.py` | LSTM and GRU regressors, device selection |
| `convolutional_models.py` | Plain CNN and TCN |
| `transformer_models.py` | Transformer regressor |
| `recurrent_study.py`, `convolutional_study.py`, `transformer_study.py` | Study logic for Sessions 4–6 (stability gate, candidate grids, selection) |
| `experiment.py`, `tracking.py`, `environment.py`, `timing.py` | Experiment engine, MLflow tracking, environment capture, latency timing |
| `tuning.py` | Grid search and selection with the declared tolerance |
| `baselines.py` | Mean and linear-regression baselines |

### Implementation: evaluation and sensor selection

| Module | Responsibility |
|---|---|
| `metrics.py` | RMSE, MAE, R2, NASA asymmetric score |
| `evaluation.py` | Model-agnostic evaluation; prediction digests |
| `results.py` | Append-only results table |
| `sensor_ranking.py` | Correlation and permutation rankings; subset construction |
| `diagnostics.py` | Session 1 figures and diagnostics |

### Implementation: study runners and analysis

| Module | Responsibility |
|---|---|
| `run_session1.py` … `run_session6.py`, `run_session7.py`, `run_session8.py` | Command-line study runners |
| `session3_config.py` … `session6_config.py`, `session3_outputs.py` … `session6_outputs.py` | Study configurations and output writers for Sessions 3–6 |
| `session7_plan.py` | Frozen sources, the 174-condition plan, sensor subsets |
| `session7_models.py` | Model construction for the sensor-budget study |
| `session7_execution.py` | Executor, code and execution fingerprints, atomic writes, record checks |
| `session7_integrity.py` | Run store, execution lock, git state, provenance fields |
| `session7_canonical.py` | Read-only canonical loader (pinned matrix, manifest and run checks) |
| `session7_analysis.py` | Statistics, degradation, Pareto front, random-control comparisons |
| `session7_outputs.py` | Session 7 figures and tables |
| `session8_data.py` | FD003 frames and hashes; the only module that reads the FD003 test labels |
| `session8_inference.py` | Loads canonical models and produces predictions |
| `session8_sensitivity.py` | RUL-cap and target sensitivity refits |
| `session8_evaluate.py` | Evaluation of the candidates on the three sets; architecture order and post hoc checks; table writers |
| `session8_analysis.py` | RUL-stage errors, per-engine aggregation, bootstrap intervals, paired families, worst engines, family agreement |
| `session8_evidence.py` | Evidence seal, trusted-reference checks, source checks |
| `session8_guard.py` | `ExecutionAuthorization`, output-location guards, reference lookup |
| `session8_reporting.py`, `session8_report_text.py` | Session 8 figures, tables and report text |

### Dependencies between the study modules

Import relationships verified in the source (examples; not exhaustive):

- `run_session8` imports `session7_execution`, `session7_integrity`, `session7_plan`, `evaluation`, and the
  `session8_*` modules.
- `session8_inference` imports `session7_canonical`, `session7_execution`, `session7_plan`, the four model modules
  and `session8_data`.
- `session8_data` imports `session7_plan` and `session8_guard`; it is the only module that reads FD003 labels.
- `session8_evidence` imports `session7_execution`, `session7_plan`, `session8_data`, `session8_guard`,
  `session8_evaluate` and `session8_inference`.
- `session7_execution` imports `experiment`, `metrics`, `session7_integrity`, `session7_models`, `session7_plan`,
  `tracking`.
- `session6_config` imports `session5_config`, which imports `convolutional_models` and `recurrent_models`.
- `session4_config` imports `recurrent_models`.

Modules named in fingerprints or hash lists (see below) are part of the frozen record. Their file names and bytes
must not change in this edition.

## Data flow in detail

1. **Raw files.** `data/raw/*.txt` (local). FD001 files feed training, validation and FD001 test windows; FD003
   files feed the Session 8 transfer study.
2. **Processed FD001 arrays.** Written by `run_session1` to `data/processed/fd001/` (git-ignored, regenerated).
   Their manifest is checked by later sessions.
3. **Models.** Classical and deep models are trained in Sessions 3–6. Selected definitions and their evaluation
   tables are written to `artifacts/session3..6/`. Checkpoints and detailed predictions go to the ignored folders.
4. **Sensor-budget study.** Session 7 reads the frozen selections and subsets from `artifacts/`, plans 174
   conditions, runs them into `results/session7/` (ignored), and writes frozen tables into `artifacts/session7/`
   when its gates pass.
5. **Transfer study.** Session 8 loads the 174 canonical models after the canonical check, runs inference on
   FD001 validation and FD003 windows, and reads FD003 test labels only under explicit authorization. Predictions
   and the label-access ledger go to `results/session8/` (ignored). Derived tables go to `artifacts/session8/`.
6. **Reports.** Figures go to `reports/figures/`; the Session 7 and Session 8 reports are written to `reports/`.

## Configuration and paths

- Every study is driven by a YAML file in `configs/`. Paths in these files are relative to the project root and
  resolved by `benchmark_config.resolve_path` (`PROJECT_ROOT` is the parent of `src/`).
- No absolute paths are used in code. The one literal `/Users/` string in the test suite is an assertion that
  none is present.
- The Session 8 configuration names the working directory, artifacts directory, figures directory, report and
  MLflow experiment name. `session8_guard.require_new_location` refuses any new execution whose outputs overlap a
  reviewed execution, as recorded in the trusted reference.
- Hashes of the configuration files are recorded in the manifests (for example `config_sha256` in
  `artifacts/session7/manifest.json`). Changing a configuration file therefore changes a recorded hash. This is
  why configuration files are not renamed in this edition.

## Frozen artifacts and integrity mechanisms

These mechanisms are described in full in [provenance.md](provenance.md). Briefly:

| Mechanism | Where | What it depends on |
|---|---|---|
| Canonical loader | `src/session7_canonical.py` | Manifest file hash, pinned matrix digest, clean-commit strings, record and run checks; reads `results/session7/` and `mlruns/` (ignored) |
| Code fingerprint | `src/session7_execution.py` (`code_fingerprint`) | Bytes of 23 named modules; historical value `6e0551ec…`, current value `450e976c…` |
| Source hashes in manifests | `artifacts/session7/manifest.json` (`report_source_hashes`), `artifacts/session8/manifest.json` (`derivation.source_hashes`) | Bytes of the named `src/` files at the time of derivation |
| Session 8 evidence seal | `artifacts/session8/evidence_manifest.json` | SHA-256 of 1,148 files in `results/session8/` (ignored) and of the MLflow runs |
| Trusted reference | `configs/session8_trusted_reference.json` | Hashes of the evidence and artifact manifests, of supporting files, and the reviewed source changes |
| Execution authorization | `src/session8_guard.py` | An explicit `ExecutionAuthorization` argument, passed to each function that reads labels, runs models, writes MLflow runs or registers evidence |
| Access ledger | `results/session8/fd003_test_access.json` (ignored) | Every FD003 label read |

These mechanisms are path-dependent, content-dependent, and in some cases dependent on the historical Git state.
Renaming or moving any file they name would change the result of a check, so this edition does not rename them.

## External local evidence

The following are needed to reproduce or re-check the Session 7 and Session 8 results but are not in this
repository:

- `results/session7/` (174 records, runs, predictions, model files)
- `results/session8/` (predictions, saved test records, refits, ledger)
- `mlruns/` (MLflow store: `mlflow.db` and artifacts)
- `checkpoints/` (Session 4–6 checkpoints)
- `data/processed/` (Session 1 arrays; regenerable)
- `results/benchmark_results.json` (earlier FD001 rows, read by Session 8)

See [reproducibility.md](reproducibility.md) for what each level of reproduction needs.

## What the entry-point layer changes (and does not change)

**Changes:**

- Adds `src/experiments/` with six public wrappers, a forwarding helper and the public-wrapper safety policy. The
  wrappers import the existing `main` functions and pass the remaining arguments on. They do not define model,
  metric, data or evaluation logic.
- Refuses, before any historical function is called: missing or unknown stages, unknown or abbreviated options,
  mutating or held-out-label stages without their acknowledgment flags, and execution stages without the historical
  `--authorize-execution` flag. `--help` is answered by the wrapper.
- The wrappers' import does not start any work; the wrapper tests check this.

**Does not change:**

- No module under `src/` is edited or renamed, and the historical CLIs keep their own defaults, exit codes, stage
  names and execution gates.
- No configuration, artifact, report, figure or notebook is changed.

**Consequence for the historical CLI.** Invoked directly (`python -m src.run_session7 ...`), `run_session7` still
defaults to `--stage all`, which trains, and `run_session8 --stage report` still rewrites tracked files before the
trusted-reference comparison. The public wrappers do not offer those defaults or that path without explicit
acknowledgment. Changing the historical CLI would change the implementation's behaviour and is left to the project owner.
Wrapper acknowledgment is not scientific authorization and does not bypass the historical checks.

# Aircraft Engine Remaining Useful Life Prediction Using Machine Learning and Deep Learning

Remaining Useful Life (RUL) prediction from multivariate sensor data of turbofan engines, using the NASA
C-MAPSS simulation data. The project compares classical and deep-learning models, studies how far the
sensor count can be reduced without losing accuracy, and tests whether models trained on one operating
and fault condition still work on a harder one.

Status: research complete and results frozen. This public edition is being prepared. 


---

## 1. Overview

| | |
|---|---|
| Task | Predict the cycles an engine has left before failure, from 30-cycle sensor windows |
| Data | NASA C-MAPSS turbofan simulation: FD001 (training and validation) and FD003 (evaluation only) |
| Models | Random forest, gradient boosting, LSTM, GRU, temporal convolutional network (TCN), Transformer |
| Central question | How far can the sensor count be reduced, and do the reduced models transfer to FD003? |
| Main evidence | 174 sensor-budget conditions on FD001 validation; zero-shot FD003 test of 11 frozen candidates |

## 2. Problem and motivation

A reliable RUL estimate lets maintenance be planned before failure, reducing unplanned breakdowns and
unnecessary part replacement. Engines carry many sensors, and each one adds weight, wiring and
monitoring cost. Two questions follow: can a model keep its accuracy with fewer sensors, and does a
model built for one operating and fault condition work on another?

Errors are not symmetric. A late prediction, where the engine is believed to have more life than it has,
is the more dangerous one. The study therefore reports the direction of errors as well as their size.

## 3. Research objectives

1. Establish baseline and deep-learning performance on FD001 with the 14 informative sensors.
2. Measure how error changes with sensor budgets of 14, 10, 7, 4 and 2, for two sensor rankings
   (correlation and permutation importance) and for random subsets.
3. Test zero-shot transfer from FD001 to the official FD003 test engines, and locate the failures
   (RUL stage, worst engines, error direction, input shift).
4. Report the statistical evidence together with its selection and correction caveats.

## 4. Dataset: NASA C-MAPSS

Each raw file is NASA's simulated run-to-failure data: 26 whitespace-separated columns (engine ID, cycle,
three operational settings, 21 sensors).

| Subset | Operating conditions | Fault modes | Engines (train / test) | Role in this project |
|---|---|---|---|---|
| FD001 | 1 | HPC degradation | 100 / 100 | Training, validation and model choice |
| FD003 | 1 | HPC and fan degradation | 100 / 100 | Zero-shot evaluation only; no model is trained on it |

Lifetimes: FD001 128 / 199 / 362 cycles (min / median / max); FD003 145 / 220 / 525.

FD001 training engines are split 80 / 20 by engine (seed 42) into training and validation. The official
test files give one truncated window per engine with its labelled RUL. The 14 sensors used are the 21
sensors minus seven constant or near-constant ones; the three operational settings are dropped because
FD001 has one operating condition (`configs/session1_fd001.yaml`). **The raw files are not included in
this repository**: see [docs/data.md](docs/data.md).

## 5. End-to-end pipeline

```
raw C-MAPSS text files
  -> schema check; RUL labels capped at 125 cycles
  -> engine-level split (training / validation); scaler fitted on training engines only
  -> 30-cycle windows (stride 1); 84 temporal features for the classical models
  -> training: classical models and deep models (deep models stop early on validation)
  -> evaluation: RMSE, MAE, R2, NASA asymmetric score, latency, model size
  -> sensor rankings (training or validation data) and frozen sensor subsets
  -> sensor-budget study: 174 conditions on FD001 validation
  -> FD003 zero-shot transfer with frozen models (inference only), error analysis
  -> statistics, figures and report
```

Module-level detail: [docs/architecture.md](docs/architecture.md). Method detail:
[docs/methodology.md](docs/methodology.md).

## 6. Model architectures

All six are implemented in `src/`. Parameter counts are those recorded in the frozen Session 7 and 8 outputs.

| Model | Family | Frozen configuration | Parameters or tree nodes |
|---|---|---|---|
| Random forest | classical | 100 trees, max depth 20, minimum leaf 10, max features 0.3 | 117,656 |
| Gradient boosting | classical | histogram boosting, 200 iterations, learning rate 0.03, max depth 6 | 12,196 |
| LSTM | recurrent | hidden size 32, 2 layers, window 30 | 14,625 |
| GRU | recurrent | hidden size 64, 1 layer, dropout 0.2, window 30 | 15,425 |
| TCN | convolutional | 32 channels, kernel 3, dilations 1-2-4-8, receptive field 61 | 23,617 |
| Transformer | attention | d_model 64, 4 heads, 2 layers, last-step pooling, sinusoidal positions | 68,097 |

Deep models: Adam (learning rate 0.001), batch 256, at most 60 epochs, early stopping with patience 8,
targets divided by 125, seed 42, CPU. Classical models use six temporal features per selected sensor.
Full definitions: [docs/methodology.md](docs/methodology.md#5-models-and-model-selection).

## 7. Sensor reduction methods

| Method | Definition | Labels used for the ranking |
|---|---|---|
| Correlation ranking | absolute Pearson correlation between each sensor's last-cycle value and capped RUL | training engines only |
| Permutation ranking | validation permutation importance of a fitted random forest, summed over each sensor's six features | validation engines, which are also used to report the result: **selection-contaminated** |
| Random control | five fixed random subsets per budget (seeds 101-105) | none |

Budgets are 14 (all sensors), 10, 7, 4 and 2. A ranked subset is the top-k of its ranking.

## 8. Experimental methodology

- **Sensor-budget study (FD001 validation, 174 conditions).** Six architectures, each with the full set,
  two rankings at four budgets and five random subsets at four budgets: 6 x 29 = 174. One training seed.
- **Generalisation study (FD003).** Eleven candidates, chosen from FD001 validation results, are applied
  to FD003 with frozen weights, the FD001 scaler and the FD001 sensor order. Nothing is retrained.
- **Declared before the relevant results.** The tolerance (5 % relative RMSE increase), the statistical
  families, the correction method, the bootstrap settings and the candidate list are in the configuration
  files. What a declaration can and cannot show is stated in [docs/methodology.md](docs/methodology.md)
  and [docs/research_history.md](docs/research_history.md).

## 9. Evaluation metrics

| Metric | Meaning |
|---|---|
| RMSE, MAE (cycles) | error size; RMSE is the primary accuracy measure |
| R2 | fraction of target variance explained |
| NASA asymmetric score | per window `exp(-d/13) - 1` if `d < 0` (early) and `exp(d/10) - 1` if `d >= 0` (late), with `d` = predicted - true. It is a sum, so compare only sets of equal size |
| RUL-stage errors | errors grouped by true RUL: near failure (0-50), intermediate (51-100), early life (101 and above) |
| Latency, model size, training time | single measurements on one laptop; coarse comparisons only |

## 10. Key results

Three evaluation sets are reported separately. They are not interchangeable: they differ in engines,
windows and selection history.

**A. FD001 validation (20 engines, 3,272 windows, 14 sensors).** Used for model choice, so these numbers
are descriptive. Source: `artifacts/session8/candidate_summary.csv`.

| Model | RMSE | MAE | R2 |
|---|---|---|---|
| Transformer | 12.32 | 8.32 | 0.911 |
| GRU | 12.44 | 9.04 | 0.910 |
| Gradient boosting | 12.79 | 9.27 | 0.905 |
| Random forest | 12.95 | 9.55 | 0.902 |
| LSTM | 12.99 | 9.65 | 0.902 |
| TCN | 14.64 | 11.18 | 0.875 |

**B. FD001 official test (100 engines, one window each).** These rows were recorded in earlier research
sessions and are quoted from the Session 8 report (section 4). The FD001 test arrays were not reopened
for the transfer study. They are included for context, not as new evidence.

| Model | RMSE |
|---|---|
| Random forest | 11.59 |
| Gradient boosting | 12.84 |
| Transformer | 12.91 |
| LSTM | 13.86 |
| GRU | 14.30 |
| TCN | 14.56 |

**C. FD003 official test (100 engines, one window each; zero-shot).** Frozen FD001-trained candidates.
Source: `artifacts/session8/candidate_summary.csv` and `master_results.csv`. The interval is the bootstrap 95 %
interval of RMSE over the 100 engines.

| Candidate | Sensors | FD001 val RMSE | FD003 test RMSE | 95 % interval | Test R2 |
|---|---|---|---|---|---|
| Random forest, full | 14 | 12.95 | 20.02 | 17.0-23.0 | 0.74 |
| Gradient boosting, full | 14 | 12.79 | 20.98 | 17.9-24.1 | 0.71 |
| Gradient boosting, random 10 (mean of 5 draws) | 10 | 13.40 | 21.42 | 18.7-24.0 | 0.69 |
| GRU, correlation 2 | 2 | 18.95 | 19.99 | 16.4-23.8 | 0.74 |
| GRU, permutation 2 (selection-contaminated) | 2 | 17.32 | 18.05 | 14.1-22.2 | 0.79 |
| TCN, permutation 7 (selection-contaminated) | 7 | 14.82 | 23.02 | 18.8-27.1 | 0.65 |
| LSTM, full | 14 | 12.99 | 23.41 | 18.9-27.8 | 0.64 |
| GRU, full | 14 | 12.44 | 27.52 | 23.0-31.9 | 0.51 |
| GRU, permutation 10 (selection-contaminated) | 10 | 12.56 | 29.59 | 24.7-34.2 | 0.43 |
| Transformer, full | 14 | 12.32 | 30.95 | 26.2-35.3 | 0.38 |
| TCN, full | 14 | 14.64 | 116.53 | 93.3-138.1 | -7.85 |

Note: on FD001 validation the Transformer (12.32) and GRU (12.44) differ by 0.96 %, inside the 1 % equivalence band
defined in the Session 6 report, so their order is not a reliable difference. The FD001 validation column and the FD003 test
column are different protocols. Their difference is not
a pure measure of generalisation gap.

## 11. Cross-domain generalisation

- Every full-sensor model has a higher error on FD003 test than on FD001 test. The ratio is 1.6-2.4
  for all models except the TCN, which is 8.0. The grouping of models in this ratio is *post hoc*.
- The TCN does not transfer: its FD003 predictions lie far above the cap.
- The FD001 validation ranking of the six architectures does not carry over to FD003 test (Spearman
  0.03). The FD001 official-test ranking does correlate with FD003 test (0.83), but the two terminal
  protocols are only partly comparable, and six models with one seed make these correlations uncertain.
- Input shift on FD003 is large for sensors 7 and 12 (exploratory, *post hoc*). For every architecture,
  subsets containing either sensor transfer worse than subsets without it. This is an association, not an
  intervention.

Figures: [figure 22](reports/figures/fig22_session8_fd001_vs_fd003.png),
[figure 32](reports/figures/fig32_session8_input_shift.png).

## 12. Statistical evidence

Paired Wilcoxon signed-rank tests on per-engine absolute error (FD003 test, 100 engines), Holm
correction within each declared family, alpha 0.05. Difference = first minus second; negative means the
first is better.

| Family | Comparison | Median difference | Adjusted p | Significant after correction |
|---|---|---|---|---|
| A: reduced vs own full | GRU permutation 2 vs GRU full | -2.17 | 0.0071 | yes |
| A | GRU permutation 10 vs GRU full | +0.56 | 0.61 | no |
| A | GRU correlation 2 vs GRU full | -0.68 | 0.40 | no |
| A | Gradient boosting random 10 vs gradient boosting full | +0.31 | 0.61 | no |
| A | TCN permutation 7 vs TCN full | -6.58 | 7.5e-09 | yes (the full TCN fails) |
| B: full vs Transformer | GRU full | -1.66 | 0.007 | yes |
| B | Gradient boosting, random forest, LSTM full | -1.5 to -3.4 | 0.001 or less | yes |
| B | TCN full | +8.40 | 7e-09 | yes (higher error) |

Family C (48 tests, ranked vs random mean on FD003 test): permutation 13 of 24 significantly lower and none
higher; correlation 5 lower and 12 higher. The 58 declared tests, corrected jointly, leave the
permutation-GRU result significant (adjusted p 0.041); the GRU-against-Transformer difference does not
survive that joint correction.

The FD001 validation comparisons in the sensor-budget study (Session 7 report, section 16) rest on 20
engines and one seed, and the permutation comparisons are selection-contaminated. They are not independent
confirmations.

Sources: `artifacts/session8/statistics.csv`, `artifacts/session8/posthoc_checks.csv`,
`artifacts/session7/statistics.csv`.

## 13. Important research findings

Stated as the reports state them. Each is conditional on the caveats in section 14.

1. **Accuracy generally falls as sensors are removed.** Error rose at each smaller budget in 17 of 18
   model-and-strategy sequences on FD001 validation.
2. **Informed ranking is not shown to beat random selection in general.** Permutation subsets beat the
   random mean in 24 of 24 FD001 validation pairs, but that ranking used the labels of the engines that
   score it. Correlation subsets beat the random mean in 2 of 24. No ranked-versus-random comparison was
   significant after correction on FD001 validation.
3. **Reduction within 5 % of full-set RMSE on FD001 validation** was reached at 10 sensors with random
   subsets for random forest, gradient boosting and TCN, and at 10 sensors with permutation ranking for
   random forest, gradient boosting and GRU (TCN at 7 sensors with permutation ranking). No correlation
   subset stayed within the tolerance.
4. **A two-sensor GRU transferred better than the full GRU, but this is not a general result.** Its
   permutation-ranked subset (sensors 9 and 11) had FD003 test RMSE 18.05, against 27.52 for the full GRU,
   and the difference survived correction within its family. The ranking is selection-contaminated. The gain
   is concentrated near failure (MAE 8.3 against 30.5 for the full GRU) and is slightly reversed in early
   life (11.6 against 10.2). The correlation-ranked two-sensor GRU (sensors 4 and 11) did not differ
   significantly from the full GRU. The result should not be read as showing that fewer sensors generalise.
5. **Architecture order is not stable across protocols.** The Transformer ranks first on FD001 validation
   and fifth of six on FD003 test. Random forest and gradient boosting rank first and second on FD003 test.
6. **The TCN fails on FD003,** and that failure dominates any average over the six architectures.
7. **On FD003 test, the full models' errors are mainly optimistic** (predicted life exceeds true life), and
   largest near failure for those models on that terminal sample.
8. **Efficiency.** On the measured laptop, GRU (3.1 ms) and gradient boosting (3.5 ms) were the fastest
   per 256-window batch among the full-sensor models, and the TCN the slowest (48.5 ms). These are single
   measurements and support only coarse statements.

Full discussion: [reports/session8_research_report.md](reports/session8_research_report.md), sections 5 to 12.

## 14. Scientific limitations

- **Simulated data.** FD001 and FD003 are simulations, each with one operating condition. Removing a model
  input does not show that a physical sensor can be removed from an aircraft.
- **One training seed** for every model. Differences of a few percent may be training variation.
- **Selection on the validation engines.** Architectures, hyperparameters, early stopping, the permutation
  ranking and the candidate choice all used FD001 validation results.
- **FD003 test has been seen.** Its labels were read for the transfer study. The access log records two
  label reads. It cannot serve again as untouched test data.
- **Candidates were chosen with the FD001 results known,** including the official-test rows in section 10B.
- **No per-engine fault labels** on FD003, so errors cannot be split by fault mode.
- **The scaler is part of the transferred model.** No domain adaptation was tried.
- **Latency** comes from one laptop and one run, without control of power or load.
- **Chronology is self-attested.** Access logs and hashes were produced by the same workflow and were not
  externally time-stamped.
- **The Session 8 execution is not canonical.** It was run from an uncommitted working tree. See
  [docs/provenance.md](docs/provenance.md).

## 15. Repository architecture

```
.
├── README.md                 this file
├── docs/                     methodology, architecture, experiments, reproducibility, provenance,
│                             research history, data
├── src/
│   ├── experiments/          public command-line entry points (thin forwarders; no model logic)
│   ├── *.py                  research implementation: data, models, evaluation, sensor ranking, studies
│   └── run_session*.py, session*_*.py
│                             historical file names, kept unchanged for provenance (docs/research_history.md)
├── configs/                  YAML configurations and the Session 8 trusted reference (JSON)
├── artifacts/                frozen tables, selections and manifests (folders session3 .. session8)
├── reports/
│   ├── research/             reader-facing indexes of the research
│   ├── figures/              32 research figures (index: reports/figures/README.md)
│   └── *.md                  study reports, protocol, reproducibility and audit records
├── notebooks/                Session 8 error-analysis notebook (reads artifacts/ only)
├── tests/                    unit, pipeline and wrapper tests
├── data/raw/                 NASA raw files are NOT included (see docs/data.md; NOTICE.md is kept)
├── requirements.txt          pinned dependencies
└── pytest.ini
```

Generated and local-only material (`results/`, `mlruns/`, `checkpoints/`, `data/processed/`) is not
published. Its role is described in [docs/reproducibility.md](docs/reproducibility.md).

## 16. Installation

Python 3.11 was used for all research runs.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`requirements.txt` pins the versions used: NumPy 2.4.6, pandas 3.1.0, scikit-learn 1.9.1, SciPy 1.17.1,
PyTorch 2.15.0 (CPU) and MLflow 3.18.0. The results were produced on macOS (arm64). Other platforms may
give different last-digit floating-point values.

## 17. Dataset preparation

1. Obtain the NASA C-MAPSS files from an official source ([docs/data.md](docs/data.md)).
2. Place the `train_*`, `test_*` and `RUL_*` files for FD001 and FD003, and `readme.txt`, in `data/raw/`.
3. Optionally check the FD003 files against the SHA-256 values in `configs/session8_evaluation.yaml`.
4. Build the FD001 learning problem. This command reads the official FD001 test labels and overwrites tracked
   Session 1 report and figure files, so run it in a copy of the project (see section 18):

```bash
python -m src.experiments.prepare_data --acknowledge-writes --acknowledge-held-out-labels
```

## 18. Command-line usage and safety notes

### Public wrappers and the historical CLI

The commands below are the **public wrappers** in `src/experiments/`. Each wrapper applies a safety policy
(`src/experiments/_policy.py`) and then forwards the remaining arguments to the **historical CLI** (`src.run_session*`),
which is unchanged. The public policy is an accident-prevention interlock for this interface; it is separate from
the historical behaviour, which is listed in the table below.

- Run commands from the project root. Add `--help` to any wrapper: it prints the wrapper's usage and returns. It
  never calls the historical CLI, so it trains nothing, reads no labels and writes nothing.
- A wrapper refuses an unknown option, an abbreviated option, an unknown stage, a missing `--stage`, or a missing
  acknowledgment flag. A refused command exits with status 2 and calls nothing.
- **Acknowledgment flags are not scientific authorization.** They say only that the caller accepts that the stage
  writes files, fits models or reads held-out labels. The wrapper removes them before forwarding. The historical
  CLI's own checks still apply: its `--authorize-execution` requirement, its git-state and output-folder checks, and
  its completeness gates. A wrapper flag cannot bypass them, and the wrapper forwards `--authorize-execution` so the
  historical check still sees it.

Acknowledgment flags:

| Flag | Meaning |
|---|---|
| `--acknowledge-writes` | the stage may create or overwrite files in the project |
| `--acknowledge-training` | the stage fits models or runs inference |
| `--acknowledge-held-out-labels` | the stage reads the official test labels, or a saved copy of them |

**Commands and what they need** (the flags are required; the options after them are forwarded unchanged):

| Public command | Stage class | Acknowledgments needed | Notes |
|---|---|---|---|
| `python -m src.experiments.prepare_data` | writing; held-out labels | `--acknowledge-writes --acknowledge-held-out-labels` | overwrites tracked Session 1 report and figures 1–5 |
| `python -m src.experiments.run_benchmark` | training; writing; held-out labels | `--acknowledge-training --acknowledge-writes --acknowledge-held-out-labels` | creates MLflow runs |
| `python -m src.experiments.run_classical_models` | training; writing; held-out labels | all three | overwrites `artifacts/session3/` |
| `python -m src.experiments.run_deep_learning <study>` | training; writing; held-out labels | all three, after the study name | `recurrent`, `convolutional`, `transformer`; overwrites that study's tracked artifacts |
| `python -m src.experiments.run_sensor_reduction --stage <stage>` | see below | see below | `--stage` is required; there is no default |
| `python -m src.experiments.run_generalization --stage <stage>` | see below | see below | `--stage` is required; there is no default |

**Session 7 stages** (`run_sensor_reduction`):

| Stage | Class | Acknowledgments |
|---|---|---|
| `validate` | read-only | none |
| `verify` | read-only | none |
| `plan` | writing (results folder, git-ignored) | `--acknowledge-writes` |
| `summarize` | writing (results folder, git-ignored) | `--acknowledge-writes` |
| `publish` | writing (a new empty folder given by `--output-dir`) | `--acknowledge-writes --output-dir DIR` |
| `run`, `resume` | training; writing | `--acknowledge-training --acknowledge-writes` |
| `report` | writing; **rewrites tracked report, figures and `artifacts/session7/`** | `--acknowledge-writes` |
| `all` | training; writing; **includes the report rewrite** | `--acknowledge-training --acknowledge-writes` |

**Session 8 stages** (`run_generalization`):

| Stage | Class | Acknowledgments | Original flag also required |
|---|---|---|---|
| `validate` | read-only (loads canonical evidence and FD003 features, no labels) | none | no |
| `verify` | reads the held-out label file (bytes hashed) | `--acknowledge-held-out-labels` | no |
| `derive` | writing; **rewrites `artifacts/session8/` tables**; reads saved labels | `--acknowledge-writes --acknowledge-held-out-labels` | no |
| `report` | writing; **rewrites figures 22–32, the report and the artifacts manifest**; reads saved labels | `--acknowledge-writes --acknowledge-held-out-labels` | no |
| `predict` | inference; writing evidence | `--acknowledge-training --acknowledge-writes` | `--authorize-execution` |
| `evaluate`, `sensitivity` | inference or refits; writing; held-out labels | all three | `--authorize-execution` |
| `register` | writing (evidence registration) | `--acknowledge-writes` | `--authorize-execution` |
| `all` | all of the above | all three | `--authorize-execution` |

**Examples.**

```bash
# read-only inspection
python -m src.experiments.run_sensor_reduction --stage validate
python -m src.experiments.run_sensor_reduction --stage verify
python -m src.experiments.run_generalization --stage validate

# held-out label read (the hashing of the FD003 label file's bytes)
python -m src.experiments.run_generalization --stage verify --acknowledge-held-out-labels

# writing and training commands: run them in a copy of the project (see below)
python -m src.experiments.run_sensor_reduction --stage publish --output-dir /path/to/new/empty/folder --acknowledge-writes
python -m src.experiments.run_deep_learning recurrent --acknowledge-training --acknowledge-writes --acknowledge-held-out-labels
```

Without any acknowledgment flag, only these are accepted: `run_sensor_reduction --stage validate` and
`--stage verify`, `run_generalization --stage validate`, and `--help` on any wrapper. Every other command writes,
trains, or reads held-out labels, and is refused unless its flags are given. `run_generalization --stage verify` is
accepted only with `--acknowledge-held-out-labels`, because it opens the FD003 label file.

**Safety notes.**

- **Do not present these as inspection commands.** `derive`, `report`, `plan`, `summarize`, `run`, `resume`, `all`,
  `prepare_data`, `run_benchmark`, `run_classical_models`, `run_deep_learning` and every Session 8 execution stage
  change files, train models, or read held-out labels. Run them only in a copy of the project, and only when the
  purpose is known.
- **Overwriting is not reversible without a snapshot.** `report` and `derive` rewrite the tracked Session 8 outputs,
  and `report` writes figures before comparing them with the trusted reference, so a failed comparison still leaves
  the files overwritten. The acknowledgment flag does not prevent this and does not make the operation scientifically
  safe. For an authorized rerun, write to a **new** output location and a **new** MLflow experiment, keep a recoverable
  snapshot of the existing outputs, and record the new run's provenance separately (see
  [docs/reproducibility.md](docs/reproducibility.md)).
- **The defaults of the historical CLI are not used by the wrappers.** `run_session7`'s default stage is `all`, which
  trains; the wrapper requires `--stage` and never applies that default.
- **Session 8 execution.** The completed Session 8 execution is refused by the historical code, and a new execution
  needs its own output locations. The Session 8 execution stages also require `--authorize-execution` from the
  historical CLI, which the wrapper forwards.
- **Guards are not security.** The wrapper and historical checks prevent accidents. Anyone who can run the code can
  also edit it.

**Historical CLI behaviour (unchanged).** Invoked directly, `python -m src.run_session8 --config ... --stage <stage>`
and the other `src.run_session*` commands have no wrapper policy. Their behaviour, including the `all` default of
`run_session7`, is the behaviour of the research implementation and is documented in the historical reports.

## 19. Reproducibility levels

A complete replay needs material that this repository does not publish. The four levels are described in
[docs/reproducibility.md](docs/reproducibility.md).

1. **Git-tracked files only.** Code, configurations, frozen tables, manifests, reports and figures can be
   read and their hashes checked. The tests that need no local data can run.
2. **Plus the NASA raw files.** Session 1 data preparation can be rebuilt and checked against its manifest.
3. **Plus the ignored checkpoints, results and MLflow store.** The canonical Session 7 check and the
   Session 8 evidence checks can run.
4. **Plus the original research execution history.** The commits that produced the Session 7 and 8 outputs
   are needed to verify their source states in Git. They exist in the original repository, not in this one.

Verification steps do not retrain. A new run creates new run identifiers and is a new study.

## 20. Reports, figures and notebooks

- **Reader-facing indexes:** [reports/research/](reports/research/), covering model development, sensor
  reduction, and generalisation and reliability.
- **Study reports:** `reports/session*_*.md`, including the
  [Session 8 research report](reports/session8_research_report.md) and the
  [Session 7 study report](reports/session7_main_experiment_report.md). Their file names keep the historical
  session labels.
- **Figures:** [reports/figures/README.md](reports/figures/README.md) indexes figures 1-32. Selected figures:
  - [Figure 17: RMSE against sensor count](reports/figures/fig17_session7_rmse_vs_sensor_count.png)
  - [Figure 18: RMSE against latency, Pareto front](reports/figures/fig18_session7_rmse_vs_latency_pareto.png)
  - [Figure 22: FD001 validation against FD003 test](reports/figures/fig22_session8_fd001_vs_fd003.png)
  - [Figure 23: RUL-stage errors, full against reduced](reports/figures/fig23_session8_rul_stage_full_vs_reduced.png)
  - [Figure 31: RUL-cap sensitivity](reports/figures/fig31_session8_rul_cap_sensitivity.png)
  - [Figure 32: input shift on FD003](reports/figures/fig32_session8_input_shift.png)
- **Notebook:** [notebooks/session8_error_analysis.ipynb](notebooks/session8_error_analysis.ipynb) checks the
  artifact hashes, then prints and plots the summary tables from `artifacts/session8/`. It needs `nbclient`,
  `nbformat` and `ipykernel`, which are not project dependencies.
- **Tables:** `artifacts/` (CSV and JSON), indexed in [docs/experiments.md](docs/experiments.md).

## 21. NASA dataset attribution

The C-MAPSS files are simulated data from the NASA Ames Prognostics Center of Excellence repository. Cite:

> A. Saxena and K. Goebel (2008). "Turbofan Engine Degradation Simulation Data Set", NASA Prognostics
> Data Repository, NASA Ames Research Center.

and the related paper: A. Saxena, K. Goebel, D. Simon and N. Eklund, "Damage Propagation Modeling for
Aircraft Engine Run-to-Failure Simulation", PHM 2008, Denver, CO. The NASA repository asks users to
acknowledge both the repository and the data donors, and states that the data are used at the user's risk.
The full notice is in [data/raw/NOTICE.md](data/raw/NOTICE.md).

## 22. Third-party materials, licence and authorship

- **NASA data files** are third-party material. They are not covered by this project's licence and are not
  included in the repository. Public availability does not by itself establish redistribution permission.
- **The PHM08 paper PDF** is third-party material. It is excluded from this edition. Redistribution
  permission has not been established. Read the paper from the source in
  [docs/data.md](docs/data.md).
- **Licence:** none has been chosen. Until the owner selects one, no licence is granted to the code,
  configurations, reports or figures.
- **Author:** Walid Megherbi.

## 23. Research provenance and references

- **Development history:** the commit IDs cited in the reports and manifests are from the earlier
  development repository.
- **This edition has a fresh Git history, so it does not contain these commits.** Verifying a historical
  source state requires the original repository. See [docs/provenance.md](docs/provenance.md).
- **Key references:** Saxena and Goebel (2008), the NASA dataset; Saxena et al. (2008), the PHM paper;
  Wilcoxon (1945), the signed-rank test; Holm (1979), the step-down correction.

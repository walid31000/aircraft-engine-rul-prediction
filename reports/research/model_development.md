# Model development

This index guides readers through how the six architectures were built, compared and frozen on FD001. It does not
repeat the study reports; it says what each one contains and where its evidence is. Numbers and caveats are in
[README section 10](../../README.md#10-key-results) and [docs/experiments.md](../../docs/experiments.md).

## Scope

- Data: FD001 only, 14 sensors, 30-cycle windows, RUL capped at 125 (`configs/session1_fd001.yaml`).
- Models: random forest and gradient boosting; LSTM and GRU; TCN; Transformer.
- Selection: validation RMSE only, with a 1 % equivalence band and the smallest-model rule (see
  [methodology.md, section 5](../../docs/methodology.md#5-models-and-model-selection)).
- Official test data: the FD001 test rows were recorded in these studies and are quoted for context only.

## Where to look

| Question | Read | Evidence |
|---|---|---|
| What data and windows does the study use? | `reports/session1_validation_report.md` | counts, split, window shapes, sanity-check results; `reports/session1_channel_diagnostics.csv`; figures 1–5 |
| How do classical models compare with each other? | `reports/session3_classical_ml_report.md` | `artifacts/session3/selected_models.json`, `artifacts/session3/manifest.json`; figures 6–7 |
| How do LSTM and GRU compare, and why was each chosen? | `reports/session4_recurrent_report.md` | `artifacts/session4/selected_lstm.json`, `selected_gru.json`; figures 8–9 |
| Does a convolutional network do better? | `reports/session5_convolutional_report.md` | `artifacts/session5/architecture_study.csv`, `selected_tcn.json`, `receptive_field.json`; figures 10–12 |
| How does the Transformer compare, and with which pooling? | `reports/session6_transformer_report.md` | `artifacts/session6/architecture_study.csv`, `pooling_study.json`, `selected_transformer.json`; figures 13–16 |
| What does a frozen architecture look like exactly? | `reports/session7_main_experiment_report.md`, section 3 | `artifacts/session7/experiment_plan.json` |

## Reading order

1. The data report (Session 1) for the problem definition.
2. The classical-model report (Session 3) for the baseline and the sensor rankings used later.
3. The three deep-learning reports (Sessions 4 to 6), in that order, which build on the same windows.
4. The sensor-budget report (Session 7, section 3) for the frozen definitions used in the studies that follow.

## Caveats to keep in mind

- All architecture choices used the FD001 validation engines. The validation RMSE of the selected models is therefore
  optimistic for unseen engines.
- Several candidates are within the 1 % band of each other. The Session 6 report notes that the Transformer (12.32) and
  GRU (12.44) gap is inside that band and should not be read as a difference from one seed.
- Each selected model is one training run with seed 42.

## Related

- [Sensor reduction](sensor_reduction.md)
- [Generalisation and reliability](generalization_and_reliability.md)
- [Figure index](../figures/README.md)

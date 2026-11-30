# Sensor reduction

This index covers the sensor-budget study: how error changes as the number of sensors falls from 14 to 10, 7, 4 and 2,
under two rankings and random controls. It points to the evidence and states its caveats. Results are in
[README section 13](../../README.md#13-important-research-findings) and [docs/experiments.md](../../docs/experiments.md).

## Scope

- Six architectures; sensor budgets 14, 10, 7, 4 and 2.
- Rankings: correlation (training data only) and permutation importance (validation data; selection-contaminated).
- Random controls: five subsets per budget (seeds 101 to 105).
- Design: 174 conditions, one training seed, evaluation on FD001 validation engines only.
- The Session 7 execution is the canonical execution of this matrix (see [provenance](../../docs/provenance.md)).

## Where to look

| Question | Read | Evidence |
|---|---|---|
| What were the frozen definitions and rankings? | `reports/session7_main_experiment_report.md`, sections 1–5 | `artifacts/session7/experiment_plan.json`; `artifacts/session3/sensor_ranking_*.csv`; `artifacts/session3/sensor_subsets_*.json` |
| Did the full-sensor models reproduce before the study? | same report, section 6 (reproducibility gate) | `artifacts/session7/reproducibility_gate.json` |
| How does error change with budget? | same report, sections 7–8 | `artifacts/session7/master_summary.csv`, `degradation.csv`; figures 17, 20 |
| Do correlation and permutation rankings differ? | same report, section 9 | `artifacts/session3/sensor_ranking_comparison.json` (agreement); figure 7 |
| Are ranked subsets better than random ones? | same report, section 10 | `artifacts/session7/ranked_vs_random.csv`, `random_controls.csv`; figure 19 |
| Which architectures are robust to reduction? | same report, section 12 | `artifacts/session7/robustness.csv`; figure 20 |
| What are the trade-offs with latency and size? | same report, sections 13–14 | `artifacts/session7/pareto.json`; figure 18 |
| Which differences survive correction? | same report, section 15 | `artifacts/session7/statistics.csv` |
| Where is the interpretation and its limits? | same report, sections 16–17 | — |

## Key points (as the report states them)

- Error was higher at smaller budgets overall (17 of 18 sequences rose at every step).
- Within the 5 % tolerance, random subsets stayed within it at 10 sensors for random forest, gradient boosting and TCN.
- Correlation subsets stayed within the tolerance for no model.
- No ranked-versus-random comparison on FD001 validation was significant after correction.

## Caveats to keep in mind

- **Selection contamination.** The permutation ranking was computed from the validation labels of the engines on which its
  subsets are scored. Its comparisons with random subsets describe the validation set only and do not show that permutation
  selection generalises.
- **Non-equivalence.** A non-significant comparison with the full set is not evidence that the reduced set is equivalent.
- **Latency** is a single measurement on one laptop. Within-model differences between sensor subsets are not interpretable.
- **Gradient boosting** results can move by a few hundredths of RMSE under last-bit changes in the features (Session 7 report,
  section 6).

## Related

- [Model development](model_development.md)
- [Generalisation and reliability](generalization_and_reliability.md)
- [Figure index](../figures/README.md)

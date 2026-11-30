# Generalisation and reliability

This index covers the FD001-to-FD003 transfer study, the error analysis, the statistics and the sensitivity checks. These
are the Session 8 results. The study is not canonical; its evidence class and its label-access history are stated in the
sources and in [provenance](../../docs/provenance.md).

## Scope

- Eleven frozen candidates (six full-sensor models, five reduced), chosen from FD001 validation results.
- Zero-shot transfer to FD003: frozen weights, the FD001 scaler and sensor order, no retraining.
- Primary evidence: FD003 official test (100 engines, one window each). Secondary: FD003 training trajectories.
- Analyses: RUL-stage errors, worst engines, error direction, sensitivity to the RUL cap and evaluation target, and
  statistics with Holm correction.

## Where to look

| Question | Read | Evidence |
|---|---|---|
| What is the protocol and what was declared before the results? | `reports/session8_evaluation_protocol.md`; `configs/session8_evaluation.yaml` | — |
| How do the candidates transfer to FD003? | `reports/session8_research_report.md`, section 5 | `artifacts/session8/candidate_summary.csv`, `master_results.csv`, `generalization_gap.csv`, `architecture_order.csv`; figure 22 |
| Where do the models fail by RUL stage? | same report, section 6 | `artifacts/session8/stage_metrics.csv`, `stage_full_vs_reduced.csv`, `stage_counts_fd003_test.csv`; figures 23–24 |
| Which engines are the worst, and in which direction are errors? | same report, sections 7–8 | `artifacts/session8/worst_engines.csv`, `asymmetry.csv`, `per_engine_candidates.csv`; figures 25–29 |
| Does the RUL cap or the evaluation target change the conclusions? | same report, section 9 | `artifacts/session8/sensitivity_cap.csv`, `sensitivity_target.csv`, `sensitivity_ranking.csv`; figure 31 |
| Which differences survive correction? | same report, section 10 | `artifacts/session8/statistics.csv`, `posthoc_checks.csv` |
| What are the efficiency trade-offs? | same report, section 11 | `artifacts/session8/master_results.csv`; figure 30 |
| What are the conclusions and their limits? | same report, sections 12–13 | — |
| Is the evidence sealed, and what does the seal show? | `reports/session8_reproducibility.md`; `reports/session8_integrity_review_note.md` | `artifacts/session8/evidence_manifest.json`, `manifest.json`; `configs/session8_trusted_reference.json` |
| Distribution shift between FD001 and FD003 | same report, section 5 | `artifacts/session8/input_shift.csv`, `exploratory_sensor_exposure.csv`; figure 32 |
| Notebook view of the tables | `notebooks/session8_error_analysis.ipynb` | reads `artifacts/session8/` only |

## Key points (as the report states them)

- Every full-sensor model has a higher FD003 test error than FD001 test error. The ratio is 1.6 to 2.4, and 8.0 for the TCN.
- The TCN does not transfer (FD003 test RMSE 116.5; R2 -7.85).
- The two-sensor permutation GRU had FD003 test RMSE 18.05 against 27.52 for the full GRU, and its difference survived correction
  within its family. The ranking is selection-contaminated, and the advantage is concentrated near failure.
- The Transformer ranks first on FD001 validation and fifth of six on FD003 test.

## Caveats to keep in mind

- **FD003 test has been read.** The access log records two label reads. It cannot serve again as untouched data.
- **Selection.** Candidates and the permutation ranking used FD001 validation results.
- **Different protocols.** FD001 validation and FD003 test are not the same protocol; their difference is not a pure
  generalisation gap.
- **Statistics** use per-engine absolute error, not RMSE. The report's "post hoc" checks were added after the first results.
- **Chronology is self-attested.** Access logs and hashes come from the same workflow.

## Related

- [Model development](model_development.md)
- [Sensor reduction](sensor_reduction.md)
- [Figure index](../figures/README.md)

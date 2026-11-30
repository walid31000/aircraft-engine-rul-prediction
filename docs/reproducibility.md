# Reproducibility

This document states what can be checked from this repository alone, what needs more material, and what
cannot be reproduced here at all. It separates **verification** (reading saved results and checking them
against their recorded hashes) from **re-execution** (training or inference again). The research results are
completed, historical experiments. Re-execution produces a new study with new identifiers, not a replay.

## Contents

- [The four levels](#the-four-levels)
- [Environment](#environment)
- [Which checks are read-only](#which-checks-are-read-only)
- [Restoring local evidence](#restoring-local-evidence)
- [Running the tests](#running-the-tests)
- [Numerical reproducibility](#numerical-reproducibility)
- [Known gaps](#known-gaps)

---

## The four levels

### Level 1: Git-tracked files only

**Available:**

- Source code under `src/` and the public entry points under `src/experiments/`.
- Configurations under `configs/`, including the Session 8 trusted reference.
- Frozen artifacts under `artifacts/`: selections, sensor subsets, study tables, the Session 7 manifest and
  experiment plan, the Session 8 manifests and evidence manifest.
- Reports, protocols, audit records and 32 figures under `reports/`.
- The Session 8 notebook, which checks the artifact hashes and prints the summary tables.
- The test suite (563 tests collected in the original repository; collection needs no data).

**Checkable at this level:**

- Hashes of tracked files against their manifests, for example the Session 8 report hash and the artifact hashes that
  the notebook checks.
- That the source files listed in the Session 7 `report_source_hashes` match the `0b7d0b3` blobs in the original
  repository (requires that repository's history, see level 4).
- Figure and table contents, as published.

**Not available:** any re-execution, the canonical check, the Session 8 evidence check, the FD001 or FD003 numbers
recomputed from raw data.

### Level 2: Plus the NASA raw files

**Adds:** the Session 1 pipeline can be rebuilt from `data/raw/`.

- `python -m src.experiments.prepare_data --acknowledge-writes --acknowledge-held-out-labels` writes `data/processed/fd001/`
  again (windows, split, scaler, manifest). It also overwrites the tracked Session 1 report and figures 1–5, so run it in a copy.
- The Session 1 manifest records hashes of the output arrays. A rebuilt copy should match them. This was not
  checked in this edition.
- The FD003 files can be checked against the SHA-256 values in `configs/session8_evaluation.yaml`.

**Still not available:** any canonical or Session 8 evidence check. Those need level 3.

### Level 3: Plus ignored checkpoints, results and MLflow

**Adds:** the evidence needed for the read-only checks of the Session 7 canonical loader and the Session 8 evidence:

| Material | Path | Needed for |
|---|---|---|
| Canonical condition records and runs | `results/session7/` | the canonical loader (`canonical_runs`) |
| MLflow store | `mlruns/` | run identities, tags and parameters checked by the canonical loader |
| Session 8 predictions, ledger, refits | `results/session8/` | the Session 8 evidence seal and the verification stage |
| Session 4–6 checkpoints | `checkpoints/` | checkpoint hashes in the manifests |
| Earlier FD001 rows | `results/benchmark_results.json` | read by Session 8 |

**Checkable at this level** (where the check is read-only; see the table below): the canonical loader's checks of the
174 records and runs, and the Session 8 verification of the sealed files and the trusted reference.

**Still not available:** an independent recomputation of the Session 7 source fingerprint for the historical code
(needs level 4). A fresh clone with these folders restored still cannot run the Session 7 execution stages: git state
must be known and clean.

### Level 4: Plus the original research execution history

**Adds:** the commits that produced the outputs.

- `0b7d0b3e334d8a3453f56bc841159f373a50872c`: the Session 7 canonical execution commit. Its blobs reproduce the
  23 `report_source_hashes` and the historical code fingerprint `6e0551ec…`.
- `541684594d641e82a191957c97d303a11e9afbb9` (`5416845`) and the other commits in
  [provenance.md](provenance.md#historical-commits-and-their-roles).

These are available in the **original** repository, not in this edition, which has a fresh history. A reviewer who
wants to verify a historical source state checks out the commit in the original repository, which must be used
read-only.

## Environment

- Python 3.11 (3.11.15 was used). Create a virtual environment in the project root and install `requirements.txt`.
- Results were produced on macOS 26.x, arm64, Apple M3, CPU. The manifests record the library versions used.
- The notebook additionally needs `nbclient`, `nbformat` and `ipykernel`, which are not project dependencies.
- `requirements.txt` pins many packages that the research code does not import (for example web frameworks).
  Separating runtime and development requirements is a possible later task and has not been done.

## Which checks are read-only

The table gives each stage or check and whether it writes. The source is the code or the Session 8 reproducibility note
(`reports/session8_reproducibility.md`, "Commands").

The table describes the **historical CLI** (`python -m src.run_session8 ...`, `python -m src.run_session7 ...`). The
public wrappers accept only the stages and acknowledgment flags listed in README section 18, and they refuse the
others. Wrapper acknowledgment is not scientific authorization and does not bypass the historical checks.

| Command | Reads | Writes | Safe to run in a copy with evidence present? |
|---|---|---|---|
| `run_session8 --stage validate` | canonical evidence, FD003 input features (no labels) | nothing (per its code) | yes, when evidence is present |
| `run_session8 --stage verify` | sealed evidence, the trusted reference, the FD003 label file's bytes (hashed, not parsed) | nothing | yes, with the note on the label file |
| `run_session8 --stage derive` | saved predictions | **rewrites `artifacts/session8/` tables** | **no**, unless the purpose is to check that the tables re-derive byte for byte |
| `run_session8 --stage report` | predictions, artifacts | **rewrites figures 22–32, the report and the artifacts manifest** | **no** |
| `run_session8` execution stages | FD003 labels, models | new evidence, MLflow runs | **no**: they require `--authorize-execution`, and the completed execution is refused |
| `run_session7 --stage validate` | frozen sources, FD001 training and validation arrays (never the test file) | nothing | yes |
| `run_session7 --stage verify` | stored records | nothing (its code says "read-only inspection") | yes, when evidence is present |
| `run_session7 --stage plan` | frozen sources | plan file in `results/session7/` (ignored) | only in a copy |
| `run_session7 --stage summarize` | records | tables in `results/session7/` (ignored) | only in a copy |
| `run_session7 --stage publish --output-dir DIR` | records | a new folder `DIR` (must be empty and separate) | yes, into a new folder outside the project |
| `run_session7 --stage report`, `all`, `run`, `resume` | records, models | frozen tables and the report when gates pass; trains for `run`, `resume`, `all` | **no** |

Checks are not a security boundary. They prevent accidents in ordinary use.

## Restoring local evidence

1. Restore the four ignored folders and the file from a copy made outside this project, not from the same disk.
   The Session 8 notes say the backup made after Session 7 was kept on the same disk, so it does not protect against
   disk loss (`reports/session7_followup/session8_handoff.md`).
2. Restore `data/processed/` by rerunning `prepare_data` in a copy (with its two acknowledgment flags), then check its
   manifest, or restore a backup.
3. Do not run any command in section "Which checks are read-only" that writes, against the only copy of the evidence.
   Work in a copy: `cp -R` the project to a new folder, then restore evidence there.
4. For a read-only check of the canonical state, use the copy.

Evidence that has been restored must match the recorded hashes exactly. A mismatch is a finding, and must be reported
rather than corrected by editing manifests.

## Running the tests

```bash
python -m pytest -p no:cacheprovider
```

- Use `-p no:cacheprovider` so that no `.pytest_cache` is written. Set `PYTHONDONTWRITEBYTECODE=1` to avoid
  `__pycache__` folders.
- Several tests skip when `data/processed/fd001/` or `results/session7/conditions` is absent. Skips are expected in a
  fresh clone and are not failures. The skip conditions are in the test files.
- The wrapper tests in `tests/test_experiment_wrappers.py` use recorders in place of the implementation functions, so they
  train nothing and read no evidence. One of them inspects module source for file-writing calls.
- Running the full suite in the working project may write local files through some tests that use temporary
  directories; run it in a copy if the evidence must not be touched.

Command-line help is safe to run for every public entry point:

```bash
python -m src.experiments.run_generalization --help
```

## Numerical reproducibility

- **Platform.** The reference platform is macOS arm64, CPU. The Session 7 gate found that different floating-point
  orders in feature construction could change the last bits of gradient-boosting results, and the Session 7 report
  records a 4.4e-16 feature difference causing the first gate failure. Results can therefore move at the level of a few
  hundredths of RMSE for gradient boosting.
- **Deep models.** The reference was CPU. The Session 6 report notes that MPS and CUDA kernels are not guaranteed to be
  bit-reproducible.
- **Exact prediction identity.** The Session 7 gate requires exact predictions for the six full-sensor models. This is a
  strict check. A different platform may fail it without any scientific change.

## Known gaps

- **Fresh history.** This edition's history does not contain the historical commits. See [provenance.md](provenance.md).
- **Ignored evidence** is not in this edition. A fresh clone cannot run the canonical check or the Session 8 verification.
- **The Session 7 current fingerprint** does not match the canonical record, by design of the later hardening. It is
  documented, not repaired.
- **The Session 8 execution** is not canonical and its label reads are logged. It cannot be repeated on the same test
  engines as untouched data.
- **Raw data** is not published. Obtain it from the sources in [data.md](data.md).
- **Latency and training time** are single measurements and depend on hardware and load.
- **Environment.** Only one platform was used for the research. Other platforms are untested.

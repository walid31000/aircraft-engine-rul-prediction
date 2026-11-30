# Provenance

This document records where the research came from, which evidence is public, which evidence is local,
and what each kind of verification needs. It does not change any historical record. Every statement
below was checked against the original repository's history, the frozen manifests or the review records.

- Earlier development repository: not linked from this edition.
- Original repository state at preparation of this edition: `5795ddc1fb1acfb79827e0f6b120696374ab938d`
  (the local tracking reference `origin/main` pointed to this commit at the last fetch; it was not re-fetched
  for this document).

## Contents

- [Historical commits and their roles](#historical-commits-and-their-roles)
- [Why the fingerprints differ](#why-the-fingerprints-differ)
- [Why Session 7 is canonical](#why-session-7-is-canonical)
- [Why Session 8 remains noncanonical](#why-session-8-remains-noncanonical)
- [What is public and what is local](#what-is-public-and-what-is-local)
- [What the original repository makes verifiable](#what-the-original-repository-makes-verifiable)
- [What this edition does and does not contain](#what-this-edition-does-and-does-not-contain)
- [Publication decisions still open](#publication-decisions-still-open)

---

## Historical commits and their roles

Full identifiers are from the original repository. Messages are as recorded by Git.

| Commit | Message (abridged) | Role in the record |
|---|---|---|
| `0b7d0b3e334d8a3453f56bc841159f373a50872c` | Implement Session 7 sensor budget and architecture study | **Canonical execution commit.** The 174-condition matrix was executed from this clean tree (`git_dirty: false`). It is pinned in `src/session7_canonical.py` and recorded in `artifacts/session7/manifest.json`. |
| `21ec708` | Record canonical Session 7 run metadata | Metadata commit that recorded the Session 7 run files. |
| `c6337d1` | fix(session7): harden provenance checks and document audit limitations | Integrity hardening after the Session 7 execution. It changed `run_session7.py`, `session7_execution.py`, `session7_integrity.py` and `session7_outputs.py`, and it expanded the code-fingerprint module list. |
| `541684594d641e82a191957c97d303a11e9afbb9` (`5416845`) | fix(session7): pin the canonical matrix and correct two addendum errors | Pinned the canonical matrix. The Session 8 derivation recorded this commit as its source state, with `git_dirty: true`. |
| `a3442b4e414eeee2e80e2b6a1d0fd1a267e1b59a` | Implement Session 8 FD003 generalisation and error analysis | Contains the Session 8 implementation, configuration, artifacts and report. According to the review note, all 51 reviewed files are byte-identical to the reviewed fingerprints in this commit. |
| `d9aee88dcd9eea2e2e6605d505c67ccf5c1e3305` | Record the Session 8 review decision and reviewed commit | Changes one file, `reports/session8_integrity_review_note.md`, to record the focused review and the commit of the reviewed files. It does not change evidence. |
| `5795ddc1fb1acfb79827e0f6b120696374ab938d` | Add third-party data notice for the NASA C-MAPSS files | Adds `data/raw/NOTICE.md`. The last commit before this edition was prepared. |

The commit `5416845` appears in the Session 8 derivation record as a dirty-tree state. Its full identifier
was resolved from the original repository for this document.

## Why the fingerprints differ

The Session 7 manifest records `current_code_fingerprint = 6e0551ece05d85c9…`, which is the fingerprint of the
code **at `0b7d0b3`**. The repository's current code gives a different value, `450e976c416bc08b…`.

Checked by recomputing the fingerprint from Git blobs:

- The fingerprint at `0b7d0b3` is computed over **17 modules**: `benchmark_config`, `benchmark_data`,
  `sequence_data`, `classical_models`, `convolutional_models`, `evaluation`, `experiment`, `metrics`,
  `recurrent_models`, `results`, `session7_execution`, `session7_models`, `session7_plan`, `tabular_features`,
  `timing`, `tracking` and `transformer_models`. Computed over the `0b7d0b3` blobs, it gives `6e0551ec…`, which is
  the value in the manifest.
- The current code computes it over **23 modules**. Commit `c6337d1` added `checks`, `data_loading`, `rul`,
  `scaling`, `splitting` and `windows`. The current value is `450e976c…`.

The 23 `report_source_hashes` in the Session 7 manifest match the `0b7d0b3` blobs exactly. Four of those files
(`run_session7.py`, `session7_execution.py`, `session7_integrity.py`, `session7_outputs.py`) were changed by
`c6337d1` and therefore differ in the working tree. The change is disclosed in
`reports/session7_followup/session8_handoff.md` (section "What the hardening changed in the code"), which states
that "the code fingerprint and the commit differ from those in the canonical records".

**Consequence.** The manifest's field `source_matches_current: true` is correct for the code at `0b7d0b3`. It does
not describe the current source. Nothing in this edition repairs the difference, and no frozen manifest or
fingerprint has been rewritten. The current code refuses to write into the Session 7 working folder, as intended.

## Why Session 7 is canonical

Session 7 meets the conditions that the code checks in `src/session7_canonical.py`:

- The manifest records the clean commit `0b7d0b3…`, `git_dirty: false`, 174 planned and 174 completed conditions,
  and no failed or missing conditions.
- The experiment plan is the frozen 174-condition matrix (matrix digest `782b3d1d…`), and the plan file and the
  manifest are the published ones (manifest SHA-256 `000a7ac8…`).
- Each stored record has its own file hashes, and each MLflow run carries the clean-commit tags.
- Every full-sensor model reproduced its canonical predictions exactly before the reduced matrix began (the
  reproducibility gate, `artifacts/session7/reproducibility_gate.json`).

The canonical loader checks these against the pinned constants. It does not run `git`: it compares the strings
recorded in the manifest. This means the check does not need the commit to exist locally, but a human who wants
to confirm that the commit's source produced the records needs the original repository's history (see
[below](#what-the-original-repository-makes-verifiable)).

The Session 7 report states that all results are validation results and that no official-test evaluation was
performed (`reports/session7_main_experiment_report.md`, "Read first").

## Why Session 8 remains noncanonical

Session 8 is classed as **not canonical** by the code and by the reviewed reference
(`configs/session8_trusted_reference.json`: `"canonical": false`, `"evidence_class": "not canonical: the source
state of some evidence was not recorded"`). The reasons recorded in the sources are:

1. **Dirty source state.** The derivation records `git_dirty: true` at commit `5416845`. The reviewed files were
   committed later, in `a3442b4`, so the commit describes the reviewed files but not the state that produced the
   predictions.
2. **Recorded source state is incomplete.** The evidence manifest states that the source files "cannot show what
   the source files were when the evidence was produced, which was not recorded for predictions"
   (`artifacts/session8/evidence_manifest.json`, field `note`). The code's evidence class gives the same reason:
   "the source state of some evidence was not recorded".
3. **Sources changed after derivation.** Five source files differ from their derivation hashes. The trusted
   reference lists the changes with their current hashes (six entries, including `session8_guard.py`). The current
   hashes match the reference (checked in this edition).
4. **Sealing was after execution.** The evidence manifest was sealed on 2026-11-26 at 19:30 UTC, after execution,
   and the review note says so. The seal shows that the evidence is unchanged since then, not what it was before.
5. **Chronology is self-attested.** Access logs and hashes were produced by the same workflow, and nothing was
   externally time-stamped.

The Session 8 execution is therefore presented as a completed, reviewed analysis of frozen predictions, with its
evidence class stated plainly. It is not presented as a new or canonical experiment.

## What is public and what is local

**Public in the original repository** (Git-tracked; the local tracking reference shows them on `origin/main`):

- All source code, configurations (including the trusted reference), `artifacts/` (frozen tables, manifests,
  selections), `reports/` (study reports, figures, audit records), notebook, tests and the NOTICE file.

**Local only (git-ignored in the original; not in this edition):**

| Path | Content | Why it matters |
|---|---|---|
| `results/session7/` | 174 condition records, predictions, model files | The canonical records; `canonical_runs` reads them |
| `results/session8/` | Predictions, per-engine tables, saved test records, refits, label-access ledger | The Session 8 primary evidence; sealed by `evidence_manifest.json` |
| `mlruns/` | MLflow store with the Session 7 and Session 8 runs | Run identities and tags used by the canonical loader |
| `checkpoints/` | Session 4 to 6 selected checkpoints | Checkpoint hashes listed in the manifests |
| `data/processed/` | Session 1 arrays, scaler and manifest | Inputs for Sessions 2 to 8 |
| `results/benchmark_results.json` | Earlier FD001 rows | Read-only reference for Session 8 |

The Session 8 reproducibility note records that the evidence backup made after Session 7 was kept on the same
disk as the project, so it does not protect against disk loss (`reports/session7_followup/session8_handoff.md`).
The review note records that the Git-ignored evidence has no off-device backup.

## What the original repository makes verifiable

With the original repository and its history, a reviewer can:

- Confirm that the Session 7 source fingerprint `6e0551ec…` and the 23 `report_source_hashes` equal the
  `0b7d0b3` blobs (this check was made for this edition).
- Confirm that the Session 8 trusted-reference hashes and the source hashes of the reviewed files match the
  committed blobs.
- Read the commit messages and diffs for the hardening (`c6337d1`) and the matrix pin (`5416845`).

With the original repository **and** the ignored local evidence, a reviewer can run the read-only checks of the
canonical loader and of the Session 8 verifier, in that original location (see
[reproducibility.md](reproducibility.md), level 3 and 4). These checks must be run only where they are
demonstrably non-mutating (section 4 of the Phase B2 brief; see the reproducibility document for the exact
caveats).

## What this edition does and does not contain

This edition has a **fresh, independent Git history** (not yet created; the owner decides when). Therefore:

- It does **not** contain the commits listed above. Commit identifiers cited in its documents refer to the original
  repository.
- It must not be presented as independently verifiable from its own history. Any claim that a historical source
  state produced a result must cite the original repository and the commit.
- Commit identifiers are cited as external references, not as objects of this repository.

No Git bundle has been generated, and none should be included unless the owner decides otherwise.

## Publication decisions still open

- Whether the public edition keeps the original repository as a permanent public reference (recommended).
- Whether a fork is used instead of a fresh history (this would keep the commits, but it keeps the original
  owner's history and attribution in the new repository).
- The project licence (see [README section 22](../README.md#22-third-party-materials-licence-and-authorship)).
- The redistribution status of the NASA files and the PHM08 paper (see [data.md](data.md)).

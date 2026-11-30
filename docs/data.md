# Data

This project uses the NASA C-MAPSS turbofan simulation data. The raw files are **not** included in this
repository. This document says which files are needed, where to get them from official sources, where to
put them, how to check them, and why they are excluded from publication.

## Required files

Only two of the four C-MAPSS subsets are used.

| Subset | Used for | Files needed in `data/raw/` |
|---|---|---|
| FD001 | Training, validation and selection (Sessions 1–7; FD001 official test as context) | `train_FD001.txt`, `test_FD001.txt`, `RUL_FD001.txt` |
| FD003 | Zero-shot transfer evaluation only (Session 8) | `train_FD003.txt`, `test_FD003.txt`, `RUL_FD003.txt` |
| Documentation | NASA's readme for the dataset | `readme.txt` (recommended) |

FD002 and FD004 are not read by any code in the repository. Their files are present in the working copy that was
used for this preparation, but they are not needed to reproduce any result, and this edition does not depend on them.
They may be omitted.

`data/raw/NOTICE.md` is the project's attribution notice for these files. It is part of the repository and must stay.

## Official sources

- NASA Prognostics Center of Excellence, Prognostics Data Repository (the page the NASA notice cites):
  <https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/>
- data.gov catalogue entry, "CMAPSS Jet Engine Simulated Data":
  <https://catalog.data.gov/dataset/cmapss-jet-engine-simulated-data>
- NASA open-data entry used in the reproducibility note: <https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data>

The files in this working copy were not compared byte for byte with a download from these sources
(`data/raw/NOTICE.md`). Any reader who downloads them should check the hashes below before use.

## Expected local layout

```
data/raw/
├── NOTICE.md                  attribution notice (tracked in the repository)
├── readme.txt                 NASA dataset readme (local, not published)
├── train_FD001.txt  test_FD001.txt  RUL_FD001.txt
├── train_FD003.txt  test_FD003.txt  RUL_FD003.txt
└── (train_FD002, test_FD002, RUL_FD002, train_FD004, test_FD004, RUL_FD004: optional, not used)
```

File names must match exactly. Each `train_*` and `test_*` file has 26 whitespace-separated columns; each `RUL_*` file
has one number per engine.

## Integrity checks

Checks that the repository supports today:

| Check | Source | Values |
|---|---|---|
| FD003 SHA-256 | `configs/session8_evaluation.yaml`, section `fd003.sha256` | train `2abbe996…329e2`, test `299babd6…0d790`, RUL `df1e0566…7cb` (full values are in the file) |
| FD003 size | same file, `fd003.expected` | 100 training engines, 24,720 training rows; 100 test engines, 16,596 test rows |
| FD001 size | `configs/session1_fd001.yaml`, section `dataset.expected_*` | 100 training engines, 20,631 training rows; 100 test engines, 13,096 test rows |

The Session 1 pipeline checks the FD001 sizes and the schema before writing any output. The Session 8 pipeline checks the
FD003 file hashes and sizes before using the files. Both stop with an error on a mismatch, as the code is written.

The FD001 file hashes are not recorded in the repository. If a copy of the FD001 files is needed for a byte-level check,
record its hashes once, from the official download, and keep that record outside the project.

## How the files are used

- `python -m src.experiments.prepare_data --acknowledge-writes --acknowledge-held-out-labels` reads FD001 from
  `data/raw/`, including the official FD001 test RUL file, and writes `data/processed/fd001/`. It also overwrites the
  tracked Session 1 report and figures 1–5. The two acknowledgment flags are an interlock for the wrapper; they are not
  a data-use permission. Run it in a copy of the project.
- The Session 8 transfer study reads FD003 from `data/raw/` under the authorization rules described in
  [README section 18](../README.md#18-command-line-usage-and-safety-notes). Parsing the FD003 test labels requires that
  authorization; the verification stage only hashes the file's bytes.
- Verification stages may hash the FD003 label file's bytes, without parsing it (see [reproducibility.md](reproducibility.md)).

## Why third-party data are excluded from the public repository

- The C-MAPSS files are NASA's material. The NASA notice states that public availability does not establish redistribution
  permission, that the data are used at the user's risk, and that the project's licence does not cover them.
- A repository that contains the raw files would be a redistribution. The publication plan keeps `data/raw/` out of Git
  except for `NOTICE.md`, and points readers to the official sources instead.
- Local copies stay in place for development and checking. They are not to be staged for any commit.

## Why the PHM08 paper PDF is excluded

- The bundled file `data/raw/Damage Propagation Modeling.pdf` is a copy of the PHM08 paper by A. Saxena, K. Goebel,
  D. Simon and N. Eklund. It is third-party material.
- An open GitHub issue in the original repository (issue 1) asks whether redistribution is permitted. The question is
  unresolved. This edition does not copy the PDF and does not claim that permission exists.
- To read the paper, use the publisher's record or NASA's copy. Search results found the following pages, which were not
  opened for this document:
  - IEEE Xplore record: <https://ieeexplore.ieee.org/abstract/document/4711414>
  - NASA Technical Reports Server record: <https://ntrs.nasa.gov/citations/20090029214>

## Recommended dataset citation

> A. Saxena and K. Goebel (2008). "Turbofan Engine Degradation Simulation Data Set", NASA Prognostics Data Repository,
> NASA Ames Research Center.

Related paper (cite if the methods or the simulator are discussed):

> A. Saxena, K. Goebel, D. Simon and N. Eklund (2008). "Damage Propagation Modeling for Aircraft Engine Run-to-Failure
> Simulation." Proceedings of the 1st International Conference on Prognostics and Health Management (PHM08), Denver, CO.

NASA asks that publications using the data acknowledge both the repository and the data donors.

## Git publication rule

The publication `.gitignore` ignores all of `data/raw/` except `NOTICE.md`, and it ignores `data/raw/*.pdf` explicitly. Before
the first commit, the staging list must be checked to confirm that no raw file is included. That check belongs to the
publication audit, not to the ignore rules alone.

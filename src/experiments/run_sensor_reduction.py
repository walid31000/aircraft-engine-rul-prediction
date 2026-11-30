"""Sensor-budget x architecture study on FD001 validation (Session 7).

Forwards to `src.run_session7.main(argv)`. Six frozen architectures, budgets 14, 10, 7, 4 and 2,
correlation and permutation rankings, five random controls, 174 conditions.

Public-wrapper stage classification (see _policy.py). `--stage` is REQUIRED; there is no default
(the original CLI defaults to `all`, which trains; the wrapper never applies that default).

    validate     read-only             checks frozen sources and FD001 training/validation arrays
    verify       read-only             compares stored records with the frozen manifest
    plan         writing               writes the plan into results/session7/ (git-ignored)
    summarize    writing               writes master tables into results/session7/ (git-ignored)
    publish      writing               writes report and figures into a NEW empty folder; needs --output-dir
    run          training; writing     trains the conditions still missing; writes records and runs
    resume       training; writing     continues an interrupted run
    report       writing               REWRITES the tracked Session 7 report, figures and artifacts/session7/
                                       when completeness gates pass
    all          training; writing     run, summarize, report (includes the rewrite of report)

Acknowledgments: writing stages need --acknowledge-writes; training stages need --acknowledge-training
and --acknowledge-writes. The original command's own checks (git state, output-folder compatibility,
completeness gates) still apply and are not bypassed.

Examples:
    python -m src.experiments.run_sensor_reduction --stage validate
    python -m src.experiments.run_sensor_reduction --stage publish --output-dir NEW_EMPTY_FOLDER \
        --acknowledge-writes
"""
import sys

from ..run_session7 import main as _session7_main
from ._forward import guarded
from ._policy import Policy, Stage

_READ = frozenset()
_WRITE = frozenset({"writes"})
_TRAIN = frozenset({"training", "writes"})

POLICY = Policy(
    name="run_sensor_reduction",
    value_options=frozenset({"--config", "--limit", "--output-dir", "--stage"}),
    stage_option="--stage",
    stages={
        "validate": Stage("read-only", _READ, "Checks frozen sources and FD001 training/validation arrays."),
        "verify": Stage("read-only", _READ, "Compares stored records with the frozen manifest."),
        "plan": Stage("writing", _WRITE, "Writes the plan into results/session7/ (git-ignored)."),
        "summarize": Stage("writing", _WRITE, "Writes master tables into results/session7/ (git-ignored)."),
        "publish": Stage("writing", _WRITE, "Writes report and figures into a NEW empty --output-dir.",
                         requires_option=("--output-dir",)),
        "run": Stage("training; writing", _TRAIN, "Trains missing conditions; writes records and runs."),
        "resume": Stage("training; writing", _TRAIN, "Continues an interrupted run."),
        "report": Stage("writing (REWRITES tracked outputs)", _WRITE,
                        "Rewrites report, figures and artifacts/session7/ when completeness gates pass."),
        "all": Stage("training; writing (REWRITES tracked outputs)", _TRAIN,
                     "Run, summarize and report; the report stage rewrites tracked outputs."),
    },
)
SUMMARY = "Sensor-budget x architecture study (Session 7). --stage is required."


def main(argv=None):
    return guarded(POLICY, _session7_main, "run_sensor_reduction", SUMMARY, argv)


if __name__ == "__main__":
    sys.exit(main())

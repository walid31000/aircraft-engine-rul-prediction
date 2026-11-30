"""FD001-to-FD003 generalisation, reliability and error analysis (Session 8).

Forwards to `src.run_session8.main(argv)`. `--stage` is REQUIRED; there is no default.

Public-wrapper stage classification (see _policy.py):

    validate     read-only                  loads canonical evidence and FD003 input features (no labels)
    verify       held-out labels            hashes the bytes of the FD003 label file as part of its
                                            frozen-file snapshot (the content is not parsed; the file is opened)
    derive       writing; held-out labels   REWRITES the tables in artifacts/session8/ from saved predictions;
                                            reads the saved copy of the FD003 test labels
    report       writing; held-out labels   REWRITES figures 22-32, the Session 8 report and the artifacts
                                            manifest; reads the saved copy of the FD003 test labels.
                                            Figures and an exploratory table are written BEFORE the comparison
                                            with the trusted reference, so a failed comparison still leaves them
                                            overwritten.
    predict      training/inference; writing   inference with the 174 frozen canonical models; writes predictions
    evaluate     training/inference; writing; held-out labels   reads FD003 test labels; writes results/
    sensitivity  training; writing; held-out labels            refits for the RUL-cap study; reads saved labels
    register     writing                    registers evidence (refused for the completed execution)
    all          training; writing; held-out labels            predict, evaluate, sensitivity, register

Every stage except validate needs --acknowledge-writes, and the held-out stages also need
--acknowledge-held-out-labels. The execution stages (predict, evaluate, sensitivity, register, all)
also need --authorize-execution, which the wrapper forwards; the original command's own check still applies.

An acknowledgment is an interlock against accidents, not a scientific safeguard. For an authorized rerun,
use a NEW output location, a recoverable snapshot of the existing outputs, and a separate MLflow experiment
(see docs/reproducibility.md).

Examples:
    python -m src.experiments.run_generalization --stage validate
    python -m src.experiments.run_generalization --stage verify --acknowledge-held-out-labels
"""
import sys

from ..run_session8 import main as _session8_main
from ._forward import guarded
from ._policy import Policy, Stage

_EXEC = frozenset({"writes"})
POLICY = Policy(
    name="run_generalization",
    value_options=frozenset({"--config", "--stage"}),
    flag_options=frozenset({"--authorize-execution"}),
    stage_option="--stage",
    stages={
        "validate": Stage("read-only", frozenset(), "Loads canonical evidence and FD003 input features."),
        "verify": Stage("held-out labels (file opened, bytes hashed)", frozenset({"held_out"}),
                        "Checks sealed evidence and hashes the FD003 label file's bytes."),
        "derive": Stage("writing (REWRITES artifacts/session8 tables); held-out labels (saved copy)",
                        frozenset({"writes", "held_out"}),
                        "Rewrites the Session 8 tables from saved predictions."),
        "report": Stage("writing (REWRITES figures 22-32, report, manifest); held-out labels (saved copy)",
                        frozenset({"writes", "held_out"}),
                        "Rewrites figures, the report and the artifacts manifest. Not scientifically "
                        "protected: see docs/reproducibility.md."),
        "predict": Stage("training/inference; writing", frozenset({"training", "writes"}),
                         "Inference with the frozen canonical models; new evidence.",
                         requires_option=("--authorize-execution",)),
        "evaluate": Stage("training/inference; writing; held-out labels",
                          frozenset({"training", "writes", "held_out"}),
                          "Reads FD003 test labels and writes evaluation results.",
                          requires_option=("--authorize-execution",)),
        "sensitivity": Stage("training; writing; held-out labels", frozenset({"training", "writes", "held_out"}),
                             "Refits for the RUL-cap study.", requires_option=("--authorize-execution",)),
        "register": Stage("writing (evidence registration)", _EXEC,
                          "Registers new evidence; refused for the completed execution.",
                          requires_option=("--authorize-execution",)),
        "all": Stage("training; writing; held-out labels", frozenset({"training", "writes", "held_out"}),
                     "predict, evaluate, sensitivity and register.", requires_option=("--authorize-execution",)),
    },
)
SUMMARY = "FD003 generalisation, reliability and error analysis (Session 8). --stage is required."


def main(argv=None):
    return guarded(POLICY, _session8_main, "run_generalization", SUMMARY, argv)


if __name__ == "__main__":
    sys.exit(main())

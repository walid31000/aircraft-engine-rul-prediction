"""Train and select the classical models and build the sensor rankings (Session 3).

Public-wrapper classification (see _policy.py; the original command is unchanged):

    training; writes; held-out labels
    - fits random forest and gradient boosting; selection uses validation data only
    - evaluates the selected models on the official test set (held-out labels)
    - overwrites the frozen selections and rankings in artifacts/session3/ (tracked), and writes
      figures fig6 and fig7 in reports/ (tracked), results/ and mlruns/ (git-ignored)

Requires all three acknowledgments:
    python -m src.experiments.run_classical_models --acknowledge-training --acknowledge-writes \
        --acknowledge-held-out-labels [--config configs/session3_classical_ml.yaml]
    python -m src.experiments.run_classical_models --help

Forwards to `src.run_session3.main(argv)`; the original options and defaults are unchanged.
"""
import sys

from ..run_session3 import main as _session3_main
from ._forward import guarded
from ._policy import Policy, Stage

POLICY = Policy(
    name="run_classical_models",
    value_options=frozenset({"--config"}),
    command=Stage(kind="training; writes; held-out labels",
                  needs=frozenset({"training", "writes", "held_out"}),
                  summary="Overwrites artifacts/session3/ (tracked), reports fig6-7, results/ and mlruns/."),
)
SUMMARY = "Train the classical models and sensor rankings (Session 3). Overwrites tracked artifacts."


def main(argv=None):
    return guarded(POLICY, _session3_main, "run_classical_models", SUMMARY, argv)


if __name__ == "__main__":
    sys.exit(main())

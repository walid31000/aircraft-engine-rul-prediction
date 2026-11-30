"""Run the benchmark baselines through the shared experiment engine (Session 2).

Public-wrapper classification (see _policy.py; the original command is unchanged):

    training; writes; held-out labels
    - fits the two baselines on training data
    - evaluates on the official test set (held-out labels)
    - logs runs to the local MLflow store (mlruns/, git-ignored) and appends to results/ (git-ignored)

Requires all three acknowledgments:
    python -m src.experiments.run_benchmark --acknowledge-training --acknowledge-writes \
        --acknowledge-held-out-labels
    python -m src.experiments.run_benchmark --help

Forwards to `src.run_session2.main`; the original options and defaults are unchanged.
"""
import sys

from ..run_session2 import main as _session2_main
from ._forward import guarded
from ._policy import Policy, Stage

POLICY = Policy(
    name="run_benchmark",
    value_options=frozenset({"--config"}),
    command=Stage(kind="training; writes; held-out labels",
                  needs=frozenset({"training", "writes", "held_out"}),
                  summary="Creates MLflow runs in mlruns/ and appends rows to results/benchmark_results.*."),
)
SUMMARY = "Run the benchmark baselines (Session 2). Logs MLflow runs; reads FD001 test labels."


def main(argv=None):
    return guarded(POLICY, _session2_main, "run_benchmark", SUMMARY, argv, takes_argv=False)


if __name__ == "__main__":
    sys.exit(main())

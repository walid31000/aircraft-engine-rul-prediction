"""Prepare the FD001 learning problem (Session 1 pipeline).

Public-wrapper classification (see _policy.py; the original command is unchanged):

    writing; held-out labels
    - reads the official FD001 test RUL file (labels of the test engines)
    - writes data/processed/fd001/ (git-ignored) AND overwrites the tracked Session 1 report,
      diagnostics CSV and figures fig1 to fig5 in reports/

Requires both acknowledgments:
    python -m src.experiments.prepare_data --acknowledge-writes --acknowledge-held-out-labels
    python -m src.experiments.prepare_data --help

Forwards to `src.run_session1.main`; the original options and defaults are unchanged.
"""
import sys

from ..run_session1 import main as _session1_main
from ._forward import guarded
from ._policy import Policy, Stage

POLICY = Policy(
    name="prepare_data",
    value_options=frozenset({"--config"}),
    command=Stage(kind="writing; held-out labels",
                  needs=frozenset({"writes", "held_out"}),
                  summary="Overwrites reports/session1_*, reports/figures/fig1-5 and data/processed/fd001/."),
)
SUMMARY = "Prepare the FD001 learning problem (Session 1). Writes tracked report and figures; reads FD001 test labels."


def main(argv=None):
    return guarded(POLICY, _session1_main, "prepare_data", SUMMARY, argv, takes_argv=False)


if __name__ == "__main__":
    sys.exit(main())

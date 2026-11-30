"""Train and select the deep-learning architectures (Sessions 4-6).

The first argument selects the study. Each study is a single command with the same classification:

    training; writes; held-out labels
    - fits the networks; selection uses validation data only; the selected models are evaluated on the
      official test set (held-out labels)
    - overwrites artifacts/session4..6/ (tracked), reports figures in reports/ (tracked), and writes
      checkpoints/, results/ and mlruns/ (git-ignored)

Studies:
    recurrent       LSTM and GRU                 -> src.run_session4.main
    convolutional   plain CNN and TCN            -> src.run_session5.main
    transformer     Transformer encoder          -> src.run_session6.main

Requires all three acknowledgments after the study name:
    python -m src.experiments.run_deep_learning recurrent --acknowledge-training \
        --acknowledge-writes --acknowledge-held-out-labels
    python -m src.experiments.run_deep_learning recurrent --help

Options after the study name are forwarded unchanged; see docs/experiments.md.
"""
import sys

from ..run_session4 import main as _session4_main
from ..run_session5 import main as _session5_main
from ..run_session6 import main as _session6_main
from ._forward import guarded
from ._policy import Policy, Stage

_DEEP = Stage(kind="training; writes; held-out labels",
              needs=frozenset({"training", "writes", "held_out"}),
              summary="Overwrites tracked artifacts and figures of this study; writes checkpoints, results, mlruns.")


def _policy(study):
    return Policy(name=f"run_deep_learning {study}", value_options=frozenset({"--config"}), command=_DEEP)


STUDIES = {
    "recurrent": (_session4_main, _policy("recurrent")),
    "convolutional": (_session5_main, _policy("convolutional")),
    "transformer": (_session6_main, _policy("transformer")),
}
USAGE = ("usage: python -m src.experiments.run_deep_learning <recurrent|convolutional|transformer> [options]\n"
         "Every study trains and overwrites tracked outputs. Each needs --acknowledge-training, "
         "--acknowledge-writes and --acknowledge-held-out-labels.\n"
         "Add --help after the study name for that study's options (the help is answered by the wrapper).")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print(USAGE, file=sys.stderr)
        return 2
    if argv[0] in ("-h", "--help"):
        print(USAGE)
        return 0
    study, rest = argv[0], argv[1:]
    if study not in STUDIES:
        print(f"run_deep_learning: refused: unknown study '{study}' "
              f"(choose from: {', '.join(STUDIES)})", file=sys.stderr)
        return 2
    implementation, policy = STUDIES[study]
    return guarded(policy, implementation, f"run_deep_learning {study}", "", rest)


if __name__ == "__main__":
    sys.exit(main())

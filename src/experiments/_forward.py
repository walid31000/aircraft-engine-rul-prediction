"""Argument forwarding shared by the public entry points.

Two calling conventions exist in the implementation: some `main` functions take an `argv` list
(sessions 3-8), others read `sys.argv` directly (sessions 1-2). `forward` supports both without
changing either, and restores `sys.argv` even when the command exits through `SystemExit`.
"""
import sys
from contextlib import contextmanager


@contextmanager
def _program_argv(prog, argv):
    saved = sys.argv
    sys.argv = [prog, *argv]
    try:
        yield
    finally:
        sys.argv = saved


def forward(main, prog, argv=None, *, takes_argv=True):
    """Run the implementation's `main` with `argv` (default: this process's arguments, without the
    program name). Returns whatever `main` returns; `SystemExit` from argparse (for example `--help`)
    propagates unchanged."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if takes_argv:
        return main(argv)
    with _program_argv(prog, argv):
        return main()


def guarded(policy, main, prog, summary, argv=None, *, takes_argv=True):
    """Apply the public-wrapper policy, then forward. Returns the exit status.

    Refused invocations print the reason and the wrapper's usage to stderr and return 2; the original
    command is not called. `--help` prints the wrapper's usage and returns 0; the original command is not
    called. Only an accepted invocation reaches `main`, with acknowledgment flags removed.
    """
    from ._policy import PolicyError, plan, usage

    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        decision = plan(policy, argv)
    except PolicyError as refusal:
        print(f"{prog}: refused: {refusal}", file=sys.stderr)
        print(usage(policy, prog, summary), file=sys.stderr)
        return 2
    if decision.help:
        print(usage(policy, prog, summary))
        return 0
    return forward(main, prog, list(decision.argv), takes_argv=takes_argv)

"""Public-wrapper safety policy.

This is a policy of the PUBLIC interface only. It is not part of the historical implementation, whose
command-line behaviour is unchanged. The public wrappers apply it before any argument reaches the
original `run_session*` command:

- Every command or stage is classified by what it does (see `Stage.kind`).
- A stage that writes, trains or infers, or reads official test labels, runs only when the caller passes
  the matching acknowledgment flag to the wrapper. The wrapper removes those flags before forwarding.
- Options are checked against an exact allow-list. Unknown options and abbreviations are refused, so an
  abbreviation cannot reach a parser that would accept it.
- Stage names are checked against an exact list. Unknown or uncertain stages are refused.
- Stages that the original CLI guards with its own flag (`--authorize-execution`) are refused by the wrapper
  when that flag is absent, and the flag is still forwarded, so the original check still applies.
- `--help` is answered by the wrapper and never calls the original command.

The acknowledgments are a safety interlock against accidents. They do not make an operation scientifically
safe, and they do not replace any check in the original implementation.
"""
from dataclasses import dataclass, field
from typing import Dict, FrozenSet, Optional, Sequence, Tuple

ACK_WRITES = "--acknowledge-writes"
ACK_TRAINING = "--acknowledge-training"
ACK_HELD_OUT = "--acknowledge-held-out-labels"
ACK_FLAGS = {ACK_WRITES: "writes", ACK_TRAINING: "training", ACK_HELD_OUT: "held_out"}
HELP_FLAGS = ("-h", "--help")

KINDS = ("read-only", "writing", "training or inference", "held-out labels", "uncertain")


@dataclass(frozen=True)
class Stage:
    """One command or stage of an original CLI, with its classification and required acknowledgments.

    kind:            the strongest classification of what the stage does (see KINDS)
    needs:           acknowledgment keys required: 'writes', 'training', 'held_out'
    requires_option: options that must be present in the arguments (for example the original execution flag)
    summary:         one line for the usage text
    """
    kind: str
    needs: FrozenSet[str]
    summary: str
    requires_option: Tuple[str, ...] = ()


@dataclass(frozen=True)
class Policy:
    name: str
    value_options: FrozenSet[str] = frozenset()    # options that take one value
    flag_options: FrozenSet[str] = frozenset()     # options that take no value
    stage_option: Optional[str] = None             # e.g. "--stage"; None for single-command wrappers
    stages: Dict[str, Stage] = field(default_factory=dict)
    command: Optional[Stage] = None                # the classification of a single-command wrapper


@dataclass(frozen=True)
class Plan:
    help: bool = False
    stage: Optional[Stage] = None
    stage_name: Optional[str] = None
    argv: Tuple[str, ...] = ()                     # arguments to forward, acknowledgments removed


class PolicyError(ValueError):
    """A refused invocation. The message says what is missing or not allowed."""


def _take_value(tokens, index, name, attached):
    if attached is not None:
        if attached == "":
            raise PolicyError(f"{name} needs a value")
        return attached, index + 1
    if index + 1 >= len(tokens) or tokens[index + 1].startswith("--"):
        raise PolicyError(f"{name} needs a value")
    return tokens[index + 1], index + 2


def plan(policy: Policy, argv: Sequence[str]) -> Plan:
    """Validate `argv` against `policy`. Raises PolicyError when it must be refused. Never runs anything."""
    tokens = list(argv)
    if any(t in HELP_FLAGS for t in tokens):
        return Plan(help=True)
    forward = []
    acks = set()
    given = set()
    stage_name = None
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if not token.startswith("--"):
            raise PolicyError(f"unexpected argument '{token}'")
        name, eq, attached = token.partition("=")
        attached = attached if eq else None
        if name in ACK_FLAGS:
            if attached is not None:
                raise PolicyError(f"{name} takes no value")
            acks.add(ACK_FLAGS[name])
            index += 1
            continue
        if policy.stage_option is not None and name == policy.stage_option:
            if stage_name is not None:
                raise PolicyError(f"{name} was given more than once")
            value, index = _take_value(tokens, index, name, attached)
            stage_name = value
            forward += [name, value]
            given.add(name)
            continue
        if name in policy.value_options:
            value, index = _take_value(tokens, index, name, attached)
            forward += [name, value]
            given.add(name)
            continue
        if name in policy.flag_options:
            if attached is not None:
                raise PolicyError(f"{name} takes no value")
            forward.append(name)
            given.add(name)
            index += 1
            continue
        raise PolicyError(f"unknown option '{name}' (abbreviations and unlisted options are refused)")

    if policy.stage_option is not None:
        if stage_name is None:
            raise PolicyError(f"{policy.stage_option} is required; there is no default stage")
        stage = policy.stages.get(stage_name)
        if stage is None:
            raise PolicyError(f"unknown stage '{stage_name}'; allowed stages: {', '.join(policy.stages)}")
    else:
        stage = policy.command
        stage_name = None

    missing_acks = sorted(flag for flag, key in ACK_FLAGS.items() if key in stage.needs and key not in acks)
    if missing_acks:
        raise PolicyError(f"{stage_name or policy.name} needs {' '.join(missing_acks)} "
                          f"(this stage is {stage.kind})")
    missing_options = [opt for opt in stage.requires_option if opt not in given]
    if missing_options:
        raise PolicyError(f"{stage_name or policy.name} needs {' '.join(missing_options)}")
    return Plan(stage=stage, stage_name=stage_name, argv=tuple(forward))


def usage(policy: Policy, prog: str, summary: str) -> str:
    """Usage text for the public wrapper. Describes the wrapper's own policy only."""
    lines = [f"usage: python -m src.experiments.{prog} [options]", "", summary, ""]
    if policy.stage_option is not None:
        lines.append(f"Stages ({policy.stage_option} is required; there is no default):")
        for name, stage in policy.stages.items():
            lines.append(f"  {name:<11} {stage.kind:<22} {_needs_text(stage)}")
            lines.append(f"  {'':<11} {stage.summary}")
    else:
        stage = policy.command
        lines.append(f"Classification: {stage.kind}. {_needs_text(stage)}")
        lines.append(f"  {stage.summary}")
    lines += ["", "Acknowledgments (wrapper-level; removed before the original command runs):",
              f"  {ACK_WRITES}      the stage may create or overwrite files in the project",
              f"  {ACK_TRAINING}    the stage fits models or runs inference",
              f"  {ACK_HELD_OUT}    the stage reads official test labels, or a saved copy of them",
              "", "Options forwarded to the original command:"]
    names = sorted(policy.value_options | policy.flag_options)
    lines.append("  " + ", ".join(names) if names else "  (none)")
    lines += ["", "--help only prints this text. It never runs training, inference, label access or writes.",
              "The original command's own checks still apply; see docs/experiments.md."]
    return "\n".join(lines)


def _needs_text(stage: Stage) -> str:
    flags = [flag for flag, key in ACK_FLAGS.items() if key in stage.needs]
    extra = [f"requires {opt}" for opt in stage.requires_option]
    parts = (["needs " + " ".join(flags)] if flags else ["no acknowledgment needed"]) + extra
    return "; ".join(parts)

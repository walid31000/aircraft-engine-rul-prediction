"""Tests for the public entry points in src/experiments.

Two things are tested. The wrappers forward arguments to the historical CLIs without changing them, and
the public-wrapper safety policy (src/experiments/_policy.py) refuses writing, training, held-out-label
and unknown invocations before any historical function is called.

The policy is a PUBLIC interface safety layer. The historical implementation is not changed, and its own
checks are still required. Every potentially mutating function is replaced by a recorder, so no test
trains, infers, derives, reports, creates MLflow runs or reads held-out labels.
"""
import ast
import hashlib
import json
import os
import pathlib
import subprocess
import sys

import pytest

from src import run_session7, run_session8
from src.experiments import _forward, _policy
from src.experiments import prepare_data, run_benchmark, run_classical_models, run_deep_learning
from src.experiments import run_generalization, run_sensor_reduction

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]
WRAPPERS = ["prepare_data", "run_benchmark", "run_classical_models", "run_deep_learning",
            "run_sensor_reduction", "run_generalization"]
ACK = {"writes": "--acknowledge-writes", "training": "--acknowledge-training",
       "held_out": "--acknowledge-held-out-labels"}
ALL_ACKS = [ACK["writes"], ACK["training"], ACK["held_out"]]
EXECUTION_STAGES = ("predict", "evaluate", "sensitivity", "register", "all")


class Recorder:
    def __init__(self, result=0):
        self.calls, self.result = [], result

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        return self.result


def _forbidden(*args, **kwargs):
    raise AssertionError("the historical implementation was called although the wrapper should refuse")


def _acks(*keys):
    return [ACK[k] for k in keys]


# The policy each stage must have. This table is the test-side statement of the classification in the
# wrapper modules; a change to a classification must change this table as well.
S7_STAGES = {
    "validate": (), "verify": (),
    "plan": ("writes",), "summarize": ("writes",), "report": ("writes",),
    "publish": ("writes",),                                # also needs --output-dir
    "run": ("training", "writes"), "resume": ("training", "writes"), "all": ("training", "writes"),
}
S8_STAGES = {
    "validate": (), "verify": ("held_out",),
    "derive": ("writes", "held_out"), "report": ("writes", "held_out"),
    "predict": ("training", "writes"),                      # also needs --authorize-execution
    "evaluate": ("training", "writes", "held_out"),
    "sensitivity": ("training", "writes", "held_out"),
    "register": ("writes",),
    "all": ("training", "writes", "held_out"),
}
SINGLE = {
    "prepare_data": (prepare_data, "_session1_main", ("writes", "held_out")),
    "run_benchmark": (run_benchmark, "_session2_main", ("training", "writes", "held_out")),
    "run_classical_models": (run_classical_models, "_session3_main", ("training", "writes", "held_out")),
}


# --- import and help behaviour ----------------------------------------------------------------------

IMPORT_AUDIT = r"""
import os, sys
root = sys.argv[1]
protected = [os.path.join(root, p) for p in ("results", "mlruns", "checkpoints", "data/processed",
                                              "artifacts", "reports")]
label_file = os.path.join(root, "data", "raw", "RUL_FD003.txt")
problems = []
def hook(event, args):
    if event != "open" or not args or not isinstance(args[0], (str, bytes, os.PathLike)):
        return
    path = os.path.abspath(os.fsdecode(args[0]))
    if path == label_file or any(path == p or path.startswith(p + os.sep) for p in protected):
        problems.append(path)
sys.addaudithook(hook)
import src.experiments.prepare_data, src.experiments.run_benchmark, src.experiments.run_classical_models
import src.experiments.run_deep_learning, src.experiments.run_sensor_reduction, src.experiments.run_generalization
for path in problems:
    print("PROTECTED ACCESS", path)
print("IMPORT DONE")
"""


def test_importing_wrappers_opens_no_evidence_or_label_file():
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    done = subprocess.run([sys.executable, "-c", IMPORT_AUDIT, str(PROJECT_ROOT)], cwd=PROJECT_ROOT,
                          capture_output=True, text=True, env=env, timeout=600)
    assert done.returncode == 0, done.stderr[-2000:]
    assert "IMPORT DONE" in done.stdout
    assert "PROTECTED ACCESS" not in done.stdout, done.stdout


HELP_TOKEN = {"prepare_data": "--acknowledge-writes", "run_benchmark": "--acknowledge-training",
              "run_classical_models": "--acknowledge-training", "run_deep_learning": "recurrent",
              "run_sensor_reduction": "--stage", "run_generalization": "--authorize-execution"}


@pytest.mark.parametrize("name", WRAPPERS)
def test_help_exits_zero_and_describes_the_policy(name):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    done = subprocess.run([sys.executable, "-m", f"src.experiments.{name}", "--help"], cwd=PROJECT_ROOT,
                          capture_output=True, text=True, env=env, timeout=600)
    assert done.returncode == 0, done.stderr[-2000:]
    assert HELP_TOKEN[name] in done.stdout


def _help_argv(name):
    return ["recurrent", "--help"] if name == "run_deep_learning" else ["--help"]


@pytest.mark.parametrize("name", WRAPPERS)
def test_help_never_calls_the_historical_implementation(monkeypatch, capsys, name):
    module = sys.modules[f"src.experiments.{name}"]
    for attr in dir(module):
        if attr.startswith("_session") and attr.endswith("_main"):
            monkeypatch.setattr(module, attr, _forbidden)
    for study in getattr(run_deep_learning, "STUDIES", {}):
        implementation, policy = run_deep_learning.STUDIES[study]
        monkeypatch.setitem(run_deep_learning.STUDIES, study, (_forbidden, policy))
    assert module.main(_help_argv(name)) == 0
    assert "usage" in capsys.readouterr().out


# --- the forwarding helper --------------------------------------------------------------------------

def test_forward_passes_argv_list_to_main_that_takes_one():
    seen = []
    assert _forward.forward(lambda argv: seen.append(list(argv)) or 7, "p", ["--a", "1"]) == 7
    assert seen == [["--a", "1"]]


def test_forward_sets_and_restores_sys_argv_for_main_without_argument():
    before = list(sys.argv)
    seen = {}

    def legacy_main():
        seen["argv"] = list(sys.argv)
        raise SystemExit(3)

    with pytest.raises(SystemExit) as exit_info:
        _forward.forward(legacy_main, "prog", ["--config", "c.yaml"], takes_argv=False)
    assert exit_info.value.code == 3
    assert seen["argv"] == ["prog", "--config", "c.yaml"]
    assert sys.argv == before


# --- no-argument invocation -------------------------------------------------------------------------

@pytest.mark.parametrize("module, attr", [
    (prepare_data, "_session1_main"), (run_benchmark, "_session2_main"),
    (run_classical_models, "_session3_main"), (run_sensor_reduction, "_session7_main"),
    (run_generalization, "_session8_main"),
])
def test_no_argument_invocation_is_refused_without_running(monkeypatch, capsys, module, attr):
    monkeypatch.setattr(module, attr, _forbidden)
    assert module.main([]) == 2
    assert "usage" in capsys.readouterr().err


def test_no_argument_deep_learning_prints_usage_and_runs_nothing(monkeypatch, capsys):
    for study in run_deep_learning.STUDIES:
        implementation, policy = run_deep_learning.STUDIES[study]
        monkeypatch.setitem(run_deep_learning.STUDIES, study, (_forbidden, policy))
    assert run_deep_learning.main([]) == 2
    assert "recurrent" in capsys.readouterr().err


# --- mutating and training stages are blocked without wrapper authorization -------------------------

@pytest.mark.parametrize("stage, needed", sorted(S7_STAGES.items()))
def test_session7_stages_are_blocked_without_their_acknowledgments(monkeypatch, capsys, stage, needed):
    recorder = Recorder()
    monkeypatch.setattr(run_sensor_reduction, "_session7_main", recorder)
    argv = ["--stage", stage] + (["--output-dir", "NEW"] if stage == "publish" else [])
    if needed:
        assert run_sensor_reduction.main(argv) == 2
        assert recorder.calls == []
        assert "needs" in capsys.readouterr().err
    else:
        assert run_sensor_reduction.main(argv) == 0       # read-only stages are forwarded
        assert len(recorder.calls) == 1


@pytest.mark.parametrize("stage, needed", sorted(S8_STAGES.items()))
def test_session8_stages_are_blocked_without_their_acknowledgments(monkeypatch, capsys, stage, needed):
    recorder = Recorder()
    monkeypatch.setattr(run_generalization, "_session8_main", recorder)
    execution = stage in EXECUTION_STAGES
    argv = ["--stage", stage] + (["--authorize-execution"] if execution else [])
    if needed or execution:
        assert run_generalization.main(argv) == 2
        assert recorder.calls == []
        assert "needs" in capsys.readouterr().err
    else:
        assert run_generalization.main(argv) == 0         # validate is read-only and forwarded
        assert len(recorder.calls) == 1


@pytest.mark.parametrize("name", sorted(SINGLE))
def test_single_command_wrappers_are_blocked_without_all_acknowledgments(monkeypatch, capsys, name):
    module, attr, needed = SINGLE[name]
    monkeypatch.setattr(module, attr, _forbidden)
    for keys in (needed[:1], needed[1:], ()):             # every partial set is refused too
        argv = ["--config", "configs/x.yaml"] + _acks(*keys)
        assert module.main(argv) == 2
    assert "needs" in capsys.readouterr().err


@pytest.mark.parametrize("study", ["recurrent", "convolutional", "transformer"])
def test_deep_learning_studies_are_blocked_without_acknowledgments(monkeypatch, study):
    implementation, policy = run_deep_learning.STUDIES[study]
    monkeypatch.setitem(run_deep_learning.STUDIES, study, (_forbidden, policy))
    assert run_deep_learning.main([study, "--config", "configs/x.yaml"]) == 2
    assert run_deep_learning.main([study] + _acks("training", "writes")) == 2


def test_execution_stages_need_the_original_flag_as_well(monkeypatch):
    monkeypatch.setattr(run_session8, "load_config", _forbidden)
    for stage in EXECUTION_STAGES:
        argv = ["--stage", stage] + ALL_ACKS          # wrapper acknowledgments, original flag missing
        assert run_generalization.main(argv) == 2


# --- explicit wrapper authorization does not bypass the historical authorization --------------------

def test_wrapper_acknowledgments_do_not_remove_the_original_execution_flag(monkeypatch):
    recorder = Recorder()
    monkeypatch.setattr(run_generalization, "_session8_main", recorder)
    argv = ["--stage", "predict"] + ALL_ACKS          # acknowledgments present, original flag absent
    assert run_generalization.main(argv) == 2
    assert recorder.calls == []


def test_original_flag_is_forwarded_so_the_historical_check_still_applies(monkeypatch):
    recorder = Recorder()
    monkeypatch.setattr(run_generalization, "_session8_main", recorder)
    assert run_generalization.main(["--stage", "predict", "--authorize-execution",
                                    *_acks("training", "writes")]) == 0
    (argv,), _ = recorder.calls[0]
    assert argv == ["--stage", "predict", "--authorize-execution"]


def test_historical_session8_still_refuses_execution_without_its_flag(monkeypatch, capsys):
    # The historical CLI, called directly, keeps its own gate (no wrapper involved).
    monkeypatch.setattr(run_session8, "load_config", _forbidden)
    assert run_session8.main(["--stage", "predict"]) == 1
    assert "--authorize-execution" in capsys.readouterr().err


def test_session7_run_passes_policy_then_reaches_the_historical_entry_point(monkeypatch):
    recorder = Recorder(result=0)
    monkeypatch.setattr(run_session7, "_run", recorder)
    assert run_sensor_reduction.main(["--stage", "run", *_acks("training", "writes")]) == 0
    assert recorder.calls == [(("configs/session7_main_experiment.yaml", "run", None, None), {})]


# --- unknown, duplicated and malformed invocations --------------------------------------------------

@pytest.mark.parametrize("argv", [
    ["--stage", "bogus"],
    ["--stage", ""],
    ["--stage", "validate", "--stage", "verify"],
    ["--stag", "validate"],                               # abbreviation: the historical parser would accept it
    ["--stage=validate", "--output", "x"],                # abbreviation of --output-dir
    ["--stage", "validate", "positional"],
    ["--stage", "validate", "--config"],                  # value missing
    ["--stage", "validate", "--acknowledge-writes=yes"],  # acknowledgments take no value
    ["--stage", "validate", "--unknown-option"],
])
def test_malformed_session7_invocations_are_refused(monkeypatch, argv):
    monkeypatch.setattr(run_sensor_reduction, "_session7_main", _forbidden)
    assert run_sensor_reduction.main(argv) == 2


@pytest.mark.parametrize("argv", [["--stage", "bogus"], ["--stage", "all "], ["--stage", "DERIVE"]])
def test_unknown_session8_stages_are_refused(monkeypatch, argv):
    monkeypatch.setattr(run_session8, "load_config", _forbidden)
    assert run_generalization.main(argv + ALL_ACKS + ["--authorize-execution"]) == 2


def test_missing_stage_is_refused_not_defaulted(monkeypatch):
    monkeypatch.setattr(run_sensor_reduction, "_session7_main", _forbidden)
    assert run_sensor_reduction.main(["--config", "configs/session7_main_experiment.yaml"]) == 2


def test_unknown_study_is_refused(monkeypatch, capsys):
    for study in run_deep_learning.STUDIES:
        implementation, policy = run_deep_learning.STUDIES[study]
        monkeypatch.setitem(run_deep_learning.STUDIES, study, (_forbidden, policy))
    assert run_deep_learning.main(["bogus", *ALL_ACKS]) == 2
    assert "unknown study" in capsys.readouterr().err


def test_policy_module_refuses_positional_and_unknown_tokens_directly():
    policy = run_sensor_reduction.POLICY
    for argv in (["validate"], ["--stage", "validate", "--stage"], ["--sta", "validate"]):
        with pytest.raises(_policy.PolicyError):
            _policy.plan(policy, argv)


# --- argument forwarding after policy validation ----------------------------------------------------

def test_argv_taking_wrapper_forwards_read_only_arguments_exactly(monkeypatch):
    recorder = Recorder()
    monkeypatch.setattr(run_sensor_reduction, "_session7_main", recorder)
    assert run_sensor_reduction.main(["--stage", "validate", "--config", "configs/x.yaml"]) == 0
    assert recorder.calls == [((["--stage", "validate", "--config", "configs/x.yaml"],), {})]


def test_acknowledgments_are_removed_before_forwarding(monkeypatch):
    recorder = Recorder()
    monkeypatch.setattr(run_sensor_reduction, "_session7_main", recorder)
    argv = ["--config", "configs/x.yaml", "--stage", "publish", "--output-dir", "NEW",
            ACK["writes"], "--limit", "3"]
    assert run_sensor_reduction.main(argv) == 0
    (forwarded,), _ = recorder.calls[0]
    assert forwarded == ["--config", "configs/x.yaml", "--stage", "publish", "--output-dir", "NEW", "--limit", "3"]
    assert not any(a.startswith("--acknowledge") for a in forwarded)


def test_equals_form_is_normalised_and_forwarded(monkeypatch):
    recorder = Recorder()
    monkeypatch.setattr(run_sensor_reduction, "_session7_main", recorder)
    assert run_sensor_reduction.main(["--stage=validate", "--config=configs/x.yaml"]) == 0
    (forwarded,), _ = recorder.calls[0]
    assert forwarded == ["--stage", "validate", "--config", "configs/x.yaml"]


def test_single_command_wrapper_forwards_config_without_acknowledgments(monkeypatch):
    recorder = Recorder()
    monkeypatch.setattr(run_classical_models, "_session3_main", recorder)
    assert run_classical_models.main(["--config", "configs/c.yaml", *ALL_ACKS]) == 0
    (forwarded,), _ = recorder.calls[0]
    assert forwarded == ["--config", "configs/c.yaml"]


def test_prepare_data_forwards_through_sys_argv_after_policy(monkeypatch):
    seen = {}

    def implementation():
        seen["argv"] = list(sys.argv)

    monkeypatch.setattr(prepare_data, "_session1_main", implementation)
    assert prepare_data.main(["--config", "configs/s1.yaml", *_acks("writes", "held_out")]) is None
    assert seen["argv"] == ["prepare_data", "--config", "configs/s1.yaml"]


def test_process_arguments_are_used_when_none_are_given(monkeypatch):
    recorder = Recorder()
    monkeypatch.setattr(run_sensor_reduction, "_session7_main", recorder)
    monkeypatch.setattr(sys, "argv", ["run_sensor_reduction", "--stage", "validate"])
    run_sensor_reduction.main()
    assert recorder.calls == [((["--stage", "validate"],), {})]


def test_deep_learning_routes_each_study_and_forwards_the_rest(monkeypatch):
    for study in ("recurrent", "convolutional", "transformer"):
        recorder = Recorder()
        implementation, policy = run_deep_learning.STUDIES[study]
        monkeypatch.setitem(run_deep_learning.STUDIES, study, (recorder, policy))
        assert run_deep_learning.main([study, "--config", "configs/x.yaml", *ALL_ACKS]) == 0
        assert recorder.calls == [((["--config", "configs/x.yaml"],), {})]


# --- write stages are guarded, and no historical function is invoked by the policy -------------------

@pytest.mark.parametrize("module", [run_sensor_reduction, run_generalization, prepare_data,
                                    run_benchmark, run_classical_models])
def test_policy_module_and_wrappers_contain_no_file_or_process_calls(module):
    names = ["_policy", "_forward", module.__name__.rsplit(".", 1)[1]]
    forbidden = {"open", "write_text", "write_bytes", "mkdir", "unlink", "rmtree", "rename", "replace",
                 "touch", "remove", "makedirs", "savefig", "to_csv", "system", "Popen", "run", "copy",
                 "copyfile", "move", "symlink", "chmod", "dump", "savez"}
    for name in names:
        path = PROJECT_ROOT / "src" / "experiments" / f"{name}.py"
        called = set()
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Call):
                func = node.func
                called.add(func.id if isinstance(func, ast.Name) else getattr(func, "attr", ""))
        assert not (called & forbidden), f"{name}.py calls {sorted(called & forbidden)}"


# --- integrity of frozen files and of the Session 7 historical fingerprint ---------------------------

FROZEN_SHA256 = {
    "configs/session8_trusted_reference.json": "6271abf0e6fe09c60baa0e25f3d153cc26c958349542c7161e4ffb7919e77e77",
    "configs/session7_main_experiment.yaml": "815ca571d9d55c286e6e0b101c01b2689a694992cb2a14474f08f99bdedf6bd9",
    "configs/session8_evaluation.yaml": "633768096780f7641f90ccf13a2f53bc3491ecd1719c4323eb43e64bcd26160d",
    "artifacts/session7/manifest.json": "000a7ac84b5753f4cc946d708a550ea6af9689d47c940c4307c906e8d85b31b7",
    "artifacts/session7/experiment_plan.json": "fc89b25e19d1d844b133cfcf21dc338108bd7ce94b8ceff5db7742be5539cc67",
    "artifacts/session8/manifest.json": "2821920e552b39f5b604b76bb99248f4a8ca594403a894858ae7607e64a62fbb",
    "artifacts/session8/evidence_manifest.json": "6ee22d851e269d63c4bb278d95b5a5a85f4ff22d4000ddae87ae0f0d87738fd3",
    "reports/session8_research_report.md": "bdcf8b103661584461563273c0536803548170c8dc15c4abf187d9bd91298642",
    "src/session7_execution.py": "454a408de9daef57b40cc2b3158729d094164232f6fef719424035a63ddc9f69",
    "src/session8_guard.py": "0120ddb8327c17387ba54d941ef92b1c8d14d63a9d855d6bae9c55ab39852ba4",
}


def _sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize("relative, expected", sorted(FROZEN_SHA256.items()))
def test_frozen_files_match_their_recorded_hashes(relative, expected):
    assert _sha256(PROJECT_ROOT / relative) == expected


def test_session7_manifest_references_still_match_the_frozen_manifest():
    manifest = json.loads((PROJECT_ROOT / "artifacts/session7/manifest.json").read_text())
    assert manifest["config_sha256"] == "815ca571d9d55c286e6e0b101c01b2689a694992cb2a14474f08f99bdedf6bd9"
    assert manifest["git_commit"] == "0b7d0b3e334d8a3453f56bc841159f373a50872c"
    assert manifest["execution_provenance"]["current_code_fingerprint"] == (
        "6e0551ece05d85c9f2dbfd51861e448524a28c58d19c4ec32fa1efe6ce291ac5")


def test_session7_current_code_fingerprint_is_the_documented_later_value():
    """The historical fingerprint (6e0551ec...) is NOT reproduced by the current code. The later value
    (450e976c...) is documented in docs/provenance.md. This test records that state; it does not repair it."""
    from src.session7_execution import FINGERPRINT_MODULES, code_fingerprint
    assert len(FINGERPRINT_MODULES) == 23
    assert code_fingerprint().startswith("450e976c")


def test_session8_trusted_reference_is_read_only_for_code():
    text = (PROJECT_ROOT / "src/session8_guard.py").read_text()
    assert "never written by code" in text

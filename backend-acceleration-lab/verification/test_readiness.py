"""Readiness policy regressions using complete evidence and actual CLI exits."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys

import pytest
from readiness import (REQUIRED_LOCAL_CHECKS, DEVELOPMENT_DEPLOYMENT_CHECK,
                       classify_steps, read_deployment_output)

WARNINGS = "SystemCheckError: System check identified some issues:\n\nWARNINGS:\n" + "\n".join(
    f"?: (security.{code}) Development configuration warning."
    for code in ("W004", "W008", "W009", "W012", "W016", "W018", "W020"))


def evidence():
    return [{"name": name, "status": "PASS", "exit_code": 0} for name in sorted(REQUIRED_LOCAL_CHECKS)] + [
        {"name": DEVELOPMENT_DEPLOYMENT_CHECK, "status": "FAIL", "exit_code": 1}]


def test_local_advisory_preserves_strict_failure_and_original_evidence():
    steps = evidence()
    original = deepcopy(steps)
    local = classify_steps(steps, deployment_output=WARNINGS)
    strict = classify_steps(steps, "strict", WARNINGS)
    assert local["exit_code"] == 0 and local["local_rehearsal_ready"]
    assert strict["exit_code"] == 1 and strict["strict_verification"]["failed_checks"] == [DEVELOPMENT_DEPLOYMENT_CHECK]
    assert local["raw_status_counts"] == {"PASS": 26, "FAIL": 1}
    assert local["production_readiness"] == "UNVERIFIED" and not local["deployment_ready"]
    assert steps == original


@pytest.mark.parametrize("name", sorted(REQUIRED_LOCAL_CHECKS))
@pytest.mark.parametrize("status", ["FAIL", "BLOCKED", "MISSING"])
def test_every_required_check_gates_local_readiness(name, status):
    steps = evidence()
    target = next(step for step in steps if step["name"] == name)
    if status == "MISSING":
        steps.remove(target)
    else:
        target.update(status=status, exit_code=1)
    result = classify_steps(steps, deployment_output=WARNINGS)
    assert result["exit_code"] == 1 and not result["local_rehearsal_ready"]
    if status == "BLOCKED":
        assert result["verification_status"] == "BLOCKED"


@pytest.mark.parametrize("output", [None, "", "Traceback\n" + WARNINGS,
    WARNINGS + "\nERRORS:\n?: (security.E001) Bad configuration",
    WARNINGS + "\n?: (security.W999) New warning", "permission denied"])
def test_unexpected_or_missing_diagnostic_evidence_blocks(output):
    assert classify_steps(evidence(), deployment_output=output)["exit_code"] == 1


@pytest.mark.parametrize("change", ["duplicate", "inconsistent", "unknown", "missing-diagnostic", "runner-failure", "diagnostic-crash"])
def test_corrupt_or_incomplete_evidence_cannot_pass(change):
    steps = evidence()
    if change == "duplicate":
        steps.append(dict(steps[0]))
    elif change == "inconsistent":
        steps[0]["exit_code"] = 1
    elif change == "unknown":
        steps[0]["status"] = "SKIP"
    elif change == "missing-diagnostic":
        steps.pop()
    elif change == "diagnostic-crash":
        steps[-1]["exit_code"] = -1
    else:
        steps.append({"name": "runner", "status": "FAIL"})
    assert classify_steps(steps, deployment_output=WARNINGS)["exit_code"] == 1


def test_all_checks_pass_still_does_not_prove_production():
    steps = evidence()
    steps[-1].update(status="PASS", exit_code=0)
    result = classify_steps(steps, "strict")
    assert result["exit_code"] == 0
    assert result["production_readiness"] == "UNVERIFIED"
    assert not result["deployment_ready"]
    assert classify_steps([])["exit_code"] == 1


def test_cleanup_error_is_never_an_advisory():
    steps = evidence()
    next(step for step in steps if step["name"] == "server-cleanup").update(
        status="FAIL", exit_code=1, errors=["connect_ex=10035"])
    assert classify_steps(steps, deployment_output=WARNINGS)["local_rehearsal"]["failed_checks"] == ["server-cleanup"]


def test_cli_exit_codes_and_immutable_source(tmp_path):
    root = Path(__file__).resolve().parent
    log = tmp_path / "deployment.log"
    log.write_text(WARNINGS, encoding="utf-8")
    steps = evidence()
    steps[-1]["log"] = str(log.relative_to(root))
    report = tmp_path / "source.json"
    report.write_text(json.dumps({"steps": steps}), encoding="utf-8")
    original = report.read_bytes()
    for profile, expected in [("local", 0), ("strict", 1)]:
        proc = subprocess.run([sys.executable, "-B", str(root / "readiness.py"), str(report), "--profile", profile],
                              capture_output=True, text=True, timeout=10)
        assert proc.returncode == expected, proc.stderr
        result = json.loads(proc.stdout)
        assert result["exit_code"] == expected
        assert result["evidence_mode"] == "classification_of_existing_report_not_a_test_rerun"
    assert report.read_bytes() == original
    report.write_text("{}", encoding="utf-8")
    proc = subprocess.run([sys.executable, "-B", str(root / "readiness.py"), str(report)], capture_output=True, timeout=10)
    assert proc.returncode == 2


def test_log_path_must_stay_in_evidence_tree(tmp_path):
    steps = evidence()
    steps[-1]["log"] = "../outside.log"
    assert read_deployment_output(steps, tmp_path) is None

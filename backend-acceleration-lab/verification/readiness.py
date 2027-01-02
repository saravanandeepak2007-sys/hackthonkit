"""Classify recorded verification evidence without changing checks or results."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
DEVELOPMENT_DEPLOYMENT_CHECK = "django-deployment-check"
REQUIRED_LOCAL_CHECKS = frozenset({
    "versions", "fastapi-dependency-check", "fastapi-lock-check",
    "django-dependency-check", "django-lock-check", "js-tools-dependency-check",
    "supabase-cli-dependency-check", "loopback-access", "fastapi-tests",
    "mock-contract-regressions", "sqlmodel-tests", "django-tests", "django-system-check",
    "django-secure-deployment-tests", "loopback-servers", "client-generation",
    "schemathesis-schema-load", "typescript-compilation", "fetch-client-unit",
    "native-fetch-client", "git-worktree", "playwright", "schemathesis-original",
    "schemathesis-mock", "server-cleanup", "existing-files-preserved",
})
EXPECTED_LOCAL_WARNINGS = frozenset({
    "security.W004", "security.W008", "security.W009", "security.W012",
    "security.W016", "security.W018", "security.W020",
})


def deployment_diagnostic(step, output):
    """Only recognized warning-only output is advisory for a local rehearsal."""
    codes = sorted(set(re.findall(r"(?m)^\S+:\s+\(([^)]+)\)", output or "")))
    advisory = (
        step is not None and step.get("status") == "FAIL"
        and type(step.get("exit_code")) is int and step["exit_code"] == 1
        and bool(output) and "WARNINGS:" in output and bool(codes)
        and set(codes) <= EXPECTED_LOCAL_WARNINGS
        and not re.search(r"(?m)^(?:ERRORS|CRITICALS):|Traceback", output)
    )
    return {"name": DEVELOPMENT_DEPLOYMENT_CHECK,
            "status": step.get("status", "MISSING") if step else "MISSING",
            "warning_codes": codes, "expected_local_advisory": advisory,
            "log_available": output is not None,
            "log": step.get("log") if step else None}


def classify_steps(steps, profile="local", deployment_output=None):
    if profile not in {"local", "strict"}:
        raise ValueError("Unknown verification profile")
    if not isinstance(steps, list) or any(not isinstance(step, dict) for step in steps):
        raise ValueError("Expected a list of check result objects")

    issues = []
    by_name = {}
    for step in steps:
        name, status = step.get("name"), step.get("status")
        if not isinstance(name, str) or not name:
            issues.append("Check without a valid name")
            continue
        if name in by_name:
            issues.append(f"Duplicate check: {name}")
        by_name[name] = step
        if status not in {"PASS", "FAIL", "BLOCKED"}:
            issues.append(f"Unknown status for {name}: {status}")
        if "exit_code" in step:
            code = step["exit_code"]
            if type(code) is not int or (status == "PASS" and code != 0) or (status == "FAIL" and code == 0):
                issues.append(f"Inconsistent exit code for {name}")

    # The deployment diagnostic is required as evidence even when its expected
    # local warnings do not prevent rehearsal. Secure deployment tests are always mandatory.
    missing = sorted((REQUIRED_LOCAL_CHECKS | {DEVELOPMENT_DEPLOYMENT_CHECK}) - by_name.keys())
    diagnostic = deployment_diagnostic(by_name.get(DEVELOPMENT_DEPLOYMENT_CHECK), deployment_output)
    advisory_names = {DEVELOPMENT_DEPLOYMENT_CHECK} if diagnostic["expected_local_advisory"] else set()

    def outcome(excluded):
        failed = sorted({step.get("name", "<unnamed>") for step in steps
                         if step.get("name") not in excluded and step.get("status") not in {"PASS", "BLOCKED"}})
        blocked = sorted({step["name"] for step in steps
                          if step.get("name") not in excluded and step.get("status") == "BLOCKED"})
        status = "FAIL" if failed or missing or issues else "BLOCKED" if blocked else "PASS"
        return {"status": status, "failed_checks": failed, "blocked_checks": blocked,
                "missing_required_checks": missing}

    local = outcome(advisory_names)
    strict = outcome(set())
    selected = local if profile == "local" else strict
    return {
        "classification_version": 1,
        "verification_profile": profile,
        "verification_status": selected["status"],
        "exit_code": 0 if selected["status"] == "PASS" else 1,
        "functional_status": local["status"],  # preserve the existing local-status field
        "local_rehearsal_ready": local["status"] == "PASS",
        "local_rehearsal": local,
        "strict_verification": strict,
        "local_deployment_diagnostic": diagnostic,
        "classification_issues": issues,
        "raw_status_counts": dict(Counter(step.get("status", "MISSING") for step in steps)),
        "deployment_ready": False,
        "production_readiness": "UNVERIFIED",
    }


def read_deployment_output(steps, evidence_root=HERE):
    """Read only the diagnostic log within the declared verification evidence tree."""
    candidates = [step for step in steps if step.get("name") == DEVELOPMENT_DEPLOYMENT_CHECK]
    if len(candidates) != 1 or not isinstance(candidates[0].get("log"), str):
        return None
    root = Path(evidence_root).resolve()
    log = (root / candidates[0]["log"].replace("\\", "/")).resolve()
    if not log.is_relative_to(root):
        return None
    try:
        return log.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        return None


def main(argv=None):
    parser = argparse.ArgumentParser(description="Classify an existing report; do not rerun tests or alter its evidence")
    parser.add_argument("report", type=Path)
    parser.add_argument("--profile", choices=("local", "strict"), default="local")
    args = parser.parse_args(argv)
    try:
        payload = args.report.read_bytes()
        report = json.loads(payload)
        steps = report["steps"]
        if not isinstance(steps, list) or any(not isinstance(step, dict) for step in steps):
            raise ValueError("Malformed check results")
        result = classify_steps(steps, args.profile, read_deployment_output(steps))
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({"error": str(error), "production_readiness": "UNVERIFIED", "exit_code": 2}))
        return 2
    result.update({"evidence_mode": "classification_of_existing_report_not_a_test_rerun",
                   "source_report": str(args.report.resolve()),
                   "source_report_sha256": hashlib.sha256(payload).hexdigest(),
                   "source_completed_utc": report.get("completed_utc")})
    print(json.dumps(result, indent=2))
    return result["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())

"""Safe local verification. Writes only ignored reports and disposable test data."""

import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def python_for(name):
    return (
        ROOT
        / "starters"
        / name
        / ".venv"
        / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    )


def hygiene():
    # The sandbox and approved local run may use different Windows identities.
    # Scope trust to this explicitly selected repository for this command only.
    git = ["git", "-c", "safe.directory=" + str(ROOT)]
    candidates = (
        subprocess.check_output(
            git + ["ls-files", "-c", "-o", "--exclude-standard", "-z"], cwd=ROOT
        )
        .decode()
        .split("\0")
    )
    files = sorted(set(filter(None, candidates)))
    suspicious = []
    # Narrow indicators only. Do not print secret values. This is not a full secret audit.
    markers = [
        r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
        r"gh[pousr]_[A-Za-z0-9]{30,}",
        r"AKIA[A-Z0-9]{16}",
        r"github_pat_[A-Za-z0-9_]{40,}",
        r"(?i)authorization\s*[:=]\s*(?:basic|bearer)\s+[A-Za-z0-9_.+/=-]{16,}",
    ]
    for name in files:
        path = ROOT / name
        if (
            any(part in {".venv", "__pycache__"} for part in path.parts)
            or path.name in {".env", "auth.json", "credentials.json"}
            or path.suffix in {".db", ".sqlite3", ".pem", ".key"}
        ):
            suspicious.append(name)
        if path.is_file():
            content = path.read_text(encoding="utf-8", errors="replace")
            if any(re.search(pattern, content) for pattern in markers):
                suspicious.append(name)
    if suspicious:
        raise RuntimeError("Review possible sensitive files: " + ", ".join(suspicious))
    probes = [
        ".env",
        "starters/fastapi-lite/.env",
        "starters/django-crud/demo.sqlite3",
        ".venv/test",
        "tools/quality/.venv/test",
        "tools/node/node_modules/sample",
        "bruno/environments/local.bru",
        "reports/native.json",
        "auth.json",
        ".codex/sessions/example.jsonl",
        ".aws/credentials",
        "tools/node/.npmrc",
        ".pypirc",
        ".env.local",
        "config.local.json",
        "resources/level3/config.local.json",
        "backups/example.zip",
        "private.pfx",
    ]
    for probe in probes:
        if subprocess.run(git + ["check-ignore", "-q", probe], cwd=ROOT).returncode != 0:
            raise RuntimeError("Unsafe Git exclusion: " + probe)
    if (
        subprocess.run(
            git + ["check-ignore", "-q", "starters/fastapi-lite/.env.example"], cwd=ROOT
        ).returncode
        != 1
    ):
        raise RuntimeError("Example configuration should be included in Git")
    tracked = subprocess.check_output(git + ["ls-files"], cwd=ROOT, text=True).splitlines()
    print(
        f"PASS: {len(files)} Git candidate files checked; {len(tracked)} staged/tracked files. No matching secret indicators."
    )
    return {
        "candidates": len(files),
        "tracked": len(tracked),
        "scope": "Filename exclusions and narrow secret patterns; not an exhaustive audit",
    }


def main():
    results = []
    with tempfile.TemporaryDirectory(prefix="kit-verify-") as temp:
        env = dict(
            os.environ,
            DJANGO_SECRET_KEY=secrets.token_urlsafe(64),
            DJANGO_DB_PATH=str(Path(temp) / "django.sqlite3"),
        )
        fast = str(python_for("fastapi-lite"))
        django = str(python_for("django-crud"))
        commands = [
            ([fast, "-m", "pip", "check"], ROOT),
            ([django, "-m", "pip", "check"], ROOT),
            ([fast, "-m", "pytest", "-q"], ROOT / "starters/fastapi-lite"),
            ([django, "manage.py", "check"], ROOT / "starters/django-crud"),
            (
                [django, "manage.py", "makemigrations", "--check", "--dry-run"],
                ROOT / "starters/django-crud",
            ),
            ([django, "manage.py", "test", "--verbosity", "1"], ROOT / "starters/django-crud"),
            ([fast, "-m", "pytest", "tests", "-q"], ROOT),
            ([fast, "scripts/smoke.py"], ROOT),
        ]
        for command, cwd in commands:
            print("RUN:", subprocess.list2cmdline(command), flush=True)
            try:
                run = subprocess.run(
                    command, cwd=cwd, env=env, text=True, capture_output=True, timeout=180
                )
                output = run.stdout + run.stderr
                print(output, flush=True)
                results.append(
                    {
                        "command": command,
                        "cwd": str(cwd),
                        "exit_code": run.returncode,
                        "output": output,
                    }
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                results.append({"command": command, "exit_code": 1, "output": str(exc)})
        try:
            hygiene_result = hygiene()
        except Exception as exc:
            hygiene_result = {"error": str(exc)}
            results.append({"command": ["git-hygiene"], "exit_code": 1, "output": str(exc)})
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "results": results,
        "git_hygiene": hygiene_result,
        "not_tested": [
            "Actual Codex account switching",
            "GitHub backup",
            "Cloud integrations",
            "Mockoon and Bruno desktop UIs (CLI checks run separately via run_native.py)",
            "GitHub-hosted Actions",
            "Stitch frontend (not supplied)",
            "Production deployment/security audit",
        ],
    }
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports/verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    failures = sum(row["exit_code"] != 0 for row in results)
    print(f"Completed {len(results)} checks; {failures} failed. Report: reports/verification.json")
    return bool(failures)


if __name__ == "__main__":
    if "--hygiene-only" in sys.argv:
        result = hygiene()
        report_path = ROOT / "reports/verification.json"
        if report_path.exists():
            report = json.loads(report_path.read_text())
            old = [row for row in report["results"] if row["command"] == ["git-hygiene"]]
            report.setdefault("resolved_checks", []).extend(old)
            report["results"] = [
                row for row in report["results"] if row["command"] != ["git-hygiene"]
            ]
            report["git_hygiene"] = result
            report["hygiene_rechecked_at"] = datetime.now(timezone.utc).isoformat()
            report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    else:
        sys.exit(main())

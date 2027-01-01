"""Run check-only lint/format and security gates; preserve every Bandit finding."""

import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def finding_key(row):
    filename = row["filename"].replace(chr(92), "/").removeprefix("./")
    code = "\n".join(
        re.sub(r"^\d+\s+", "", line).rstrip() for line in row["code"].splitlines()
    ).strip()
    return (filename, row["test_id"], code)


def main():
    executable = (
        ROOT / "tools/quality/.venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    )
    report_dir = ROOT / "reports"
    report_dir.mkdir(exist_ok=True)
    results = []
    for name, args in [
        ("ruff", ["ruff", "check", "."]),
        ("format", ["ruff", "format", "--check", "."]),
    ]:
        result = subprocess.run(
            [str(executable), "-m", *args], cwd=ROOT, capture_output=True, text=True
        )
        (report_dir / (name + ".txt")).write_text(result.stdout + result.stderr, encoding="utf-8")
        print(name + ": exit " + str(result.returncode))
        results.append(
            {
                "name": name,
                "command": [str(executable), "-m", *args],
                "exit_code": result.returncode,
            }
        )
    targets = [
        "starters/fastapi-lite/app",
        "starters/django-crud/manage.py",
        "starters/django-crud/config",
        "starters/django-crud/records",
        "integrations",
        "packs",
        "scripts",
        "mocks",
    ]
    command = [
        str(executable),
        "-m",
        "bandit",
        "-q",  # Keep progress bars out of JSON when the scan exceeds 50 files.
        "-r",
        *targets,
        "-c",
        "pyproject.toml",
        "-f",
        "json",
    ]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    (report_dir / "bandit.json").write_text(result.stdout, encoding="utf-8")
    if result.returncode not in (0, 1):
        raise RuntimeError("Bandit failed to execute: " + result.stderr)
    scan = json.loads(result.stdout)
    reviews = json.loads((ROOT / "tools/quality/bandit-reviewed.json").read_text())
    accepted = Counter(finding_key(row) for row in reviews if row["reason"].strip())
    unreviewed = []
    for row in scan["results"]:
        key = finding_key(row)
        if row["issue_severity"] != "LOW" or accepted[key] == 0:
            unreviewed.append(row)
        else:
            accepted[key] -= 1
    failed = bool(scan["errors"] or unreviewed)
    results.append(
        {
            "name": "bandit",
            "command": command,
            "scanner_exit_code": result.returncode,
            "exit_code": int(failed),
            "findings": len(scan["results"]),
            "reviewed_low_findings": len(scan["results"]) - len(unreviewed),
            "unreviewed": len(unreviewed),
        }
    )
    print(
        f"Bandit: {len(scan['results'])} findings; {len(unreviewed)} require review; {len(scan['errors'])} scan errors"
    )
    (report_dir / "quality.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    return int(any(row["exit_code"] for row in results))


if __name__ == "__main__":
    sys.exit(main())

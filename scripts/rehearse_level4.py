"""Measure local acceptance runs or summarize a separate, human-recorded trial."""

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = {
    "crud": ("test_level4_projects.py::test_generated_django", "loopback Django and SQLite"),
    "ai": ("test_level4_features.py::test_ai_rehearsal", "mock Ollama transport"),
    "iot": (
        "test_level4_features.py::test_iot_rehearsal",
        "synthetic MQTT, local SQLite and SSE frames",
    ),
}
GATES = ("fresh_start", "accepted_output", "rejected_input", "recovered", "isolated")


def team_totals(record):
    """Elapsed time includes waiting. Sum non-overlapping intervals per person."""
    elapsed = record["elapsed_seconds"]
    if type(elapsed) is not int or elapsed <= 0 or record["scenario"] not in SCENARIOS:
        raise ValueError("Invalid elapsed time or scenario")
    if record["mode"] not in ("baseline", "toolkit"):
        raise ValueError("Unknown trial mode")
    checks = record["checks"]
    if set(checks) != set(GATES) or any(type(checks[k]) is not bool for k in GATES):
        raise ValueError("Record every acceptance check")
    work = record["work"]
    if not isinstance(work, dict) or not work or not set(work) <= set("ABCD"):
        raise ValueError("Use anonymous participants A through D")
    person_seconds = 0
    for shifts in work.values():
        if not isinstance(shifts, list) or not shifts:
            raise ValueError("Missing work interval")
        previous = 0
        for start, end in shifts:
            if (
                type(start) is not int
                or type(end) is not int
                or not previous <= start < end <= elapsed
            ):
                raise ValueError("Invalid, unsorted or overlapping interval")
            person_seconds += end - start
            previous = end
    return {
        "scenario": record["scenario"],
        "mode": record["mode"],
        "elapsed_seconds": elapsed,
        "participants": len(work),
        "person_seconds": person_seconds,
        "accepted": all(checks.values()),
        "evidence": "user-recorded",
    }


class Measurements:
    def __init__(self, scenarios):
        self.targets = {SCENARIOS[s][0]: s for s in scenarios}
        self.rows = {s: {"evidence": SCENARIOS[s][1], "phases": {}} for s in scenarios}

    def pytest_runtest_logreport(self, report):
        scenario = self.targets.get(report.nodeid.split("/")[-1])
        if scenario:
            phases = self.rows[scenario]["phases"]
            phases[report.when] = {"seconds": report.duration, "outcome": report.outcome}

    def results(self):
        for row in self.rows.values():
            phases = row["phases"]
            row["passed"] = set(phases) == {"setup", "call", "teardown"} and all(
                p["outcome"] == "passed" for p in phases.values()
            )
            row["test_seconds"] = round(sum(p["seconds"] for p in phases.values()), 4)
        return self.rows


def run(scenarios):
    import pytest

    sys.path.insert(0, str(ROOT))
    start = datetime.now(UTC)
    clock = perf_counter()
    measurements = Measurements(scenarios)
    targets = [
        str(ROOT / "tests" / target.split("::")[0]) + "::" + target.split("::")[1]
        for target in measurements.targets
    ]
    status = pytest.main(["-q", "--tb=short", *targets], plugins=[measurements])
    rows = measurements.results()
    passed = status == 0 and all(r["passed"] for r in rows.values())
    result = {
        "started_utc": start.isoformat(),
        "machine_wall_seconds": round(perf_counter() - clock, 4),
        "scenarios": rows,
        "passed": passed,
        "team_person_seconds": None,
    }
    directory = ROOT / "reports"
    directory.mkdir(exist_ok=True)
    receipt = directory / ("rehearsal-" + start.strftime("%Y%m%dT%H%M%S%fZ") + ".json")
    with receipt.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
    for name, row in rows.items():
        print(
            name,
            "PASS" if row["passed"] else "INCOMPLETE",
            row["test_seconds"],
            "s",
            row["evidence"],
        )
    print("Machine wall seconds", result["machine_wall_seconds"], "Receipt", receipt)
    return 0 if passed else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--scenario", choices=SCENARIOS)
    mode.add_argument("--team-log", type=Path)
    args = parser.parse_args()
    if args.team_log:
        try:
            result = team_totals(json.loads(args.team_log.read_bytes()))
        except (OSError, ValueError, KeyError, TypeError):
            parser.error("Check the team log format, acceptance checks and time intervals")
        print(json.dumps(result, indent=2))
        return 0 if result["accepted"] else 1
    return run([args.scenario] if args.scenario else list(SCENARIOS))


if __name__ == "__main__":
    raise SystemExit(main())

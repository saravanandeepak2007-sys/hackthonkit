from types import SimpleNamespace

import pytest

from scripts.rehearse_level4 import GATES, Measurements, team_totals


def trial():
    return dict(
        scenario="crud",
        mode="toolkit",
        elapsed_seconds=60,
        checks=dict.fromkeys(GATES, True),
        work={"A": [[0, 15], [30, 60]], "B": [[5, 55]]},
    )


def test_team_time_separates_elapsed_and_overlapping_labor():
    record = trial()
    result = team_totals(record)
    assert result["accepted"] and result["elapsed_seconds"] == 60
    assert result["person_seconds"] == 95
    record["checks"]["isolated"] = False
    assert not team_totals(record)["accepted"]


@pytest.mark.parametrize("bad", [[[1, 5], [4, 6]], [[0, 61]], [[True, 4]], [[-1, 2]], [], [[2, 2]]])
def test_reject_invalid_effort(bad):
    with pytest.raises(ValueError):
        team_totals(dict(trial(), work={"A": bad}))


def test_skipped_or_partial_measurements_do_not_pass():
    monitor = Measurements(["ai", "crud"])
    for stage in ("setup", "call", "teardown"):
        monitor.pytest_runtest_logreport(
            SimpleNamespace(
                nodeid="tests/test_level4_features.py::test_ai_rehearsal",
                when=stage,
                duration=1,
                outcome="skipped" if stage == "call" else "passed",
            )
        )
    result = monitor.results()
    assert result["ai"]["test_seconds"] == 3 and not result["ai"]["passed"]
    assert not result["crud"]["passed"]

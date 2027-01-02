import os
from pathlib import Path
import subprocess
import sys


def test_drf_crud_and_persistence_across_four_processes(tmp_path):
    env = {**os.environ, "LAB_TEST_DB": str(tmp_path / "drf.sqlite3")}
    for phase in ["create", "reopen-update", "reopen-delete", "reopen-empty"]:
        result = subprocess.run([sys.executable, str(Path(__file__).with_name("django_probe.py")), phase],
                                env=env, capture_output=True, text=True, timeout=45)
        print(result.stdout)
        assert result.returncode == 0, result.stdout + result.stderr

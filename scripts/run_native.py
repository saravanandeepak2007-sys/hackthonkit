"""Run native integration with the starter interpreter; no shell or credentials in arguments."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    executable = (
        ROOT
        / "starters/fastapi-lite/.venv"
        / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    )
    sys.exit(
        subprocess.run(
            [str(executable), str(ROOT / "scripts/native_tools.py")], cwd=ROOT
        ).returncode
    )

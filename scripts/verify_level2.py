"""Run the complete local Level 2 checks with explicit failure propagation."""

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    results = []
    for script in ["quality.py", "verify.py", "run_native.py"]:
        result = subprocess.run([sys.executable, str(ROOT / "scripts" / script)], cwd=ROOT)
        results.append({"command": ["python", "scripts/" + script], "exit_code": result.returncode})
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports/level2.json").write_text(
        json.dumps(
            {"timestamp": datetime.now(timezone.utc).isoformat(), "results": results}, indent=2
        ),
        encoding="utf-8",
    )
    sys.exit(int(any(row["exit_code"] for row in results)))

"""Explicit contract export. Verification never silently updates the contract."""

import json
import sys
from pathlib import Path

from build_mock_contract import build

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "starters" / "fastapi-lite"))
from app.main import app

target = ROOT / "api" / "openapi.json"
target.parent.mkdir(exist_ok=True)
target.write_text(json.dumps(app.openapi(), indent=2) + "\n", encoding="utf-8")
print(target)

# Keep the mock contract aligned with all exported routes.
(ROOT / "mocks/openapi.json").write_text(json.dumps(build(), indent=2) + "\n", encoding="utf-8")

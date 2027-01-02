import json
from pathlib import Path
import sys
from api import app

target = Path(sys.argv[1])
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(app.openapi(), indent=2) + "\n", encoding="utf-8")
print("PASS OpenAPI export from FastAPI app.openapi() (no HTTP transport)")

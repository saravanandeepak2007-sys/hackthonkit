import json
from pathlib import Path
import sys
import schemathesis

raw = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
schema = schemathesis.openapi.from_dict(raw)
for path, methods in raw["paths"].items():
    for method in methods:
        assert schema[path][method] is not None
print("PASS Schemathesis loads all 6 OpenAPI operations; HTTP response testing is a separate check")

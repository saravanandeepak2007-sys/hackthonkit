"""Import OpenAPI with the native CLI, then apply deterministic synthetic scenario rules."""

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from native_env import native_env

ROOT = Path(__file__).resolve().parents[1]


def main():
    node = shutil.which("node")
    if node is None:
        raise RuntimeError("Node.js is required.")
    cli = ROOT / "tools/node/node_modules/@mockoon/cli/bin/run.js"
    with tempfile.TemporaryDirectory(prefix="kit-mock-import-") as directory:
        target = Path(directory) / "import.json"
        subprocess.run(
            [
                node,
                str(cli),
                "import",
                "--input",
                str(ROOT / "mocks/openapi.json"),
                "--output",
                str(target),
                "--disable-external-refs",
            ],
            check=True,
            capture_output=True,
            env=native_env(),
            timeout=120,
        )
        environment = json.loads(target.read_text())
    contract = json.loads((ROOT / "mocks/openapi.json").read_text())
    fixtures = json.loads((ROOT / "mocks/scenarios.json").read_text())
    scenarios = {row["status"]: name for name, row in fixtures.items()}
    environment.update(hostname="127.0.0.1", port=4010, proxyMode=False, cors=False)
    for route in environment["routes"]:
        path = "/" + re.sub(r":(\w+)", r"{\1}", route["endpoint"])
        operation = contract["paths"][path][route["method"]]
        for response in route["responses"]:
            status = response["statusCode"]
            template = operation["responses"][str(status)]
            body = template.get("content", {}).get("application/json", {}).get("example")
            response["body"] = "" if status == 204 else json.dumps(body)
            response["disableTemplating"] = True
            response["default"] = status < 300
            response["rules"] = (
                []
                if status < 300
                else [
                    {
                        "target": "query",
                        "modifier": "scenario",
                        "value": scenarios.get(status, "unavailable"),
                        "invert": False,
                        "operator": "equals",
                    }
                ]
            )
    (ROOT / "mocks/mockoon.json").write_text(
        json.dumps(environment, indent=2) + "\n", encoding="utf-8"
    )
    print("Saved localhost-only native Mockoon environment; templating and proxying disabled.")


if __name__ == "__main__":
    main()

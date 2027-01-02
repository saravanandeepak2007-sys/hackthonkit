import importlib.metadata as metadata
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tool_paths

lab = Path(__file__).resolve().parents[1]
data = {"python": platform.python_version(), "platform": platform.platform(), "packages": {}}
for name in ["fastapi", "sqlmodel", "sqlalchemy", "pydantic", "starlette", "uvicorn", "schemathesis", "pytest"]:
    data["packages"][name] = metadata.version(name)
django = subprocess.check_output([str(tool_paths.python("django-lab")), "-c",
    "import importlib.metadata as m,json; print(json.dumps({n:m.version(n) for n in ['django','djangorestframework','pytest','pytest-django']}))"], text=True)
data["packages"].update(json.loads(django))
for name, command in {
    "uv": ["uv", "--version"], "git": ["git", "--version"], "node": ["node", "--version"],
    "npm": [tool_paths.command("npm"), "--version"], "codex": [tool_paths.command("codex"), "--version"],
    "playwright": [str(tool_paths.node_bin("js-tools", "playwright")), "--version"],
    "typescript": [str(tool_paths.node_bin("js-tools", "tsc")), "--version"],
    "supabase": [str(tool_paths.node_bin("supabase-cli", "supabase")), "--version"],
}.items():
    command[0] = shutil.which(command[0]) or command[0]
    data[name] = subprocess.check_output(command, text=True, stderr=subprocess.STDOUT).strip()
print(json.dumps(data, indent=2))

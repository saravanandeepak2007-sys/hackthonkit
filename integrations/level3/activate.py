"""Preview or export approved resources. Never install packages or contact services."""

import argparse
import json
import keyword
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / "resources/level3"
HTTP = ("httpx", "anyio", "certifi", "httpcore", "h11", "idna", "typing-extensions")
# Source module, additional source dependencies, optional wheel requirements.
PROFILES = {
    "postgres": ("postgres", (), ("psycopg", "psycopg-binary", "typing-extensions", "tzdata")),
    "httpx": ("httpx_client", (), HTTP),
    "supabase": ("supabase", ("httpx_client",), HTTP),
    "ollama": ("ollama", ("httpx_client",), HTTP),
    "mqtt": ("mqtt", ("twin",), ("paho-mqtt",)),
    "websocket": ("socket_state", ("twin",), ("websockets",)),
    "redis": ("cache", (), ("redis",)),
    "twin": ("twin", (), ()),
    "openusd": ("openusd", ("twin",), ("usd-core",)),
}


def plan(resources):
    selected = sorted(set(resources))
    if not selected or set(selected) - PROFILES.keys():
        raise ValueError("Choose supported resource IDs")
    pins = {}
    for line in (DATA / "wheels.lock").read_text(encoding="ascii").splitlines():
        if not re.fullmatch(r"[a-z0-9-]+==[0-9]+(?:\.[0-9]+)+ --hash=sha256:[a-f0-9]{64}", line):
            raise ValueError("Invalid wheel lock")
        key = line.split("==")[0]
        if key in pins:
            raise ValueError("Duplicate wheel pin")
        pins[key] = line
    modules = {"__init__", "common"}
    wheels = set()
    for key in selected:
        module, deps, packages = PROFILES[key]
        modules.update([module, *deps])
        wheels.update(packages)
    return {
        "resources": selected,
        "modules": sorted(modules),
        "pins": [pins[n] for n in sorted(wheels)],
    }


def export(resources, destination, *, approved=False):
    if not approved:
        raise PermissionError("Architecture and export approval required")
    request = plan(resources)
    dest = Path(destination).resolve()
    if (
        dest.is_relative_to(ROOT)
        or not dest.name.isidentifier()
        or keyword.iskeyword(dest.name)
        or not dest.parent.is_dir()
    ):
        raise ValueError("Choose a new Python package in an existing project outside the toolkit")
    files = {n + ".py": (HERE / (n + ".py")).read_bytes() for n in request["modules"]}
    if "twin" in request["modules"]:
        for name in ["state.schema.json", "state.example.json"]:
            files[name] = (DATA / name).read_bytes()
    examples = json.loads((DATA / "config.example.json").read_text(encoding="utf-8"))
    configs = {n: examples[n] for n in request["resources"]}
    files["config.example.json"] = (json.dumps(configs, indent=2) + "\n").encode()
    files["requirements.lock"] = "".join(line + "\n" for line in request["pins"]).encode()
    files[".gitignore"] = b".venv/\n__pycache__/\n.env\n.env.*\nconfig.local.json\n*.key\n*.pem\n"
    dest.mkdir(exist_ok=False)
    for name, body in files.items():
        with (dest / name).open("xb") as stream:
            stream.write(body)
    return request


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("resources", nargs="+", choices=sorted(PROFILES))
    parser.add_argument("--destination", type=Path)
    parser.add_argument("--approved-export", action="store_true")
    args = parser.parse_args()
    if args.approved_export != bool(args.destination):
        parser.error("Supply both --approved-export and --destination, or neither for preview")
    try:
        result = (
            export(args.resources, args.destination, approved=True)
            if args.approved_export
            else plan(args.resources)
        )
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

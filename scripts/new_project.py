"""Copy a tested foundation without runtime data. Refuse existing destinations."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def starter_files(starter):
    inventory = json.loads((ROOT / "resources/level4/starters.json").read_text(encoding="utf-8"))
    if starter not in inventory:
        raise ValueError("Unknown starter")
    source = ROOT / "starters" / starter
    files = {}
    for relative in inventory[starter]:
        file = source / relative
        if (
            Path(relative).is_absolute()
            or ".." in Path(relative).parts
            or not file.resolve().is_relative_to(source)
            or file.resolve() != file
        ):
            raise ValueError("Unsafe starter file")
        files[relative] = file.read_bytes()
    files[".gitignore"] = (ROOT / ".gitignore").read_bytes()
    files["AGENTS.md"] = (
        "# Derived Python backend\n\n"
        "Read README.md for local setup and tests. This is a copied foundation; record the approved project architecture, API contract and module owners before implementing project features.\n\n"
        "Budget: zero additional spending. Protect credentials and owner permissions; use established security libraries. Keep environment files, databases and virtual environments out of Git.\n\n"
        "Run documented tests and report actual results, blocked checks and architecture deviations. Do not silently change contracts. Do not commit, push, deploy or enable billing without authorization.\n"
    ).encode()
    if starter == "django-crud":
        files["init_env.py"] = (ROOT / "scripts/init_django_env.py").read_bytes()
    return files


def create(starter, destination):
    destination = Path(destination).resolve()
    files = starter_files(starter)
    if destination.is_relative_to(ROOT / "starters" / starter):
        raise ValueError("Destination must be outside the source starter")
    destination.mkdir(parents=True, exist_ok=False)
    for relative, body in files.items():
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(body)
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--starter", choices=["fastapi-lite", "django-crud"], required=True)
    parser.add_argument("--destination", required=True)
    args = parser.parse_args()
    print(create(args.starter, args.destination))

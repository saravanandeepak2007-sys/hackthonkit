"""Copy a tested foundation without runtime data. Refuse existing destinations."""

import argparse
import json
from pathlib import Path

if __package__:
    from .export_source import read_source
else:
    from export_source import read_source

ROOT = Path(__file__).absolute().parents[1]


def starter_files(starter):
    inventory = json.loads(read_source(ROOT, ROOT / "resources/level4/starters.json"))
    if starter not in inventory:
        raise ValueError("Unknown starter")
    source = ROOT / "starters" / starter
    files = {}
    for relative in inventory[starter]:
        file = source / relative
        if Path(relative).is_absolute() or ".." in Path(relative).parts:
            raise ValueError("Unsafe starter file")
        files[relative] = read_source(source, file)
    files[".gitignore"] = read_source(ROOT, ROOT / ".gitignore")
    files["AGENTS.md"] = (
        "# Derived Python backend\n\n"
        "Read README.md for local setup and tests. This is a copied foundation; record the approved project architecture, API contract and module owners before implementing project features.\n\n"
        "Budget: zero additional spending. Protect credentials and owner permissions; use established security libraries. Keep environment files, databases and virtual environments out of Git.\n\n"
        "Run documented tests and report actual results, blocked checks and architecture deviations. Do not silently change contracts. Do not commit, push, deploy or enable billing without authorization.\n"
    ).encode()
    if starter == "django-crud":
        files["init_env.py"] = read_source(ROOT, ROOT / "scripts/init_django_env.py")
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

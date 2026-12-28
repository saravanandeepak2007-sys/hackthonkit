"""Copy a tested foundation without runtime data. Refuse existing destinations."""

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def create(starter, destination):
    destination = Path(destination).resolve()
    source = ROOT / "starters" / starter
    if destination.exists():
        raise FileExistsError("Destination already exists; nothing overwritten")
    if source == destination or source in destination.parents:
        raise ValueError("Destination must be outside the source starter")
    ignore = shutil.ignore_patterns(
        ".venv",
        ".env",
        ".env.*",
        "*.sqlite*",
        "*.db*",
        "__pycache__",
        ".pytest_cache",
        ".git",
        "*.log",
    )

    def filtered(directory, names):
        excluded = set(ignore(directory, names))
        excluded.discard(".env.example")
        return excluded

    shutil.copytree(source, destination, ignore=filtered)
    shutil.copy2(ROOT / ".gitignore", destination / ".gitignore")
    (destination / "AGENTS.md").write_text(
        "# Derived Python backend\n\n"
        "Read README.md for local setup and tests. This is a copied foundation; record the approved project architecture, API contract and module owners before implementing project features.\n\n"
        "Budget: zero additional spending. Protect credentials and owner permissions; use established security libraries. Keep environment files, databases and virtual environments out of Git.\n\n"
        "Run documented tests and report actual results, blocked checks and architecture deviations. Do not silently change contracts. Do not commit, push, deploy or enable billing without authorization.\n",
        encoding="utf-8",
    )
    # Keep Django setup independent of the parent toolkit after copying.
    if starter == "django-crud":
        shutil.copy2(ROOT / "scripts" / "init_django_env.py", destination / "init_env.py")
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--starter", choices=["fastapi-lite", "django-crud"], required=True)
    parser.add_argument("--destination", required=True)
    args = parser.parse_args()
    print(create(args.starter, args.destination))

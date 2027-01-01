"""Preview or assemble an approved, standalone backend from local source files."""

import argparse
import json
import os
import re
from pathlib import Path, PureWindowsPath

if __package__:
    from .new_project import ROOT, starter_files
else:
    from new_project import ROOT, starter_files


def manifests():
    return json.loads((ROOT / "resources/level4/packs.json").read_text(encoding="utf-8"))


def resolve(starter, requested):
    registry = manifests()
    selected = []
    visiting = set()

    def visit(name):
        if name in selected:
            return
        if name in visiting:
            raise ValueError("Cyclic pack dependency")
        if name not in registry or starter not in registry[name]["starters"]:
            raise ValueError(f"Unsupported pack {name} for {starter}")
        visiting.add(name)
        for dependency in registry[name]["requires"]:
            visit(dependency)
        visiting.remove(name)
        selected.append(name)

    unknown = set(requested) - registry.keys()
    if unknown:
        raise ValueError(f"Unsupported packs: {sorted(unknown)}")
    for name in registry:
        if name in requested:
            visit(name)
    for name in selected:
        if set(registry[name]["conflicts"]).intersection(selected):
            raise ValueError(f"Incompatible pack selection for {name}")
    # Export the resolved set in registry order, including implicit dependencies.
    return {name: spec for name, spec in registry.items() if name in selected}


def pins(locks):
    versions = {}
    for lock in locks:
        for pin in lock.decode("ascii").splitlines():
            match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([A-Za-z0-9_.+-]+)", pin)
            if not match:
                raise ValueError("Expected an exact dependency pin")
            name = re.sub(r"[-_.]+", "-", match[1]).lower()
            if versions.setdefault(name, match[2]) != match[2]:
                raise ValueError(f"Conflicting pins for {name}")
    return versions


def replace_setup(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Review changed starter instructions for {old!r}")
    return text.replace(old, new)


def assemble(starter, requested):
    files = starter_files(starter)
    packs = resolve(starter, requested)
    notes = []
    if starter == "fastapi-lite":
        files["contracts/starter.json"] = (ROOT / "api/openapi.json").read_bytes()
    outputs = {key.casefold() for key in files} | {"selection.json"}
    for name, spec in packs.items():
        shared = spec.get("shared_files", {})
        for relative in [*spec["files"], *shared]:
            path = PureWindowsPath(relative)
            if path.drive or path.root or ".." in path.parts or path.as_posix() != relative:
                raise ValueError("Unsafe pack path")
            if any(
                relative.casefold() == prior
                or relative.casefold().startswith(prior + "/")
                or prior.startswith(relative.casefold() + "/")
                for prior in outputs
            ):
                raise ValueError(f"Duplicate export {relative}")
            source = (
                ROOT / shared[relative] if relative in shared else ROOT / "packs" / name / relative
            )
            if (
                source.resolve() != source
                or not source.is_relative_to(ROOT)
                or not source.is_file()
            ):
                raise ValueError(f"Missing or linked pack source {relative}")
            files[relative] = source.read_bytes()
            outputs.add(relative.casefold())
        notes.append((ROOT / "packs" / name / "README.md").read_text(encoding="utf-8"))
    if starter == "fastapi-lite" and "database" in packs:
        config = files["pytest.ini"].decode("utf-8")
        files["pytest.ini"] = replace_setup(
            config, "testpaths = tests", "testpaths = tests test_recovery.py"
        ).encode()
    if "auth" in packs:
        urls = files["config/urls.py"].decode().splitlines()
        urls[urls.index("from django.urls import path")] = "from django.urls import include, path"
        urls.insert(
            urls.index("urlpatterns = [") + 1,
            '    path("dashboard/", include("records.dashboard")),',
        )
        files["config/urls.py"] = ("\n".join(urls) + "\n").encode()
    dependencies = pins(
        [files["requirements.lock"]] + [files[p["lock"]] for p in packs.values() if p.get("lock")]
    )
    summary = {
        "starter": starter,
        "packs": list(packs),
        "evidence": {key: value["evidence"] for key, value in packs.items()},
        "purpose": {key: value["purpose"] for key, value in packs.items()},
        "dependency_pins": dependencies,
        "review": [
            "Exact pin conflicts checked. Review transitive compatibility before installing.",
            "Use only synthetic data for local demos. No installation or provisioning performed.",
        ],
    }
    files["selection.json"] = (json.dumps(summary, indent=2) + "\n").encode()
    original = files["README.md"].decode("utf-8").replace("\r\n", "\n")
    if starter == "django-crud":
        files[".env.example"] = files[".env.example"].replace(
            b"../../scripts/init_django_env.py", b"init_env.py"
        )
        original = replace_setup(
            original, "python ../../scripts/init_django_env.py", "python init_env.py"
        )
        if "auth" in packs:
            original = replace_setup(
                original, r".\.venv\Scripts\python.exe manage.py createsuperuser" + "\n", ""
            )
            original = replace_setup(original, "8001 --insecure", "8001 --noreload")
            original = replace_setup(
                original,
                "`--insecure` serves local admin static assets only during the development demo; it does not make this server production-ready.",
                "The dashboard uses inline local assets. Configure admin static files separately if needed.",
            )
            original = replace_setup(
                original,
                "createsuperuser requests your chosen credentials interactively.",
                "admin access is optional and separate from dashboard accounts.",
            )
        original = replace_setup(
            original,
            "On the prepared laptop, .env and database migrations already exist.",
            "This copy contains no credentials or databases.",
        )
    if "alembic" in packs:
        original = replace_setup(
            original,
            "install -r requirements.lock",
            "install -r requirements.lock -r requirements-alembic.lock",
        )
        original = replace_setup(
            original, "python.exe -m app.manage init-db", "python.exe -m alembic upgrade head"
        )
        original = replace_setup(original, "uvicorn app.main:app", "uvicorn app.migrated:app")
        original = replace_setup(
            original,
            "app.manage create-user --username",
            "app.manage create-user --existing-schema --username",
        )
    elif "foundation" in packs:
        original = replace_setup(original, "uvicorn app.main:app", "uvicorn app.foundation:app")
    start = (
        "# Selected packs\n\n"
        + (", ".join(packs) or "Starter only")
        + "\n\nRead selection.json and review dependencies before setup. Run commands from this directory.\n\n"
    )
    files["README.md"] = (start + "\n\n".join([*notes, original])).encode()
    return summary, files


def generate(starter, packs, destination, *, approved=False):
    path = Path(destination).absolute()
    if os.path.lexists(path):
        raise FileExistsError("Destination already exists")
    path = path.resolve()
    if not path.parent.is_dir() or path.is_relative_to(ROOT):
        raise ValueError("Use an absent destination in an existing directory outside the toolkit")
    summary, files = assemble(starter, packs)
    if approved:
        path.mkdir(exist_ok=False)
        for relative, data in files.items():
            target = path / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(data)
    return {**summary, "destination": str(path), "files": sorted(files), "created": approved}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--starter", required=True, choices=["fastapi-lite", "django-crud"])
    parser.add_argument("--packs", nargs="+", default=[])
    parser.add_argument("--destination", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preview", action="store_true")
    mode.add_argument(
        "--approved", action="store_true", help="Confirm architecture and export approval"
    )
    args = parser.parse_args()
    try:
        result = generate(args.starter, args.packs, args.destination, approved=args.approved)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

"""Check this generated project's selected pins without installing packages."""

import json
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path


def main():
    selection = Path(__file__).with_name("selection.json")
    if not selection.is_file():
        raise SystemExit("Run check_dependencies.py inside a generated project")
    info = json.loads(selection.read_bytes())
    failed = False
    for package, required in sorted(info["dependency_pins"].items()):
        try:
            installed = version(package)
        except PackageNotFoundError:
            print(f"Missing {package}=={required}")
            failed = True
        else:
            if installed != required:
                print(f"Expected {package}=={required}, found {installed}")
                failed = True
    if failed:
        print("Review the selected locks before installing:", *info["dependency_locks"])
        return 1
    print("All selected versions match. Run pip check and test the selected integrations.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

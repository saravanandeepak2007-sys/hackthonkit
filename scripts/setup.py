"""Install only repository-local environments. Existing environments are reused."""

import argparse
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def interpreter(folder):
    return folder / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--starter", choices=["all", "fastapi-lite", "django-crud"], default="all")
    parser.add_argument(
        "--wheelhouse", type=Path, help="Optional predownloaded wheels; disables network access"
    )
    args = parser.parse_args()
    failures = []
    for name in ["fastapi-lite", "django-crud"] if args.starter == "all" else [args.starter]:
        folder = ROOT / "starters" / name
        try:
            executable = interpreter(folder)
            if not executable.exists():
                venv.EnvBuilder(with_pip=True).create(folder / ".venv")
            command = [
                str(executable),
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "-r",
                str(folder / "requirements.lock"),
            ]
            if args.wheelhouse:
                command += ["--no-index", "--find-links", str(args.wheelhouse.resolve())]
            subprocess.run(command, check=True)
            subprocess.run([str(executable), "-m", "pip", "check"], check=True)
        except (OSError, subprocess.CalledProcessError) as error:
            failures.append(name)
            print(f"{name} setup failed: {error}", file=sys.stderr)
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())

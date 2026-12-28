"""Install pinned quality tools and optionally the repository-local native API CLIs."""

import argparse
import os
import shutil
import subprocess
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--native", action="store_true", help="Also install Mockoon and Bruno from npm lock"
    )
    args = parser.parse_args()
    folder = ROOT / "tools/quality"
    python = folder / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.exists():
        venv.EnvBuilder(with_pip=True).create(folder / ".venv")
    subprocess.run(
        [
            str(python),
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "-r",
            str(folder / "requirements.lock"),
        ],
        check=True,
    )
    subprocess.run([str(python), "-m", "pip", "check"], check=True)
    if args.native:
        npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
        if npm is None:
            raise RuntimeError("Install a supported Node.js runtime before using --native.")
        subprocess.run(
            [
                npm,
                "ci",
                "--ignore-scripts",
                "--no-fund",
                "--cache",
                str(ROOT / "reports/npm-cache"),
            ],
            cwd=ROOT / "tools/node",
            check=True,
        )


if __name__ == "__main__":
    main()

"""Pass only runtime settings to the local API tools."""

import hashlib
import json
import os
from pathlib import Path


def native_env():
    keys = {
        "SYSTEMROOT",
        "WINDIR",
        "PATH",
        "PATHEXT",
        "COMSPEC",
        "TEMP",
        "TMP",
        "TMPDIR",
        "HOME",
        "USERPROFILE",
        "LOCALAPPDATA",
        "APPDATA",
        "LANG",
        "LC_ALL",
    }
    env = {key: value for key, value in os.environ.items() if key.upper() in keys}
    env.update(NO_COLOR="1", NO_PROXY="127.0.0.1,localhost")
    return env


def copy_reviewed_inputs(source, destination):
    """Copy only reviewed CLI inputs, independent of local collections and profiles."""
    manifest = Path(__file__).resolve().parents[1] / "tools/node/reviewed-fixtures.json"
    for relative, expected in json.loads(manifest.read_bytes()).items():
        path = source / relative
        if (
            path.resolve() != path
            or not path.is_relative_to(source)
            or not relative.startswith(("mocks/", "bruno/"))
        ):
            raise ValueError("Unsafe native tool input")
        data = path.read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"Unreviewed native tool input: {relative}")
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(data)

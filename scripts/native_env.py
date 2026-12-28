"""Pass only runtime settings to the local API tools."""

import os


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

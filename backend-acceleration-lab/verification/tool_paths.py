"""Locate installed tools without installing packages or changing environments."""
import os
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
# Explicit opt-in reuse of installed environments. Fixtures/results stay in LAB.
TOOLS = Path(os.environ.get('LAB_TOOLS_ROOT', str(LAB))).expanduser().resolve()
WINDOWS = os.name == 'nt'


def python(project):
    return TOOLS / project / '.venv' / ('Scripts/python.exe' if WINDOWS else 'bin/python')


def executable(project, name):
    return TOOLS / project / '.venv' / ('Scripts' if WINDOWS else 'bin') / (name + '.exe' if WINDOWS else name)


def node_bin(project, name):
    return TOOLS / project / 'node_modules/.bin' / (name + '.cmd' if WINDOWS else name)


def command(name):
    return name + '.cmd' if WINDOWS and name in {'npm', 'codex'} else name

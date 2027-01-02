"""Cleanup must prove closure and must detect a real listener before stopping it."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace

import pytest
import process_cleanup as cleanup

HEADER = "Active Connections\n  Proto  Local Address  Foreign Address  State  PID\n"


@pytest.mark.parametrize("address", ["127.0.0.1", "0.0.0.0", "[::]", "[::ffff:127.0.0.1]"])
def test_all_loopback_and_wildcard_listeners_detected(address):
    rows = HEADER + f" TCP {address}:51234 0.0.0.0:0 LISTENING 123\n"
    assert cleanup.parse_windows_listeners(rows, 51234)[0]["pid"] == 123


def test_closed_port_ignores_timewait_udp_and_other_ports():
    rows = HEADER + " TCP 127.0.0.1:51234 127.0.0.1:1234 TIME_WAIT 0\n TCP 0.0.0.0:1234 0.0.0.0:0 LISTENING 99\n UDP 0.0.0.0:51234 *:* 123\n"
    assert cleanup.parse_windows_listeners(rows, 51234) == []


@pytest.mark.parametrize("output", ["", "access denied", HEADER + " TCP malformed row",
    HEADER + " TCP 0.0.0.0:51234 0.0.0.0:0 UNKNOWN 123",
    HEADER + " TCP malformed 0.0.0.0:0 LISTENING 123"])
def test_ambiguous_table_is_not_closed(output):
    with pytest.raises(cleanup.CleanupError):
        cleanup.parse_windows_listeners(output, 51234)


@pytest.mark.parametrize("state", [True, None, 10035])
def test_open_or_unknown_port_never_passes(state):
    with pytest.raises(cleanup.CleanupError):
        cleanup.verify_port_closed(51234, timeout=0, probe=lambda _: {"listening": state})


def test_cleanup_waits_for_confirmed_closure():
    results = iter([{"listening": True}, {"listening": False}])
    assert cleanup.verify_port_closed(51234, interval=0, probe=lambda _: next(results))["closed"]


def test_listener_inspection_failure_is_not_silenced(monkeypatch):
    if os.name != "nt":
        pytest.skip("Windows command failure regression")
    monkeypatch.setattr(cleanup.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=1))
    with pytest.raises(cleanup.CleanupError, match="inspection failed"):
        cleanup.probe_loopback_listener(51234)


def test_owned_process_stop_failure_is_not_silenced(monkeypatch):
    if os.name != "nt":
        pytest.skip("Windows process-tree failure regression")
    monkeypatch.setattr(cleanup.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=1))
    proc = SimpleNamespace(pid=123, poll=lambda: None)
    with pytest.raises(cleanup.CleanupError, match="Could not stop"):
        cleanup.stop_owned_process(proc)


def test_real_owned_listener_lifecycle(tmp_path):
    ready = tmp_path / "listener.json"
    script = ("import socket,time,json,sys; from pathlib import Path; "
              "s=socket.socket(); s.bind(('127.0.0.1',0)); s.listen(); "
              "Path(sys.argv[1]).write_text(json.dumps({'port':s.getsockname()[1]})); time.sleep(30)")
    proc = subprocess.Popen([sys.executable, "-B", "-c", script, str(ready)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    stop_attempted = False
    try:
        deadline = time.monotonic() + 5
        while not ready.exists() and proc.poll() is None and time.monotonic() < deadline:
            time.sleep(0.05)
        assert ready.exists(), "Owned disposable listener did not start"
        port = json.loads(ready.read_text())["port"]
        assert cleanup.probe_loopback_listener(port)["listening"] is True
        with pytest.raises(cleanup.CleanupError, match="still listening"):
            cleanup.verify_port_closed(port, timeout=0)
        stop_attempted = True
        cleanup.stop_owned_process(proc)
        assert proc.poll() is not None
        assert cleanup.verify_port_closed(port)["closed"] is True
    finally:
        if not stop_attempted:
            cleanup.stop_owned_process(proc)
        # A denied stop remains a failing test. The fixture self-expires, so no
        # retry, different termination mechanism, or policy change is needed.
        proc.wait(timeout=35)
        proc.stderr.close()

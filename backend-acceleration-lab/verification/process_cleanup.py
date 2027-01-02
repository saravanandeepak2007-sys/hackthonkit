"""Owned-process cleanup and conservative loopback listener verification."""
import errno
import os
from pathlib import Path
import socket
import subprocess
import time


class CleanupError(RuntimeError):
    pass


def stop_owned_process(proc):
    """Only accepts a Popen handle retained by the caller, never a discovered PID."""
    if proc.poll() is not None:
        return
    if os.name == "nt":
        taskkill = Path(os.environ["SystemRoot"]) / "System32/taskkill.exe"
        result = subprocess.run([str(taskkill), "/PID", str(proc.pid), "/T", "/F"],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=15)
        if result.returncode and proc.poll() is None:
            detail = getattr(result, "stdout", b"").decode("utf-8", errors="replace").strip()
            raise CleanupError(f"Could not stop owned process tree {proc.pid}; taskkill exited {result.returncode}: {detail}")
    else:
        proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=10)
    if proc.poll() is None:
        raise CleanupError("Owned process exit was not confirmed")


TCP_STATES = frozenset({"LISTENING", "ESTABLISHED", "SYN_SENT", "SYN_RECEIVED", "SYN_RCVD",
                        "FIN_WAIT_1", "FIN_WAIT_2", "CLOSE_WAIT", "CLOSING", "LAST_ACK",
                        "TIME_WAIT", "CLOSED", "DELETE_TCB", "BOUND"})


def parse_windows_listeners(output, port):
    """Inspect only the target loopback/wildcard port; reject ambiguous output."""
    if not any(line.strip().startswith("Proto") and "PID" in line for line in output.splitlines()):
        raise CleanupError("Windows listener table header is missing; port state is unverified")
    listeners = []
    for line in output.splitlines():
        fields = line.split()
        if not fields or fields[0] != "TCP":
            continue
        if len(fields) != 5 or fields[3] not in TCP_STATES or not fields[4].isdigit():
            raise CleanupError("Unrecognized Windows TCP row; port state is unverified")
        try:
            address, number = fields[1].rsplit(":", 1)
            local_port = int(number)
        except (ValueError, IndexError):
            raise CleanupError("Unrecognized TCP endpoint; port state is unverified") from None
        address = address.strip("[]").lower()
        if local_port == port and fields[3] == "LISTENING" and address in {
            "127.0.0.1", "0.0.0.0", "::", "::ffff:127.0.0.1",
        }:
            listeners.append({"address": address, "port": local_port, "pid": int(fields[4])})
    return listeners


def probe_loopback_listener(port):
    if not 1 <= port <= 65535:
        raise ValueError("Port must be in 1..65535")
    if os.name == "nt":
        netstat = Path(os.environ["SystemRoot"]) / "System32/netstat.exe"
        result = subprocess.run([str(netstat), "-ano"], capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=5)
        if result.returncode:
            raise CleanupError(f"Listener inspection failed with exit {result.returncode}; port state is unverified")
        listeners = parse_windows_listeners(result.stdout, port)
        return {"method": "windows-netstat", "port": port, "listening": bool(listeners), "listeners": listeners}
    with socket.socket() as sock:
        sock.settimeout(3)
        result = sock.connect_ex(("127.0.0.1", port))
    if result == 0:
        return {"method": "tcp-connect", "port": port, "listening": True}
    if result == errno.ECONNREFUSED:
        return {"method": "tcp-refused", "port": port, "listening": False}
    raise CleanupError(f"Port {port} state is unverified: connect_ex={result}")


def verify_port_closed(port, timeout=5, interval=0.1, probe=None):
    probe = probe or probe_loopback_listener
    deadline = time.monotonic() + timeout
    while True:
        evidence = probe(port)
        if evidence.get("listening") is False:
            return {**evidence, "closed": True}
        if evidence.get("listening") is not True:
            raise CleanupError(f"Port {port} state is unverified")
        if time.monotonic() >= deadline:
            raise CleanupError(f"Port {port} is still listening; cleanup is incomplete")
        time.sleep(interval)

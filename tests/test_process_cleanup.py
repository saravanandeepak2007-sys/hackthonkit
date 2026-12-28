"""Disposable server lifetime regression, including the Windows venv launcher."""

import os
import socket
import sys

import pytest

from scripts.smoke import serve


@pytest.mark.parametrize("iteration", range(3))
@pytest.mark.parametrize("fail_inside", [False, True])
def test_server_releases_sqlite_before_temp_cleanup(tmp_path, iteration, fail_inside):
    database = tmp_path / f"owned-{iteration}.sqlite3"
    server = tmp_path / "server.py"
    server.write_text(
        "import sqlite3, sys\n"
        "from http.server import BaseHTTPRequestHandler, HTTPServer\n"
        "connection = sqlite3.connect(sys.argv[1])\n"
        "connection.execute('CREATE TABLE example (id INTEGER)')\n"
        "class Handler(BaseHTTPRequestHandler):\n"
        "    def do_GET(self):\n"
        "        self.send_response(200)\n"
        "        self.end_headers()\n"
        "HTTPServer(('127.0.0.1', int(sys.argv[2])), Handler).serve_forever()\n"
    )
    command = [sys.executable, str(server), str(database), "{port}"]
    try:
        with serve(command, tmp_path, dict(os.environ)) as client:
            port = client.base_url.port
            assert database.exists()
            if fail_inside:
                raise RuntimeError("synthetic caller failure")
    except RuntimeError as error:
        assert fail_inside and str(error) == "synthetic caller failure"
    with socket.socket() as probe:
        probe.settimeout(1)
        assert probe.connect_ex(("127.0.0.1", port)) != 0
    # Windows refuses this while any interpreter still owns the SQLite handle.
    renamed = database.with_suffix(".released")
    database.rename(renamed)
    renamed.unlink()
    assert not renamed.exists()

import sqlite3

import httpx
import pytest

from integrations.http_adapter import fetch_status
from scripts.backup_sqlite import backup


class RawStream(httpx.SyncByteStream):
    def __init__(self, content):
        self.content = content

    def __iter__(self):
        yield self.content


def response(code, content, headers=None):
    return httpx.Response(
        code, headers=headers or {"Content-Type": "application/json"}, stream=RawStream(content)
    )


def test_adapter_success_and_failures():
    transport = httpx.MockTransport(lambda request: response(200, b'{"status":"ok"}'))
    assert fetch_status("https://synthetic.invalid", transport).status == "ok"
    with pytest.raises(ValueError):
        fetch_status("http://synthetic.invalid", transport)
    for content in [b"not json", b'{"status":""}', b"x" * 65537]:
        transport = httpx.MockTransport(lambda request, content=content: response(200, content))
        with pytest.raises(ValueError):
            fetch_status("https://synthetic.invalid", transport)
    transport = httpx.MockTransport(lambda request: response(503, b"{}"))
    with pytest.raises(httpx.HTTPStatusError):
        fetch_status("https://synthetic.invalid", transport)


def test_sqlite_backup_and_restore(tmp_path):
    source = tmp_path / "source.sqlite3"
    target = tmp_path / "backup.sqlite3"
    with sqlite3.connect(source) as db:
        db.execute("CREATE TABLE examples (title TEXT)")
        db.execute("INSERT INTO examples VALUES (?)", ("Synthetic backup",))
    backup(source, target)
    with sqlite3.connect(target) as restored:
        assert restored.execute("SELECT title FROM examples").fetchone() == ("Synthetic backup",)
    with pytest.raises(FileExistsError):
        backup(source, target)

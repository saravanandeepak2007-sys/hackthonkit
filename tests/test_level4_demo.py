import os
import subprocess

from scripts.create_project import ROOT, generate


def test_disposable_demo_ignores_existing_data(tmp_path):
    project = tmp_path / "demo"
    generate("django-crud", ["auth"], project, approved=True)
    owned = project / "demo.sqlite3"
    external = tmp_path / "private.sqlite3"
    for p in (owned, external):
        p.write_bytes(b"untouched synthetic sentinel")
    env = dict(os.environ, DJANGO_DB_PATH=str(external), TEMP=str(tmp_path), TMP=str(tmp_path))
    exe = (
        ROOT
        / "starters/django-crud/.venv"
        / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    )
    result = subprocess.run(
        [str(exe), "demo_dashboard.py"],
        cwd=project,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "PASS synthetic accounts" in result.stdout
    assert not list(tmp_path.glob("dashboard-demo-*"))
    for p in (owned, external):
        assert p.read_bytes() == b"untouched synthetic sentinel"
    assert not (project / ".env").exists()

from pathlib import Path
import subprocess
import sys

import pytest

from deployment_support import LAB, deployment_test_env

PROBE = Path(__file__).with_name("deployment_probe.py")


def invoke(env, mode):
    return subprocess.run([sys.executable, "-B", str(PROBE), mode], env=env,
                          capture_output=True, text=True, encoding="utf-8", timeout=45)


def test_secure_settings_pass_real_deployment_check_without_database_access(tmp_path):
    database = tmp_path / "deployment.sqlite3"
    result = invoke(deployment_test_env(database), "check")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "System check identified no issues" in result.stdout + result.stderr
    assert not database.exists()
    print(result.stdout)


def test_secure_request_behavior_on_disposable_database(tmp_path):
    result = invoke(deployment_test_env(tmp_path / "deployment.sqlite3"), "behavior")
    assert result.returncode == 0, result.stdout + result.stderr
    print(result.stdout)


def test_existing_local_http_profile_is_unchanged(tmp_path):
    env = deployment_test_env(tmp_path / "unused.sqlite3")
    env["DJANGO_SETTINGS_MODULE"] = "config.settings"
    result = invoke(env, "local")
    assert result.returncode == 0, result.stdout + result.stderr
    print(result.stdout)


@pytest.mark.parametrize("name,value", [
    ("DJANGO_SECRET_KEY", None), ("DJANGO_SECRET_KEY", "short"),
    ("DJANGO_SECRET_KEY", "x" * 80), ("DJANGO_SECRET_KEY", "django-insecure-" + "abcdefgh" * 10),
    ("DJANGO_ALLOWED_HOSTS", None), ("DJANGO_ALLOWED_HOSTS", " "),
    ("DJANGO_ALLOWED_HOSTS", "*"), ("DJANGO_ALLOWED_HOSTS", "https://rehearsal.invalid"),
    ("DJANGO_ALLOWED_HOSTS", "rehearsal.invalid:443"), ("DJANGO_ALLOWED_HOSTS", "rehearsal.invalid/path"),
    ("DJANGO_ALLOWED_HOSTS", "rehearsal.invalid,"), ("DJANGO_ALLOWED_HOSTS", ".rehearsal.invalid"),
    ("DJANGO_ALLOWED_HOSTS", "[not-ipv6]"),
    ("DJANGO_DATABASE_PATH", None), ("DJANGO_DATABASE_PATH", "relative.sqlite3"),
    ("DJANGO_DATABASE_PATH", str(LAB / "django-lab/db.sqlite3")),
    ("DJANGO_HTTPS_ONLY_DOMAIN_CONFIRMED", None), ("DJANGO_HTTPS_ONLY_DOMAIN_CONFIRMED", "0"),
])
def test_unsafe_or_missing_configuration_fails_closed(tmp_path, name, value):
    env = deployment_test_env(tmp_path / "unused.sqlite3")
    if value is None:
        env.pop(name)
    else:
        env[name] = value
    result = invoke(env, "load")
    assert result.returncode == 2, result.stdout + result.stderr
    assert "CONFIGURATION REJECTED:" in result.stdout
    assert not (tmp_path / "unused.sqlite3").exists()


def test_explicit_host_list_accepts_supported_hosts(tmp_path):
    env = deployment_test_env(tmp_path / "unused.sqlite3")
    env["DJANGO_ALLOWED_HOSTS"] = "rehearsal.invalid, api.rehearsal.invalid, 127.0.0.1, [::1]"
    result = invoke(env, "load")
    assert result.returncode == 0, result.stdout + result.stderr

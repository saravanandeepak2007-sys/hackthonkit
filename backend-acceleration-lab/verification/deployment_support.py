"""Disposable deployment-test environment; no real credentials are read."""
import os
from pathlib import Path
import secrets

LAB = Path(__file__).resolve().parents[1]


def deployment_test_env(database_path):
    env = {key: value for key, value in os.environ.items() if not key.startswith("DJANGO_")}
    env.update({
        "DJANGO_SETTINGS_MODULE": "config.settings_deployment",
        "DJANGO_SECRET_KEY": secrets.token_urlsafe(64),
        "DJANGO_ALLOWED_HOSTS": "rehearsal.invalid",
        "DJANGO_DATABASE_PATH": str(Path(database_path).resolve()),
        "DJANGO_HTTPS_ONLY_DOMAIN_CONFIRMED": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONUTF8": "1",
    })
    return env

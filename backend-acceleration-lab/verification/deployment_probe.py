"""Run in a fresh process; secrets stay in memory and are never printed."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "django-lab"))

import django
from django.core.exceptions import ImproperlyConfigured

try:
    django.setup()
except ImproperlyConfigured as error:
    print(f"CONFIGURATION REJECTED: {error}")
    raise SystemExit(2)

from django.conf import settings
from django.core.management import call_command
from django.db import connections
from django.http import HttpResponse
from django.middleware.security import SecurityMiddleware
from django.test import Client, RequestFactory, override_settings

mode = sys.argv[1]
if mode == "check":
    call_command("check", "--deploy", "--fail-level", "WARNING")
    assert not settings.SILENCED_SYSTEM_CHECKS
    assert settings.DEBUG is False
    assert settings.ALLOWED_HOSTS == ["rehearsal.invalid"]
    assert connections["default"].connection is None
    print("PASS independent deployment check; no database connection opened")
elif mode == "load":
    print("PASS deployment settings loaded")
elif mode == "behavior":
    expected_root = Path(__file__).resolve().parent / "results"
    database_path = Path(settings.DATABASES["default"]["NAME"]).resolve()
    if not database_path.is_relative_to(expected_root):
        raise RuntimeError("Behavior probe database must remain under verification/results")
    call_command("migrate", verbosity=0, interactive=False)
    with override_settings(ROOT_URLCONF="deployment_probe_urls"):
        client = Client(enforce_csrf_checks=True)
        response = client.get("/probe/", HTTP_HOST="rehearsal.invalid")
        assert response.status_code == 301
        assert response["Location"] == "https://rehearsal.invalid/probe/"
        # An untrusted forwarded header must not bypass the HTTPS redirect.
        assert client.get("/probe/", HTTP_HOST="rehearsal.invalid", HTTP_X_FORWARDED_PROTO="https").status_code == 301
        response = client.get("/probe/", secure=True, HTTP_HOST="rehearsal.invalid")
        assert response.status_code == 200
        assert response["Strict-Transport-Security"] == "max-age=31536000; includeSubDomains; preload"
        assert response["X-Content-Type-Options"] == "nosniff"
        assert response["X-Frame-Options"] == "DENY"
        assert response["Referrer-Policy"] == "same-origin"
        assert response.cookies[settings.SESSION_COOKIE_NAME]["secure"] is True
        assert response.cookies[settings.SESSION_COOKIE_NAME]["httponly"] is True
        assert response.cookies[settings.CSRF_COOKIE_NAME]["secure"] is True
        assert client.post("/probe/", secure=True, HTTP_HOST="rehearsal.invalid").status_code == 403
        token = client.cookies[settings.CSRF_COOKIE_NAME].value
        response = client.post("/probe/", secure=True, HTTP_HOST="rehearsal.invalid", HTTP_X_CSRFTOKEN=token,
                               HTTP_ORIGIN="https://rehearsal.invalid")
        assert response.status_code == 200
        assert client.get("/probe/", secure=True, HTTP_HOST="untrusted.invalid").status_code == 400
    connections.close_all()
    print("PASS HTTPS redirect, secure cookies, CSRF enforcement, host validation, HSTS and proxy-header distrust")
elif mode == "local":
    assert settings.SETTINGS_MODULE == "config.settings"
    assert settings.DEBUG is True
    assert settings.SECURE_SSL_REDIRECT is False
    assert settings.SESSION_COOKIE_SECURE is False
    assert settings.CSRF_COOKIE_SECURE is False
    request = RequestFactory().get("/", HTTP_HOST="localhost")
    assert SecurityMiddleware(lambda request: HttpResponse("local"))(request).status_code == 200
    assert connections["default"].connection is None
    print("PASS existing local HTTP behavior; original database not opened")
else:
    raise ValueError(mode)

"""Opt-in HTTPS-only deployment profile. Actual production readiness is unverified.

Local manage.py defaults continue to use config.settings unchanged. This profile
requires explicit environment configuration and never falls back to the lab DB.
"""
import ipaddress
import os
import re

from django.core.exceptions import ImproperlyConfigured

from .settings import *  # noqa: F403 -- retain the project's apps and middleware


def _required(name):
    value = os.environ.get(name)
    if value is None or not value.strip():
        raise ImproperlyConfigured(f"{name} must be provided for deployment settings")
    return value


SECRET_KEY = _required("DJANGO_SECRET_KEY")
if len(SECRET_KEY) < 50 or len(set(SECRET_KEY)) < 5 or SECRET_KEY.startswith("django-insecure-"):
    raise ImproperlyConfigured("DJANGO_SECRET_KEY must be a strong deployment-specific secret")

_label = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
ALLOWED_HOSTS = [host.strip() for host in _required("DJANGO_ALLOWED_HOSTS").split(",")]
for _host in ALLOWED_HOSTS:
    if _host.startswith("[") and _host.endswith("]"):
        try:
            ipaddress.IPv6Address(_host[1:-1])
        except ValueError:
            raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS contains an invalid IPv6 host") from None
    elif len(_host) > 253 or re.fullmatch(rf"{_label}(?:\.{_label})*", _host) is None:
        raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS requires explicit hostnames without schemes, ports, paths, or wildcards")

_database_path = Path(_required("DJANGO_DATABASE_PATH"))  # noqa: F405
if not _database_path.is_absolute() or _database_path.resolve() == (BASE_DIR / "db.sqlite3").resolve():  # noqa: F405
    raise ImproperlyConfigured("DJANGO_DATABASE_PATH must explicitly select an absolute path outside the existing lab database")
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": _database_path}}

# This is a deliberately strict HTTPS-only domain profile. Never enable a
# domain-wide/preload HSTS policy just to silence checks on an unreviewed site.
if os.environ.get("DJANGO_HTTPS_ONLY_DOMAIN_CONFIRMED") != "1":
    raise ImproperlyConfigured("Confirm HTTPS support for the domain and all subdomains before selecting this HSTS profile")

DEBUG = False
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

# Trust no client-supplied forwarding header. A real reverse proxy needs its own
# reviewed deployment configuration; TLS termination is not verified here.
SECURE_PROXY_SSL_HEADER = None
USE_X_FORWARDED_HOST = False

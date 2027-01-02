# Separate deployment configuration

`config.settings` remains the default for local HTTP development. Its seven deployment warnings are deliberately still reported by `manage.py check --deploy`; no checks are suppressed.

`config.settings_deployment` is a separate, opt-in HTTPS-only profile. It requires these environment values, supplied externally rather than written into this repository:

| Variable | Required value |
|---|---|
| `DJANGO_SECRET_KEY` | Unique strong secret, at least 50 characters with at least five distinct characters, without the development prefix. Never print or commit it. |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated explicit hostnames/IP addresses, without schemes, ports, paths or wildcard entries. |
| `DJANGO_DATABASE_PATH` | Absolute path to a separate SQLite file. The existing lab database is rejected. This retains the installed backend; production database suitability is unverified. |
| `DJANGO_HTTPS_ONLY_DOMAIN_CONFIRMED` | `1` only after reviewing HTTPS support for the domain and every subdomain and accepting the one-year HSTS/includeSubDomains/preload policy. Tests acknowledge this only for a disposable `.invalid` domain. |

Select it with `--settings=config.settings_deployment` or `DJANGO_SETTINGS_MODULE=config.settings_deployment`. No environment or authentication files are edited by the verification suite. Tests generate an ephemeral secret in memory and pass it only to child processes; no real production secret is required.

The profile addresses W004 (HSTS), W008 (HTTPS redirect), W009 (secret), W012/W016 (secure cookies), W018 (debug disabled), and W020 (allowed hosts). It also uses HttpOnly session cookies, same-site cookies, frame denial, and content-type/referrer protection. It trusts no forwarded-protocol header by default. Real proxy trust, TLS termination, DNS, all subdomains, database operations, static/media serving, authorization and backups require separate deployment review. Merely sending the preload header does not submit a domain to a browser preload list.

The deployment test runs the real `check --deploy --fail-level WARNING`, verifies rejection of missing/unsafe configuration, and checks HTTPS redirects, HSTS, secure cookies, CSRF, host validation and spoofed forwarding headers using Django's in-process client and disposable SQLite. The local HTTP profile is verified independently. Simulated HTTPS requests do not validate real certificates or infrastructure.

Run the complete suite from this lab directory, following the root README's installation instructions:

```powershell
.\fastapi-lab\.venv\Scripts\python.exe verification\run.py
```

Actual production readiness remains **UNVERIFIED**, even if these checks pass. No deployment is authorized or performed.

References: [Django deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/) and [security settings](https://docs.djangoproject.com/en/5.2/ref/settings/#security).

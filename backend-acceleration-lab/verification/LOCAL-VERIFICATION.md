# Recorded local verification evidence

The source lab's on-disk report completed at **2027-01-01 18:24:53 UTC**. Its local profile reports **27 PASS, 1 FAIL, 0 BLOCKED; exit 0**. The single raw failure is the expected seven-warning deployment diagnostic against local HTTP settings. Strict classification remains FAIL. The report's classification and referenced JUnit evidence were inspected during integration preparation; this is historical source evidence, not a new run of the public integration copy.

Source report SHA-256: `937749c29524a43eee75e76f89f81c8e8bf1bd18c0d8ac1e208d0e2514a3a63e`.

| Source check | Recorded result |
| --- | --- |
| Readiness/cleanup regressions | 112 passed; no failures or skips |
| FastAPI API and validation tests | 88 passed |
| Network-free mock contract regressions | 11 passed |
| SQLModel persistence | 1 passed |
| DRF CRUD / persistence | 1 passed across four subprocess phases |
| Secure deployment profile | 22 passed; actual deployment check found no issues |
| Playwright | 4 passed; no skips |
| Original API Schemathesis | Passed; 1 operation in JUnit evidence |
| Mock API Schemathesis | Passed; 6 operations in JUnit evidence |
| Native fetch, generated client, TypeScript, schema load | Passed |
| Dependencies, lockfiles, Git worktree, preservation | Passed |
| Owned API server cleanup | Two servers stopped; both ports confirmed closed |

Measured source tooling: Python 3.11.9, FastAPI 0.170.9, SQLModel 0.0.69, Django 5.2.20, DRF 3.18.3, Schemathesis 4.36.5, pytest 9.2.0, Playwright 1.66.1, TypeScript 7.1.2, Node 24.19.0, npm 12.0.2, uv 0.14.0, Git 2.55.0.windows.5, Supabase CLI 3.8.0, Codex CLI 0.180.0. Dependency locks, not these prose values, control installation.

## Security interpretation

Local settings retain W004 (no HSTS), W008 (no HTTPS redirect), W009 (development secret), W012 (session cookie not HTTPS-only), W016 (CSRF cookie not HTTPS-only), W018 (DEBUG), and W020 (no production allowed hosts). These preserve disposable HTTP development behavior. All require deliberate deployment configuration and review for production; no warning is silenced.

The separate deployment tests use ephemeral secrets, `.invalid` hosts, and disposable SQLite. They do not verify real TLS, proxy trust, production authorization/RLS, credentials, hosted databases, operational recovery, or deployment. Dependency consistency is not a vulnerability audit. No original secret, personal path, hosted project reference, raw log, database, or backup is included in this summary.

**Production readiness: UNVERIFIED. Backend development time savings: UNMEASURED.**

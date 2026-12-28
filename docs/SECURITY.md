# Security and scope

All shipped data is synthetic. User provisioning is interactive; tests generate disposable passwords. FastAPI uses pwdlib's Argon2 implementation; Django uses built-in password management. No cryptographic algorithm is implemented here.

Local defaults bind to 127.0.0.1. FastAPI Basic authentication demonstrates password verification and owner filtering but does not provide a production browser identity system. Password recovery, brute-force throttling, browser CSRF defenses for cached Basic credentials, audit logging and TLS termination require a reviewed project design. Avoid exposing the starter to an untrusted network. Django uses built-in sessions, CSRF middleware and model permissions with owner filtering in admin.

Validation and database ORM operations are separate. FastAPI rejects extra input fields and never accepts owner_id from callers; read-only users cannot write. Unhandled errors return a generic message and log only the exception class. Secrets and database files are excluded from Git. The verification scanner detects selected credential patterns and unsafe filenames; absence of a match is not proof that every possible secret is absent.

Use provider credentials only in ignored configuration. Keep backend administrative/service keys out of browser code, mocks and Bruno collections. Use short-lived user tokens and RLS where a managed provider is adopted. Validate third-party responses, use timeouts, bound response sizes, allowlist service URLs and avoid unrestricted redirects.

Version locks are tested snapshots, not a vulnerability audit. Review official advisories, licenses and supported patch versions before reuse or public deployment. Database backup and restore must be tested separately from source backup. No service deployment or cloud billing is authorized by toolkit setup.

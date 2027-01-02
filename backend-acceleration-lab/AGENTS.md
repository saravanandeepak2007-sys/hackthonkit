# Backend acceleration lab

## Workspace boundaries
- These instructions apply to this directory and its descendants. Follow repository instructions as well and report conflicts. Keep changes inside this lab unless the user explicitly authorizes broader toolkit changes.
- Preserve the surrounding toolkit. Do not replace existing toolkit files or reuse its databases, ports, environments, or credentials for lab tests.
- Keep zero additional expenditure. Do not enable billing, provision paid services, push, or deploy without explicit task authorization. Review the exact public file inventory before publication.
- Preserve existing files and configuration. Use isolated fixtures and temporary databases for verification. Back up instruction files before editing them. Obtain explicit approval before changing global Codex instructions.
- Do not read, print, copy, or modify authentication files or credentials. Never place secrets in code, generated clients, logs, reports, or Git.
- Supabase MCP is read-only here. Verify with a read-only transaction; never change hosted databases, policies, migrations, or data.

## Select tools from project requirements
- Inspect the existing architecture and lockfiles first. Keep a working project's framework and package manager.
- Choose FastAPI for focused typed HTTP APIs and async integrations. Use SQLModel when a small relational model fits; use the existing ORM when one is already present.
- Choose Django REST Framework when Django admin, Django authentication, permissions, or an established Django data model is a project requirement. Do not combine frameworks without a concrete need.
- Use Supabase only when its database/auth/storage features are required and the project is already authorized. Prefer local fixtures for tests. Keep service-role credentials server-side and enforce authorization and RLS before any production use.
- Use existing `uv` environments and lockfiles for Python. Set `UV_CACHE_DIR` to a writable workspace cache when needed. Check dependency consistency before installing anything.
- Use Schemathesis against a disposable local API when an OpenAPI contract exists. Never fuzz a hosted or shared database-backed API without explicit authorization.
- Use Playwright for browser behavior, end-to-end workflows, and route interception. Use API unit/integration tests when a browser adds no useful coverage.
- Generate TypeScript clients from the project's actual OpenAPI schema using Codex and native fetch. Compile with strict TypeScript, test success/error/no-content cases, and regenerate after schema changes. The lab generator supports a limited JSON schema subset; review unsupported contracts explicitly. In the current hackathon lab only, do not reinstall Hey API or Prism. Future patched versions may be reconsidered only after security verification and explicit approval.
- Use a loopback FastAPI fixture for deterministic mock HTTP APIs. Keep mock data visibly synthetic and isolated from real services.
- Use Git worktrees only in approved directories. Keep virtual environments, ports, temporary databases, and branch changes isolated. Never force-clean user changes.
- Install no deprecated or unnecessary packages. Reuse available tools before adding a dependency; no paid model/API calls or services for generation.

## Verification and reporting
- Run `verification/run.py` from this lab root using the installed FastAPI Python environment. See README for platform-specific commands and explicit installed-tool reuse.
- Local readiness requires all mandatory checks, including secure deployment tests and cleanup. Preserve strict mode and all warning evidence. Never suppress failures to obtain success.
- Review `verification/results/latest.json` and the referenced logs. Report real failures and skipped checks; never fabricate results.
- A passing local rehearsal does not establish production readiness. Report Django deployment warnings, missing authorization coverage, and any unperformed vulnerability audit separately.
- Test persistence across database connections or process restarts, CRUD validation and errors, generated client compilation and runtime requests, browser mocks, and worktree isolation as relevant to changed behavior.
- Keep servers on `127.0.0.1`; stop only processes started by the verification run. Do not start Docker/Supabase infrastructure or expose network services unnecessarily.
- Start a fresh Codex session from this lab directory and verify startup instruction discovery. Do not automatically copy these instructions into global configuration.
- Keep personal secrets/configuration, databases, logs, caches, environments, and local backups out of public commits. Never claim production readiness or measured time savings without actual evidence.
- Account changes do not guarantee connector access, entitlements, or instruction loading. Recheck the workspace, `CODEX_HOME`, active instruction sources, and read-only MCP access without copying credentials.

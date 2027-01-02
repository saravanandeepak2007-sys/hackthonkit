# Integration-copy verification

The prepared portable copy was tested using existing installed tools through explicit `LAB_TOOLS_ROOT` reuse. No dependencies were installed, no locks changed, and no original source configuration was modified. This is separate from [the successful source report](LOCAL-VERIFICATION.md).

The integration-copy run completed with **21 PASS, 2 FAIL, 7 BLOCKED; local exit 1** in the restricted preparation environment. One raw failure is the retained seven-warning local deployment diagnostic. The other is a cleanup regression whose owned process-tree termination returned `Access denied`. Loopback connections returned `EACCES`. No policy was bypassed and no failure was suppressed.

- Readiness/cleanup regressions: 111 passed, 1 failed, no skips. The failure was owned process termination; the disposable fixture expired naturally.
- Mock schema/storage: 11 passed; SQLModel persistence: 1 passed; DRF CRUD/persistence: 1 passed.
- Secure deployment tests: 22 passed, including the actual deployment check. Default Django system check passed.
- Dependency/lock consistency, schema export/load, client generation, strict TypeScript compilation, injected-fetch tests, Git worktree, and existing-file preservation passed.
- Playwright: 2 passed, 2 live cases skipped; the separate live check remains BLOCKED.
- FastAPI HTTP tests, API servers, live native fetch, both Schemathesis runs, and live browser checks remain BLOCKED here. The historical source run passed them; that is not proof of their execution on this integration copy.
- API server cleanup recorded zero servers started; this does not negate the failed mandatory real-listener regression.

The integration copy requires a complete rerun in an authorized terminal with permitted loopback and owned-process termination. Fresh dependency installation and non-Windows execution remain unverified. Raw logs and databases are intentionally excluded from publication. Production readiness remains **UNVERIFIED**; backend development time savings remain **UNMEASURED**.

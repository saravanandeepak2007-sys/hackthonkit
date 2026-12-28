---
name: backend-quality-review
description: Review a Python backend for correctness, access control, safe errors, persistence and meaningful test coverage, and run its available local checks.
---

Read AGENTS.md, the approved architecture and starter README. Inspect the relevant code and existing tests before choosing checks. For the toolkit use `python scripts/verify.py`; for a derived project use its own documented commands.

Review input validation, authentication configuration, object-level authorization, secret handling, parameterized database access, transactions, migrations, timeouts, external-response validation, logging and failure handling. Check that local demo limitations are documented. Do not perform cryptanalysis or invent custom security primitives.

Run meaningful tests covering core workflows, invalid input, unauthorized access, cross-user access and persistence. Use temporary synthetic databases; do not mutate user data. Record each actual command and outcome, including failed or blocked checks. A dependency consistency check is not a vulnerability audit.

Return findings ordered by impact with file locations, evidence and suggested fixes. Distinguish tested behavior from inspection and untested assumptions. Do not claim production readiness, deploy, or introduce broad architecture changes through a review.

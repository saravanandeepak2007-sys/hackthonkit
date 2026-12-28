---
name: api-contract-validator
description: Validate OpenAPI contracts and their consistency with backend routes, frontend integration, authentication, examples and mocks.
---

Read the approved API contract and docs/STITCH_INTEGRATION.md. For this toolkit run `python scripts/verify.py`, which validates the exported FastAPI contract against the application and checks example schemas. For other projects use their documented validator.

Inspect paths, methods, operation IDs, request constraints, response status codes, JSON types, pagination, authentication declarations, object permissions and CORS requirements. Compare frontend calls and mocks against the same contract. Distinguish simulated mock failures from implemented backend features; a mock 429 does not prove rate limiting exists.

Report concrete mismatches with file references and failing requests. Propose compatible changes or flag breaking changes for approval; never silently regenerate an approved contract to hide drift. Report unavailable frontend artifacts as unverified. Only export a changed contract when the API change is authorized.

**Level 3 final commit readiness**

Ready for local commit review, pending explicit Git approval. All five findings
have been corrected. Full verification passed with 164 Python tests and
10 Bruno tests. This is local readiness with the limitations recorded below.

Reviewed on 28 December 2026 in D:/hackathon-backend-kit. The successful
verification report is timestamped 2026-12-28T06:48:37.560565+00:00. Branch main remains at
e934beb5d49bbe3b32c2eea535c38128eaea5aa5. No staging, commits, pushes, deployments, installations, account changes
or visibility changes were performed. The reported public visibility was left
untouched. No remote query was made to verify it.

**Backup before corrections**

The [source archive](../backups/level3-before-fixes-20261228-121356/source.zip) is at
D:/hackathon-backend-kit/backups/level3-before-fixes-20261228-121356/source.zip.
Its [manifest](../backups/level3-before-fixes-20261228-121356/manifest.json) records each of the original
128 candidate paths, byte lengths and SHA-256 hashes. All tracked candidates
and untracked Level 3 files were preserved before modifications. Archive
membership, CRC integrity and every file hash were verified before edits.
The saved archive checksum was independently read back and verified.

Archive SHA-256 is
2bc5fa0989e272337e1ad92d37d0a7a36c1ff1e8070c9d86d63acfd2b189df38.

This new timestamped directory is inside ignored backups/, outside the Git
candidate tree. Previous backups were preserved. The archive excludes
environments, databases, private configuration and reports. It preserves the
pre-correction snapshot on the same device. No external backup was created.

**Five findings corrected**

| Finding | Correction and evidence |
| --- | --- |
| State contract mismatch | Integral JSON numbers such as 2.0 are accepted and normalized to Python integers in the returned copy. The schema uses an absolute end check for asset IDs. Nulls, booleans, fractions and out-of-range values are rejected. |
| Catalog count | Corrected the historical report to 20 resources. The test compares Markdown inventory IDs with JSON catalog IDs. All nine export profiles remain consistent. |
| Local configuration exclusion | config.local.json is ignored at any depth. Synthetic config.example.json remains eligible for Git. Hygiene probes cover root and nested local configuration. |
| Workflow filters | resources/** is included in shared push and pull_request filters. The existing local YAML test checks both triggers and the workflow structure. |
| Windows SQLite cleanup | The shared test-server helper terminates its owned Windows process tree using system taskkill with checked status and a 10-second timeout. Native seed engine disposal runs in finally. Six cleanup regression cases pass. |

**Contract compatibility**

State v1 requires exactly six fields. Version is 1, revision ranges from 1
through 9007199254740991, time_ms from 0 through that maximum, and temperature
from -100 through 300 Celsius. IDs start with a lowercase ASCII letter and
contain at most 40 lowercase letters, digits, underscores or hyphens. Fields
cannot be null. Duplicate keys, invalid encodings and non-finite JSON numbers
remain rejected by the decoder. Authorization and comparison against a stored
revision are application checks in addition to schema validation.

Accepting integral floats widens runtime acceptance to the published JSON
Schema contract. The returned copy contains canonical integers and the input
is unchanged. Tightening the schema rejects trailing newlines that the runtime
already rejected. Schema-only producers depending on accidental acceptance
must remove the newline. These decisions are documented in
[Level 3 usage](LEVEL3_USAGE.md). Valid runtime events retain their meaning.
No starter OpenAPI contract or architecture was changed.

**SQLite investigation**

The native seeding session already used a context manager and disposed its
engine on success. Request sessions use context managers. FastAPI test
fixtures scope TestClient lifetimes and dispose application engines on normal
lifespan exit. File-backed SQLite pooling can keep a connection open in the
remaining interpreter after an HTTP response.

A local probe showed separate launcher and interpreter PIDs. After terminating
the launcher, all 12 immediate checks still saw the interpreter running and
8 of 12 database deletions failed. A prior probe with a 200-millisecond wait
succeeded. Terminating the owned process tree passed immediate deletion in
12 of 12 subsequent trials. This reproduces the shutdown race.

Application pooling remains unchanged. There are no deletion retries or ignored
cleanup exceptions. Taskkill failures propagate. The regression checks normal
and exceptional caller exits, a closed listening port, immediate database
rename and deletion, repeated three times. Native setup also disposes its
engine on failure. All databases and processes used were disposable test data.

**Verification actually executed**

| Command or check | Result |
| --- | --- |
| Focused pytest across Level 3, process cleanup and Level 2 contracts | 136 passed |
| python scripts/verify_level2.py | Exit 0, all three phases passed |
| FastAPI tests | 9 passed |
| Django tests | 5 passed |
| Existing toolkit tests | 17 passed |
| Level 3 selection tests | 34 passed |
| Level 3 adapter tests | 93 passed |
| Process cleanup tests | 6 passed |
| Complete Python suite | 164 passed, including 150 root toolkit tests |
| Bruno CLI | 10 requests and 10 tests passed, including 401, 403, 404 and 422 |
| Mockoon CLI | Import, validation, six operations, seven item scenarios and health failure passed |
| Ruff lint and format | Both exit 0 |
| Bandit gate | Exit 0, 28 reviewed low findings, zero unreviewed findings or scan errors |
| Dependency consistency | Both starter pip check commands passed |
| Persistence and contracts | HTTP restart, temporary migrations, SQLite backup/restore and existing API contract checks passed |
| YAML | Parsed with PyYAML BaseLoader and validated by workflow tests |
| Git hygiene | 130 candidates scanned, no apparent live secrets, no ignored tracked files, empty staging diff |
| Working-tree whitespace | git diff --check passed |

The new regressions add 56 schema/runtime equivalence cases, seven
required/extra-field cases, four invalid-number cases and six cleanup cases.
The total increase is 73 tests. Existing permission and stale-revision tests
remain. The equivalence cases cover normal values, exact bounds, integral
floats, fractions, nulls, booleans, wrong types and identifier restrictions.

An intermediate standalone quality check reported one new low B603 finding
for taskkill. Its review is recorded in tools/quality/bandit-reviewed.json.
The command uses a system executable, fixed arguments and the PID returned
by the test's Popen, with no shell or request input. The original 27 reviewed
findings remain. The final gate passed with that additional documented review.

Latest ignored evidence is in reports/level2.json, verification.json,
quality.json, native.json, bandit.json and bruno.txt. Future runs replace these
files. Earlier validation results remain in LEVEL3_VALIDATION_REPORT.md.

**Security findings and remaining limitations**

No apparent live secrets were found in 130 candidate files. Additional scans
covered token formats, private keys, credential assignments, authenticated URLs
and long strings. Matches were synthetic values, documentation, identifiers
and dependency metadata. Pattern scanning cannot prove absence of secrets.
Private config.local.json is neither staged nor tracked.

The recorded Level 2 npm audit has 14 high and 6 moderate development dependency
entries. No fresh online advisory audit or dependency installation was
performed. Pip consistency and reviewed Bandit results provide no dependency
vulnerability clearance. The known HTTPX TestClient deprecation warning
persists. Git warns about future LF-to-CRLF conversion for the selector skill.

Optional live services, PostgreSQL/Redis/MQTT TLS, Supabase RLS and identity,
model inference, native USD, wheel installation and hardware workloads remain
unverified. Real Stitch browser integration, hosted CI, account switching,
remote backup and production validation were not performed. Windows cleanup
passed locally. Other operating systems were not exercised.

The sandbox could not start. Local commands ran through approved escalation.
No system installation or global configuration change was made.

**Files changed during this correction pass**

Thirteen existing candidate files were edited. The report and cleanup test
are the two new candidate files added in this pass.

- .github/workflows/backend-quality.yml
- .gitignore
- docs/LEVEL3_USAGE.md
- docs/LEVEL3_VALIDATION_REPORT.md
- integrations/level3/twin.py
- resources/level3/state.schema.json
- scripts/native_tools.py
- scripts/smoke.py
- scripts/verify.py
- tests/test_level2_contracts.py
- tests/test_level3_adapters.py
- tests/test_level3_selection.py
- tools/quality/bandit-reviewed.json

New files

- docs/LEVEL3_FINAL_COMMIT_READINESS.md
- tests/test_process_cleanup.py

**Git fingerprints**

HEAD and unchanged index tree is ed48ba868b617564b563c9527c988ce7fe75b245.

The complete source tree excluding this readiness report is
cd28c67dc22d6799b6b39a273b7ae2945cb0891a. It covers the other 129 candidate files.

The exact proposed 130-file Git tree, including this report, is in the
[fingerprint receipt](../reports/level3-final-fingerprint.json), generated
after finalizing this report. The receipt includes the report SHA-256,
proposed change tree, manifest SHA-256 and HEAD/index identities.
Embedding the full tree digest inside this report would create a circular
dependency. The external receipt avoids that problem. The final chat response
also supplies the complete tree value.

Git blob hashes use repository filters and canonical Git tree serialization.
The computation was checked against HEAD. No index update or Git object
write was used. An extra raw-byte comparison initially failed on Windows
CRLF files. Repeating that comparison with Git line-ending normalization
passed and independently reproduced the full tree. The [complete manifest](../reports/level3-final-manifest.json)
records all 130 paths, modes, Git blob IDs and SHA-256 hashes. Any edit
invalidates this fingerprint and requires recalculation.

**Exact proposed commit scope**

There are 41 proposed paths, comprising 8 modified tracked files and 33 new
files. The complete candidate tree has 130 files. The original 32-path Level 3
scope is extended by the authorized corrections, tests and this report.

- .agents/skills/backend-resource-selector/SKILL.md
- .github/workflows/backend-quality.yml
- .gitignore
- docs/LEVEL3_FINAL_COMMIT_READINESS.md
- docs/LEVEL3_RESOURCE_CATALOG.md
- docs/LEVEL3_SELECTION_POLICY.md
- docs/LEVEL3_USAGE.md
- docs/LEVEL3_VALIDATION_REPORT.md
- integrations/level3/__init__.py
- integrations/level3/activate.py
- integrations/level3/cache.py
- integrations/level3/common.py
- integrations/level3/httpx_client.py
- integrations/level3/mqtt.py
- integrations/level3/ollama.py
- integrations/level3/openusd.py
- integrations/level3/postgres.py
- integrations/level3/selector.py
- integrations/level3/socket_state.py
- integrations/level3/supabase.py
- integrations/level3/twin.py
- resources/level3/cases/ai.json
- resources/level3/cases/iot.json
- resources/level3/cases/management.json
- resources/level3/cases/twin.json
- resources/level3/catalog.json
- resources/level3/catalog.schema.json
- resources/level3/config.example.json
- resources/level3/requirements.schema.json
- resources/level3/state.example.json
- resources/level3/state.schema.json
- resources/level3/wheels.lock
- scripts/activate_level3.ps1
- scripts/native_tools.py
- scripts/smoke.py
- scripts/verify.py
- tests/test_level2_contracts.py
- tests/test_level3_adapters.py
- tests/test_level3_selection.py
- tests/test_process_cleanup.py
- tools/quality/bandit-reviewed.json

**Final approval requirements**

The proposed commit message is
feat: add Level 3 resource selection and optional integration adapters.

Explicit approval is required before creating a feature branch and staging or
committing these paths. If staging is authorized, compare the staged tree with
the complete fingerprint receipt before committing. Pushing, deployment and
remote account or visibility changes remain unauthorized.

After an approved commit, a verified Git bundle on separate storage would
provide a second copy of source history. Credentials and databases need
separate protected backups. No unresolved local test failures remain.
Level 1 and Level 2 regression checks passed. Work stops at this report
awaiting approval.

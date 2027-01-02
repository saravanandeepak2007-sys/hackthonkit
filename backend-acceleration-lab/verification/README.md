# Verification workflow

Run the suite from the lab root as documented in [the installation and usage guide](../README.md). This folder contains the disposable mock, isolated DRF fixtures, OpenAPI/client generator, browser workflows, cleanup tests, and local/strict classifier.

`run.py --profile local` requires all local checks, including secure deployment tests and cleanup. Only recognized development deployment warnings are advisory. `--profile strict` retains every raw failure as blocking. Results/logs stay under ignored `results/`; do not publish them. Never skip, disable, or weaken tests to obtain success.

`readiness.py results/latest.json --profile local` (or `--profile strict`) classifies recorded evidence without rerunning tests or changing the report. Missing checks/evidence, unexpected diagnostics, and cleanup failures cannot become success through classification.

[Recorded source verification](LOCAL-VERIFICATION.md) is a sanitized evidence summary, not raw logs or a claim about this checkout. Production readiness remains unverified; time savings remain unmeasured.

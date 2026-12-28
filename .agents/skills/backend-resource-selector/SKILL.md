---
name: backend-resource-selector
description: Compare backend stacks for specified hackathon requirements, including local alternatives, implementation effort, licensing, security and verified costs before architecture approval.
---

Read AGENTS.md and docs/RESOURCE_SELECTION.md from the toolkit root. Obtain the requirements, essential user workflow, available hardware and existing approved decisions from the project. Ask only for decision-critical missing inputs.

Compare plausible options against functionality, team familiarity, setup time, security/auth requirements, data concurrency, memory/storage needs, licensing and zero additional spending. Distinguish measured setup times from estimates. Check official current prices and service quotas; record source/date or explicitly mark unavailable verification. Provide an entirely local option for every essential capability.

Return a compact decision table, recommended stack, alternatives, risks and outstanding approval requirements. FastAPI and Django are tested local foundations, not mandatory choices. Architecture selection does not authorize account creation, billing, installation, deployment or project implementation. Continue within an existing architecture approval where applicable.

## Level 3 workflow

1. Read docs/LEVEL3_SELECTION_POLICY.md, docs/LEVEL3_USAGE.md and resources/level3/catalog.json. In a different workspace use the approved toolkit path or a local source copy. Never depend on chat history or account plugins.
2. Map the category and essential user journey to resources/level3/requirements.schema.json. Capture functional requirements, simultaneous users, authentication, write concurrency, real-time direction and latency, external APIs, AI inference, simulation and asset requirements, connectivity, deployment, RAM, GPU and disk. Record team experience, privacy, data volume, the INR 0 ceiling and at most six backend hours. Treat unknown prerequisites as unverified. Never request secrets.
3. From the toolkit root use the FastAPI environment's Python to run `-m integrations.level3.selector BRIEF.json` on a sanitized brief. Check blockers and all mandatory needs against the actual project. Unsupported requirements require manual evaluation. Never silently approximate an essential workflow.
4. Compare at least two genuinely feasible combinations, including local alternatives, license and redistribution constraints, hardware fit, integration estimates, failure behavior, offline fallbacks and risk mitigations. Recheck official service terms at selection. A mock cannot meet a mandatory live dependency. If two options cannot fit, report the gap and request a scope decision.
5. Recommend the simplest qualifying option. Explain exclusions including PostgreSQL, Redis, MQTT and microservices when unnecessary. Give the four owners, acceptance criteria, Stitch contract and timing assumptions. Stop for explicit architecture approval before bootstrap or implementation. Request separate permission for installations. A selection result never grants permission to spend, deploy, create accounts, change GitHub or install software.

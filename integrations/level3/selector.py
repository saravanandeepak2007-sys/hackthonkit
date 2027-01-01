"""Deterministic planning only. Never installs, provisions or approves anything."""

import argparse
import json
from pathlib import Path

from jsonschema import Draft202012Validator

from .common import parse_json

DATA = Path(__file__).resolve().parents[2] / "resources/level3"


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


# Planning allowances for work beyond the resources already priced by need() and channel.
EXTRA_MINUTES = {
    "public-endpoint": 20,
    "dashboard-crud": 30,
    "deployment-hardening": 40,
    "persistent-storage": 20,
}


def select(req):
    errors = list(Draft202012Validator(load("requirements.schema.json")).iter_errors(req))
    if errors:
        if any(
            error.json_path == "$.external_api" and error.validator == "const" for error in errors
        ):
            raise ValueError("api-aggregation requires external_api set to required")
        if any(
            error.json_path == "$.features" and error.validator == "contains" for error in errors
        ):
            raise ValueError("api_profile requires the api-aggregation feature")
        raise ValueError("Invalid brief at " + errors[0].json_path)
    catalog = load("catalog.json")["resources"]
    features, ready = set(req["features"]), set(req["ready"])
    network, deployment = req["connectivity"], req["deployment"]
    auth = req["auth"]
    registry = json.loads((DATA.parent / "level4/packs.json").read_text(encoding="utf-8"))
    blocks = []
    missing = list(req.get("unsupported_requirements", []))
    csv_readings = "file-processing" in features and req.get("file_profile") == "readings-csv"
    status_feeds = "api-aggregation" in features and req.get("api_profile") == "two-status-feeds"
    if "file-processing" in features and not csv_readings:
        missing.append("file-processing")
    if "api-aggregation" in features and not status_feeds:
        missing.append("api-aggregation")
    if missing:
        blocks.append("Manual implementation review required for " + ", ".join(missing))
    needs = {}
    minutes = 0
    risks = [
        "Cost ceiling INR 0. Recheck remaining quotas and no-billing terms before any hosted use.",
        f"Hardware assumption: {req['ram_gb']} GiB RAM, {req['free_disk_gb']} GiB free, GPU {req['gpu']}. Measure peak use.",
        f"Exercise {req['users']} simultaneous users and the actual write rate before relying on estimates.",
    ]

    def need(key, reason, added, prerequisite=None):
        nonlocal minutes
        needs[key] = reason
        minutes += added
        if prerequisite and prerequisite not in ready:
            blocks.append(f"{key} requires verified {prerequisite} readiness")

    if req["ram_gb"] < 4 or req["free_disk_gb"] < 2:
        risks.append("Tight hardware headroom. Rehearse under load with the frontend open")
        if "load-test" not in ready:
            blocks.append("Verify hardware headroom on the target machine")
    if req["users"] > 50 and "load-test" not in ready:
        blocks.append("Rehearse expected load before committing to this capacity")
    if deployment == "hosted" and (network != "internet" or "hosting" not in ready):
        blocks.append(
            "Hosted deployment needs internet and an independently verified zero-cost host"
        )
    if deployment == "lan" and network == "offline":
        blocks.append("LAN deployment requires local connectivity")
    if deployment != "loopback" and ("tls" not in ready or auth in {"demo", "none"}):
        blocks.append("Non-loopback use needs approved TLS and real identity controls")
    if "admin" in features and auth != "sessions":
        blocks.append("Admin requires Django sessions in this catalog")
    if auth in {"sessions", "demo"}:
        need(
            "local-auth",
            "Local session and CSRF controls"
            if auth == "sessions"
            else "Disposable loopback identities",
            20,
        )
    if auth == "managed":
        need("managed-auth", "Delegated login is mandatory", 55, "identity")
        monthly = req.get("monthly_active_users")
        if monthly is None:
            blocks.append("Supply monthly_active_users to verify the monthly active user allowance")
        elif monthly > 50000:
            blocks.append("Expected monthly active users exceed the catalog's Free allowance")
    if req["external_api"] == "required":
        need("httpx", "Bounded outbound HTTPS calls", 35, "api")
    if (auth == "managed" or "httpx" in needs) and network != "internet":
        blocks.append("Mandatory remote service cannot run offline. Fixtures are rehearsal only")
    if req["writes"] == "concurrent":
        need("postgres", "Sustained concurrent writers require a shared database", 45, "postgres")
    else:
        need("sqlite", "Light writes fit one local file with short transactions", 0)
        if deployment == "hosted":
            risks.append(
                "Confirm a single worker with persistent local storage or revise the brief"
            )
    if csv_readings:
        minutes += 25
        risks.append("Limit CSV uploads before parsing and verify per-asset permissions")
    if status_feeds:
        minutes += 15
        risks.append("Verify both status contracts, usage allowances and timeouts")
    if "inference" in features:
        need("ollama", "Required inference with locally licensed weights", 50)
        if not req["model_fit_verified"]:
            blocks.append(
                "Prove model rights, local availability, memory and latency on the target machine"
            )
        risks.append("Allow time for cold starts. No hosted model fallback")
    if "mqtt" in features:
        need("mqtt", "Device protocol is mandatory", 40, "broker")
        need("mosquitto", "Approved local MQTT broker for this profile", 10)
        risks.append("Verify device ACLs, duplicate delivery and bounded reconnects")
    if "state" in features or "scene" in features or "mqtt" in features:
        need("twin", "Validate versioned telemetry before consumers use it", 15)
    if "scene" in features:
        need("openusd", "A USD consumer is mandatory", 35, "scene")
        risks.append("Preflight asset rights, scene size and layer permissions")
    if "ingest" in features and "mqtt" not in features:
        minutes += 20
        risks.append("Prefer authenticated HTTP ingestion unless devices mandate a broker")
    if "crud" in features:
        minutes += 25
    if auth == "none":
        risks.append("An unauthenticated demo is limited to synthetic public data on loopback")

    # Estimates include design, schema, one thin API workflow, tests and demo rehearsal.
    frameworks = {
        "fastapi": (
            140,
            "Typed HTTP API and async processing",
            "Add any admin or browser identity design separately",
        ),
        "django": (
            155,
            "Built-in sessions, ORM and admin",
            "Use Django permissions and verify object ownership",
        ),
    }
    channels = {
        "manual": [(None, 0)],
        "periodic": [("polling", 10), ("sse", 40)],
        "push": [("sse", 40), ("websocket", 60)],
        "duplex": [("websocket", 60)],
    }[req["updates"]]
    options = []
    excluded = {
        "redis": "No measured shared-cache bottleneck",
        "microservices": "Extra deployments and coordination without a mandatory isolation boundary",
        "appwrite": "Free quotas unverified and self-hosting adds operational work",
        "pocketbase": "Separate platform and migration risks without a required capability",
    }
    if "postgres" not in needs:
        excluded["postgres"] = "No sustained concurrent-write requirement"
    if "mqtt" not in needs:
        excluded["mqtt"] = "No mandatory MQTT device protocol"
    if "ollama" not in needs:
        excluded["ollama"] = "No inference requirement"
    for framework, (base, reason, tradeoff) in frameworks.items():
        if framework == "fastapi" and (auth == "sessions" or "admin" in features):
            excluded[framework] = "No reviewed browser session or admin starter"
            continue
        for channel, extra in channels:
            if channel == "websocket" and framework == "django":
                continue  # no Channels stack in this toolkit
            stack = {framework: reason, **needs}
            if channel:
                stack[channel] = catalog[channel]["purpose"]
            effort = minutes + base + extra
            caveat = tradeoff
            if framework == "django" and channel == "sse":
                effort += 35
                caveat += ". Add an async iterator and ASGI deployment for streaming"
            if framework == "django" and auth == "demo":
                caveat += ". Use local sessions for the demo"
            if channel == "websocket":
                caveat += ". Review ASGI driver compatibility and connection lifecycle"
            if channel == "polling":
                caveat += ". Update delay is at least one interval in the worst case"
            if channel == "sse":
                caveat += ". Use an authenticated streaming client for header-based auth"
            packs = []
            if framework == "fastapi":
                packs.append("foundation")
            if "sqlite" in needs:
                packs.append("database")
                if framework == "django" and auth in {"demo", "sessions"}:
                    packs.append("auth")
                    caveat = (
                        "Use the separate session dashboard. Starter item API remains read-only. "
                        + caveat
                    )
            starter = "fastapi-lite" if framework == "fastapi" else "django-crud"
            if "postgres" in needs:
                packs.append("postgres")
            if status_feeds:
                packs.append("external-api")
            if "ollama" in needs:
                packs.append("ai")
            if "mqtt" in needs:
                packs.append("iot")
            if csv_readings:
                packs.append("files")
            if channel == "sse" and "twin" in needs:
                packs.append("realtime")
            additional_work = [
                key for key in stack if key not in {framework, "sqlite", "local-auth"}
            ]
            if auth == "none":
                additional_work.append("public-endpoint")
                caveat += ". Starter routes remain protected. Approve a separate public endpoint"
            if framework == "django" and "crud" in features and "auth" not in packs:
                additional_work.append("dashboard-crud")
                caveat += ". Implement owner-scoped browser writes for this configuration"
            if deployment != "loopback":
                additional_work.append("deployment-hardening")
                caveat += ". Review TLS, cookies, hosts, identity and server configuration"
            if deployment == "hosted" and "sqlite" in needs:
                additional_work.append("persistent-storage")
            extra_minutes = {
                key: EXTRA_MINUTES[key] for key in additional_work if key in EXTRA_MINUTES
            }
            effort += sum(extra_minutes.values())
            options.append(
                dict(
                    resources=list(stack),
                    starter=starter,
                    packs=packs,
                    pack_evidence={name: registry[name]["evidence"] for name in packs},
                    resource_evidence={name: catalog[name]["status"] for name in stack},
                    additional_work=additional_work,
                    extra_minutes=extra_minutes,
                    reasons=stack,
                    tradeoff=caveat,
                    estimated_minutes=effort,
                    within_time=effort <= req["hours"] * 60,
                    fallbacks={k: catalog[k]["fallback"] for k in stack},
                )
            )
    feasible = sorted(
        (o for o in options if o["within_time"]), key=lambda o: o["estimated_minutes"]
    )
    if len(feasible) < 2:
        blocks.append(
            "Fewer than two supported options fit. Review scope or supply another validated alternative"
        )
    return {
        "category": req["category"],
        "brief": req,
        "requires_architecture_approval": True,
        "implementation_authorized": False,
        "blockers": blocks,
        "recommendation": None if blocks else feasible[0]["resources"],
        "recommended_packs": [] if blocks else feasible[0]["packs"],
        "missing_requirements": sorted(set(missing)),
        "estimate_basis": "heuristic, not measured",
        "options": sorted(options, key=lambda o: o["estimated_minutes"]),
        "risks": risks,
        "excluded": excluded,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path)
    args = parser.parse_args()
    try:
        result = select(parse_json(args.brief.read_bytes()))
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return 2 if result["blockers"] else 0


if __name__ == "__main__":
    raise SystemExit(main())

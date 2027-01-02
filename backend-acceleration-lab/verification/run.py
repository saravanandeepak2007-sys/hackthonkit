"""Run existing tools offline against disposable local fixtures. No installation."""
from datetime import datetime, timezone
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from process_cleanup import stop_owned_process, verify_port_closed
from readiness import classify_steps, read_deployment_output
import tool_paths

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--profile", choices=("local", "strict"), default="local",
                    help="local permits documented development security warnings; strict requires every check to pass")
options = parser.parse_args()

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
OUT = HERE / "results" / stamp
OUT.mkdir(parents=True)
env = {**os.environ, "UV_CACHE_DIR": str(LAB / ".cache/uv"),
       "npm_config_cache": str(LAB / ".cache/npm"), "PYTHONUTF8": "1",
       "PYTHONDONTWRITEBYTECODE": "1", "NO_COLOR": "1",
       "HYPOTHESIS_STORAGE_DIRECTORY": str(OUT / "hypothesis")}
env.pop("FORCE_COLOR", None)
FAST = tool_paths.python("fastapi-lab")
DJANGO = tool_paths.python("django-lab")
steps = []
servers = []
baseline_paths = [LAB / path for path in ["fastapi-lab/main.py", "fastapi-lab/pyproject.toml", "fastapi-lab/uv.lock",
    "django-lab/config/settings.py", "django-lab/config/urls.py", "django-lab/db.sqlite3",
    "django-lab/pyproject.toml", "django-lab/uv.lock", "js-tools/package.json",
    "js-tools/package-lock.json", "js-tools/smoke.spec.js", "supabase-cli/package.json", "supabase-cli/package-lock.json", "AGENTS.md"]]


def hashes():
    return {str(path.relative_to(LAB)): hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
            for path in baseline_paths}


before = hashes()


def run(name, args, cwd=LAB, timeout=90, extra_env=None):
    command = [str(value) for value in args]
    command[0] = shutil.which(command[0]) or command[0]
    start = time.monotonic()
    log = OUT / f"{name}.log"
    try:
        proc = subprocess.Popen(command, cwd=cwd, env={**env, **(extra_env or {})},
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace",
                                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        try:
            output, _ = proc.communicate(timeout=timeout)
            code = proc.returncode
        except subprocess.TimeoutExpired:
            stop_owned_process(proc)
            output, _ = proc.communicate(timeout=10)
            output += f"\nTIMEOUT after {timeout}s; owned process tree stopped\n"
            code = -1
    except Exception as error:
        output, code = f"{type(error).__name__}: {error}", -1
    log.write_text(output, encoding="utf-8")
    step = {"name": name, "status": "PASS" if code == 0 else "FAIL", "exit_code": code,
            "seconds": round(time.monotonic() - start, 2), "log": str(log.relative_to(HERE)), "command": command}
    steps.append(step)
    print(f'{step["status"]} {name} ({step["seconds"]}s)', flush=True)
    if code:
        print(output[-4000:], flush=True)
    return code == 0


def blocked(name, reason):
    steps.append({"name": name, "status": "BLOCKED", "reason": reason})
    print(f"BLOCKED {name}: {reason}", flush=True)


opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def serve(module, cwd, label):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    log = (OUT / f"{label}-server.log").open("w", encoding="utf-8")
    proc = subprocess.Popen([str(FAST), "-m", "uvicorn", module, "--host", "127.0.0.1", "--port", str(port)],
                            cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT,
                            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
    servers.append((proc, log, port))
    base = f"http://127.0.0.1:{port}"
    for _ in range(100):
        if proc.poll() is not None:
            raise RuntimeError(f"{label} server exited; inspect its log")
        try:
            with opener.open(base + "/health", timeout=1) as response:
                health = json.load(response)
            expected = "mock-ok" if label == "mock" else "ok"
            assert health == {"status": expected}, health
            return base
        except (OSError, urllib.error.URLError):
            time.sleep(0.1)
    raise RuntimeError(f"{label} server did not become ready")


try:
    run("verification-regressions", [FAST, "-m", "pytest", HERE / "test_readiness.py", HERE / "test_process_cleanup.py",
        "-q", "-p", "no:cacheprovider", "--basetemp", OUT / "regression-tmp", "--junitxml", OUT / "regressions.xml"])
    run("versions", [FAST, HERE / "versions.py"])
    for label, executable in [("fastapi", FAST), ("django", DJANGO)]:
        run(f"{label}-dependency-check", ["uv", "pip", "check", "--python", executable])
        run(f"{label}-lock-check", ["uv", "lock", "--check", "--offline"], cwd=LAB / f"{label}-lab")
    for name in ["js-tools", "supabase-cli"]:
        run(f"{name}-dependency-check", [tool_paths.command("npm"), "ls", "--all", "--prefix", tool_paths.TOOLS / name])
    loopback = run("loopback-access", ["node", HERE / "loopback-probe.cjs"], timeout=10)
    if not loopback:
        steps[-1]["status"] = "BLOCKED"
    if loopback:
        run("fastapi-tests", [FAST, "-m", "pytest", HERE / "test_fastapi.py", "-q", "-p", "no:cacheprovider",
                               "--basetemp", OUT / "fastapi-tmp", "--junitxml", OUT / "fastapi.xml"])
    else:
        blocked("fastapi-tests", "Loopback is denied; Python asyncio socketpair cannot start TestClient")
    run("mock-contract-regressions", [FAST, "-m", "pytest", HERE / "test_mock_contract.py", "-q", "-p", "no:cacheprovider",
                                     "--basetemp", OUT / "contract-tmp", "--junitxml", OUT / "contract.xml"])
    run("sqlmodel-tests", [FAST, "-m", "pytest", HERE / "test_sqlmodel.py", "-q", "-p", "no:cacheprovider",
                           "--basetemp", OUT / "sqlmodel-tmp", "--junitxml", OUT / "sqlmodel.xml"])
    run("django-tests", [DJANGO, "-m", "pytest", HERE / "test_django.py", "-q", "-s", "-p", "no:cacheprovider",
                          "--basetemp", OUT / "django-tmp", "--junitxml", OUT / "django.xml"])
    run("django-system-check", [DJANGO, "manage.py", "check"], cwd=LAB / "django-lab")
    run("django-deployment-check", [DJANGO, "manage.py", "check", "--deploy", "--fail-level", "WARNING"], cwd=LAB / "django-lab")
    run("django-secure-deployment-tests", [DJANGO, "-m", "pytest", HERE / "test_deployment.py", "-q", "-s", "-p", "no:cacheprovider",
                                          "--basetemp", OUT / "deployment-tmp", "--junitxml", OUT / "deployment.xml"], timeout=180)
    generated = HERE / "generated"
    generated.mkdir(exist_ok=True)
    original = base = None
    if loopback:
        original = serve("main:app", LAB / "fastapi-lab", "original")
        base = serve("api:app", HERE, "mock")
        steps.append({"name": "loopback-servers", "status": "PASS", "original_health": "ok", "mock_health": "mock-ok"})
        with opener.open(base + "/openapi.json", timeout=5) as response:
            schema = json.load(response)
        (generated / "openapi.json").write_text(json.dumps(schema, indent=2) + "\n", encoding="utf-8")
        schema_ok = True
    else:
        blocked("loopback-servers", "Host policy denies loopback connections")
        schema_ok = run("openapi-export", [FAST, HERE / "export_schema.py", generated / "openapi.json"])
    generated_ok = schema_ok and run("client-generation", [FAST, HERE / "generate_client.py", generated / "openapi.json", generated / "client.ts"])
    if schema_ok:
        run("schemathesis-schema-load", [FAST, HERE / "check_schema.py", generated / "openapi.json"])
    if generated_ok:
        compiled = run("typescript-compilation", [tool_paths.node_bin("js-tools", "tsc"), "-p", HERE / "tsconfig.json"])
        if compiled:
            run("fetch-client-unit", ["node", HERE / "test-client-unit.cjs"])
            if base:
                run("native-fetch-client", ["node", HERE / "test-client.cjs"], extra_env={"LAB_BASE_URL": base})
            else:
                blocked("native-fetch-client", "Live HTTP unavailable; injected-fetch unit tests are separate")
        run("git-worktree", [FAST, HERE / "test_worktree.py", OUT / "git"])
    run("playwright", [tool_paths.node_bin("js-tools", "playwright"), "test", "--config", HERE / "playwright.config.cjs"],
        extra_env={**({"LAB_BASE_URL": base} if base else {}), "LAB_BROWSER_OUTPUT": str(OUT / "browser-results")})
    if not base:
        blocked("playwright-live", "Two live HTTP cases skipped; rendering and route-interception cases run separately")
    for label, url in [("original", original), ("mock", base)]:
        if not url:
            blocked(f"schemathesis-{label}", "No live local server available")
            continue
        run(f"schemathesis-{label}", [tool_paths.executable("fastapi-lab", "schemathesis"), "run", url + "/openapi.json",
            "--checks", "not_a_server_error,status_code_conformance,content_type_conformance,response_schema_conformance",
            "--phases", "examples,coverage,fuzzing", "--max-examples", "10", "--seed", "2027",
            "--max-time", "20", "--generation-database", "none", "--report", "junit", "--report-junit-path", OUT / f"schemathesis-{label}.xml"], cwd=OUT, timeout=60)
except Exception as error:
    steps.append({"name": "runner", "status": "FAIL", "error": f"{type(error).__name__}: {error}"})
    print(f"FAIL runner: {error}", flush=True)
finally:
    cleanup_errors = []
    cleanup_evidence = []
    for proc, log, port in servers:
        try:
            stop_owned_process(proc)
            cleanup_evidence.append(verify_port_closed(port))
        except Exception as error:
            cleanup_errors.append(f"{type(error).__name__}: {error}")
        finally:
            log.close()
    steps.append({"name": "server-cleanup", "status": "FAIL" if cleanup_errors else "PASS",
                  "started_servers": len(servers), "errors": cleanup_errors, "port_evidence": cleanup_evidence})
    steps.append({"name": "existing-files-preserved", "status": "PASS" if before == hashes() else "FAIL"})
    classification = classify_steps(steps, options.profile, read_deployment_output(steps))
    report = {"started_utc": stamp, "completed_utc": datetime.now(timezone.utc).isoformat(),
              **classification, "steps": steps,
              "preservation_baseline": before,
              "notes": ["MCP verification is separate and is not rerun by this offline runner.",
                        "BLOCKED steps are not passing tests; live checks require localhost networking.",
                        "Only recognized warning-only development deployment evidence is advisory for local readiness; strict retains its failure.",
                        "The separate secure deployment tests are mandatory functional checks; real production readiness remains unverified."]}
    for path in [OUT / "summary.json", HERE / "results/latest.json"]:
        path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Report: {OUT / 'summary.json'}", flush=True)
    print(f"Local: {classification['local_rehearsal']['status']}; strict: {classification['strict_verification']['status']}; "
          f"profile: {options.profile}; exit: {classification['exit_code']}; production: UNVERIFIED", flush=True)
sys.exit(classification["exit_code"])

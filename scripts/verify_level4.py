"""Validate all allowed pack combinations, then run the complete local suite."""

import argparse
import itertools
import json
import runpy
from functools import cache

from create_project import ROOT, assemble, manifests, pack_bytes, starter_files


def preflight():
    registry = manifests()
    starters = json.loads((ROOT / "resources/level4/starters.json").read_text(encoding="utf-8"))
    for name, spec in registry.items():
        if not spec["starters"] or set(spec["starters"]) - starters.keys():
            raise ValueError(f"Invalid starters for {name}")
        if spec["evidence"] not in {"local-tested", "template-only", "mock-tested", "live-tested"}:
            raise ValueError(f"Missing verification status for {name}")
        if not spec["files"] or not set(spec["requires"] + spec["conflicts"]) <= registry.keys():
            raise ValueError(f"Invalid manifest for {name}")
        for starter in spec["starters"]:
            assemble(starter, [name])
    # Snapshot invariant files for this exhaustive pass only. Normal exports read afresh.
    load_starter = cache(starter_files)
    read = cache(pack_bytes)
    checked = set()
    count = 0
    for starter in starters:
        names = [name for name, spec in registry.items() if starter in spec["starters"]]
        for size in range(len(names) + 1):
            for subset in itertools.combinations(names, size):
                if any(set(registry[name]["conflicts"]) & set(subset) for name in subset):
                    continue
                _, files = assemble(starter, subset, load_starter=load_starter, read=read)
                for path, data in files.items():
                    # Byte-identical sources recur across optional combinations.
                    if (path, data) in checked:
                        continue
                    if path.endswith((".py", ".json")):
                        checked.add((path, data))
                    if path.endswith(".py"):
                        compile(data, path, "exec")
                    elif path.endswith(".json"):
                        json.loads(data)
                count += 1
    print(
        f"PASS: {count} pack selections assembled in memory. Optional Alembic runtime excluded.",
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args()
    preflight()
    if args.preflight_only:
        raise SystemExit(0)
    # Level 2 runs quality, starter tests, all root tests (including Level 4), and native checks.
    runpy.run_path(str(ROOT / "scripts/verify_level2.py"), run_name="__main__")

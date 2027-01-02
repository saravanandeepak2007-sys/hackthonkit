"""Exercise Git worktrees without initializing or changing the lab's projects."""
from pathlib import Path
import shutil
import subprocess
import sys
import tool_paths

root = Path(sys.argv[1]).resolve()
lab = Path(__file__).resolve().parents[1]
if not root.is_relative_to(lab / "verification" / "results"):
    raise ValueError("Worktree test must remain within verification/results")
repo = root / "repo"
worktree = root / "worktree"
hooks = root / "empty-hooks"
repo.mkdir(parents=True)
hooks.mkdir()


def git(*args, cwd=repo):
    return subprocess.run(["git", "-c", f"safe.directory={cwd.as_posix()}",
                           "-c", f"core.hooksPath={hooks.as_posix()}",
                           "-c", "commit.gpgsign=false", "-c", "user.name=Lab Verification",
                           "-c", "user.email=lab-verification@invalid.example", *args],
                          cwd=cwd, check=True, capture_output=True, text=True).stdout


(repo / "smoke.py").write_text("from fastapi import FastAPI\nfrom sqlmodel import SQLModel\nassert FastAPI().openapi()['openapi'].startswith('3.')\nprint('PASS Python imports from Git worktree')\n")
shutil.copyfile(lab / "verification/generated/client.ts", repo / "client.ts")
git("init", "--initial-branch=main")
git("add", "smoke.py", "client.ts")
git("commit", "-m", "Disposable worktree verification")
git("worktree", "add", "-b", "rehearsal", str(worktree))
try:
    assert (worktree / ".git").is_file()
    subprocess.run([str(tool_paths.python("fastapi-lab")), "smoke.py"], cwd=worktree, check=True)
    subprocess.run([str(tool_paths.node_bin("js-tools", "tsc")), "--ignoreConfig", "--strict", "--noEmit",
                    "--target", "ES2022", "--lib", "ES2022,DOM", "client.ts"], cwd=worktree, check=True)
    (worktree / "client.ts").write_text((worktree / "client.ts").read_text() + "\n// isolated worktree change\n")
    assert "isolated worktree change" not in (repo / "client.ts").read_text()
    assert git("status", "--porcelain", cwd=worktree).strip() == "M client.ts"
    assert not git("status", "--porcelain").strip()
    git("restore", "client.ts", cwd=worktree)
finally:
    # Both resolved paths were checked against the approved result directory.
    git("worktree", "remove", str(worktree))
assert len(git("worktree", "list", "--porcelain").split("worktree ")) == 2
print("PASS Git branch isolation, Python imports, TypeScript compilation, clean worktree removal")

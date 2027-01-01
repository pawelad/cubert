"""Check what review:agy passes to agy, and when it fails."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from tests.support import ROOT, commit_all, project_env, run

TASK = ROOT / "template/.config/mise/tasks/review/agy"
STUB = """#!/usr/bin/env python3
import json, os, sys
open(os.environ["CALLS"], "a").write(json.dumps(sys.argv[1:]) + "\\n")
print(os.environ.get("REVIEW", "src.py:1: a finding"))
sys.exit(int(os.environ.get("STATUS", "0")))
"""


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """Create a branch with one commit, one edit and one untracked file."""
    root = tmp_path / "repo"
    root.mkdir()
    run(["git", "-c", "init.defaultBranch=main", "init", "--quiet"], root)
    (root / "src.py").write_text("a = 1\n")
    commit_all(root, "chore: base")
    run(["git", "switch", "--quiet", "-c", "feature"], root)
    (root / "src.py").write_text("committed = 1\n")
    commit_all(root, "feat: change")
    (root / "src.py").write_text("committed = 1\nedited = 1\n")
    (root / "new file.py").write_text("untracked = 1\n")
    return root


def review(
    repo: Path, **env_vars: str
) -> tuple[subprocess.CompletedProcess[str], dict[str, str]]:
    """Run the task with a stub agy, and return the result and agy's options."""
    tools = repo.parent / "bin"
    tools.mkdir(exist_ok=True)
    (tools / "agy").write_text(STUB)
    (tools / "agy").chmod(0o755)
    calls = repo.parent / "calls"
    calls.write_text("")
    env = project_env()
    env.update(env_vars, PATH=f"{tools}{os.pathsep}{env['PATH']}", CALLS=str(calls))
    result = subprocess.run(  # noqa: S603
        ["bash", TASK],  # noqa: S607
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    lines = calls.read_text().splitlines()
    if not lines:
        return result, {}
    args = json.loads(lines[0])
    assert args[0] == "--model"
    return result, {
        "model": args[1],
        "settings": args[2].removeprefix("--settings="),
        "prompt": args[3].removeprefix("-p="),
    }


def test_the_default_range_is_the_branch_and_its_uncommitted_work(repo: Path) -> None:
    base = run(["git", "rev-parse", "main"], repo).strip()

    result, agy = review(repo)

    assert result.returncode == 0, result.stderr
    assert result.stdout == "src.py:1: a finding\n"
    assert f"the commits in {base}..HEAD and any uncommitted changes" in agy["prompt"]
    assert "Do not search the web" in agy["prompt"]
    assert agy["model"] == "gemini-4-carbon-high"


def test_the_settings_deny_writes_and_let_a_worktree_read_git(
    repo: Path, tmp_path: Path
) -> None:
    worktree = tmp_path / "tree"
    run(["git", "worktree", "add", "--quiet", "-b", "other", str(worktree)], repo)
    (worktree / "src.py").write_text("other = 1\n")

    result, agy = review(worktree)

    assert result.returncode == 0, result.stderr
    permissions = json.loads(agy["settings"])["permissions"]
    assert f"read_file({(repo / '.git').resolve()})" in permissions["allow"]
    assert {"write_file(*)", f"write_file({worktree.resolve()})"} <= set(
        permissions["deny"]
    )


def test_inline_puts_every_change_in_the_prompt(repo: Path) -> None:
    result, agy = review(repo, usage_inline="true", usage_model="claude-opus-5-5-high")

    assert result.returncode == 0, result.stderr
    for line in ["+committed = 1", "+edited = 1", "+untracked = 1"]:
        assert line in agy["prompt"]
    assert "Do not call any tools" in agy["prompt"]
    assert agy["model"] == "claude-opus-5-5-high"


@pytest.mark.parametrize("end", ["HEAD", "feature"])
def test_a_start_that_moved_ahead_adds_no_reversed_changes(
    repo: Path, end: str
) -> None:
    (repo / "new file.py").unlink()
    run(["git", "stash", "--quiet"], repo)
    run(["git", "switch", "--quiet", "main"], repo)
    (repo / "later.py").write_text("later = 1\n")
    commit_all(repo, "feat: later")
    run(["git", "switch", "--quiet", "feature"], repo)

    result, agy = review(repo, usage_range=f"main..{end}", usage_inline="true")

    assert result.returncode == 0, result.stderr
    assert "+committed = 1" in agy["prompt"]
    assert "later" not in agy["prompt"]


def test_an_explicit_range_leaves_out_uncommitted_work(repo: Path) -> None:
    result, agy = review(repo, usage_range="main..feature", usage_inline="true")

    assert result.returncode == 0, result.stderr
    assert "+committed = 1" in agy["prompt"]
    assert "edited" not in agy["prompt"]
    assert "uncommitted" not in agy["prompt"]


@pytest.mark.parametrize(
    ("env_vars", "error"),
    [
        ({"REVIEW": ""}, "run this again with --inline"),
        ({"REVIEW": "", "STATUS": "3"}, "agy failed"),
    ],
)
def test_an_empty_or_failed_review_fails(
    repo: Path, env_vars: dict[str, str], error: str
) -> None:
    result, _ = review(repo, **env_vars)

    assert result.returncode == 1
    assert error in result.stderr


@pytest.mark.parametrize(
    ("usage_range", "error"),
    [
        ("feature..feature", "nothing to review"),
        ("main", "is not a range"),
        ("main...HEAD", "two dots"),
        ("nope..HEAD", "cannot read the range"),
    ],
)
def test_a_bad_range_never_calls_agy(repo: Path, usage_range: str, error: str) -> None:
    result, agy = review(repo, usage_range=usage_range)

    assert result.returncode == 1
    assert error in result.stderr
    assert agy == {}


def test_a_large_diff_never_calls_agy(repo: Path) -> None:
    (repo / "big.txt").write_text("0123456789\n" * 7000)

    result, agy = review(repo)

    assert result.returncode == 1
    assert "pass smaller ranges" in result.stderr
    assert agy == {}

"""Check the actions-lock hk step: silent on a clean run, loud on a gap."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.support import ROOT, run

pytestmark = pytest.mark.skipif(
    shutil.which("gh-actions-lock") is None or shutil.which("pkl") is None,
    reason="needs gh-actions-lock and pkl on PATH",
)

WORKFLOW = """\
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - run: echo hi
"""


@pytest.fixture(scope="module")
def check() -> str:
    base = ROOT / "template/.config/hk/base.pkl"
    config = json.loads(run(["pkl", "eval", "--format", "json", str(base)], ROOT))
    return config["steps"]["actions-lock"]["check"]


@pytest.fixture
def project(tmp_path: Path) -> Path:
    workflows = tmp_path / ".github/workflows"
    workflows.mkdir(parents=True)
    (workflows / "ci.yml").write_text(WORKFLOW)
    (workflows / "actions.lock").write_text(
        "version: 'v0.0.3'\nworkflows:\n    '.github/workflows/ci.yml':\n"
    )
    run(["git", "init", "--quiet"], tmp_path)
    return tmp_path


def run_check(check: str, project: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603
        ["sh", "-c", check],  # noqa: S607
        cwd=project,
        capture_output=True,
        text=True,
        check=False,
    )


def test_actions_lock_prints_nothing_on_a_clean_run(check: str, project: Path) -> None:
    result = run_check(check, project)

    assert result.returncode == 0, result.stderr
    assert result.stdout + result.stderr == ""


def test_actions_lock_prints_the_unlocked_action_and_the_fix(
    check: str, project: Path
) -> None:
    workflow = project / ".github/workflows/ci.yml"
    workflow.write_text(WORKFLOW + "      - uses: actions/checkout@v4\n")

    result = run_check(check, project)

    assert result.returncode == 1
    assert "not-pinned" in result.stderr
    assert "Fix: gh-actions-lock" in result.stderr

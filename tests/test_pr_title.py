"""Run the title check of the PR title workflow as the runner does."""

from __future__ import annotations

import os
import shutil
import subprocess
import textwrap
from typing import TYPE_CHECKING

import pytest

from tests.support import ROOT

if TYPE_CHECKING:
    from pathlib import Path

WORKFLOW = ROOT / "template/.github/workflows/pr-title.yml"


def check(cwd: Path, title: str) -> subprocess.CompletedProcess[str]:
    """Run the last `run:` block of the workflow on `title`."""
    script = textwrap.dedent(WORKFLOW.read_text().rpartition("run: |\n")[2])
    checks = cwd / ".config/hk/checks"
    checks.mkdir(parents=True)
    shutil.copy(ROOT / "template/.config/hk/checks/check_commit_scope.py", checks)
    return subprocess.run(  # noqa: S603
        ["bash", "-e", "-c", script],  # noqa: S607
        cwd=cwd,
        env={**os.environ, "TITLE": title},
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize(
    "title", ["feat: add a map", "fix(api)!: drop v1", "revert: feat: add a map"]
)
def test_conventional_title_passes(tmp_path: Path, title: str) -> None:
    result = check(tmp_path, title)

    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize(
    ("title", "fix"),
    [
        ('Revert "feat: add a map"', "revert: <subject>"),
        ("feat(Map): add a map", "kebab-case scope"),
        ("feat: add a map \u2014 finally", "without an em dash"),
    ],
)
def test_wrong_title_fails_and_names_the_fix(
    tmp_path: Path, title: str, fix: str
) -> None:
    result = check(tmp_path, title)

    assert result.returncode == 1
    assert fix in result.stdout

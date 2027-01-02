"""Check that the render harness accepts only a failure of the named hk step."""

from __future__ import annotations

import subprocess
from typing import TYPE_CHECKING

import pytest

from tests.support import ROOT, run

if TYPE_CHECKING:
    from pathlib import Path


@pytest.mark.parametrize(
    ("hk_output", "hk_status", "status"),
    [
        ("notes.md: wrong", 1, 0),
        ("all good", 0, 1),
        ("Error: unknown step 'prose' for hook 'pre-commit'.", 1, 1),
    ],
)
def test_expect_hook_failure(
    tmp_path: Path, hk_output: str, hk_status: int, status: int
) -> None:
    run(["git", "init", "--quiet"], tmp_path)
    run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "--quiet",
         "--no-verify", "--allow-empty", "-m", "chore: base"],
        tmp_path,
    )  # fmt: skip
    script = f"""
      source '{ROOT}/scripts/render_fixtures.sh'
      mise() {{ echo "$HK_OUTPUT"; return {hk_status}; }}
      expect_hook_failure prose prose
    """

    result = subprocess.run(  # noqa: S603
        ["bash", "-c", script],  # noqa: S607
        cwd=tmp_path,
        env={"PATH": "/usr/bin:/bin:/opt/homebrew/bin", "HK_OUTPUT": hk_output},
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == status, result.stdout + result.stderr

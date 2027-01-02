"""Check that test:python skips only for a missing pytest, never for a uv error."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from tests.support import ROOT

TASK = ROOT / "template/.config/mise/tasks/test/[% if python %]python[% endif %]"
# `uv run python -c <code>` gives the probe status, and `uv run pytest` the test status.
STUB_UV = """#!/bin/sh
case "$2 $4" in
  "python import importlib"*) echo "uv error" >&2; exit "$PROBE" ;;
  "python "*) exit 1 ;;
  pytest*) echo "ran pytest"; exit "$TESTS" ;;
esac
"""


@pytest.mark.parametrize(
    ("probe", "tests", "status", "output"),
    [
        (0, 0, 0, "ran pytest"),
        (0, 1, 1, "ran pytest"),
        (0, 5, 0, "no tests collected"),
        (3, 0, 0, "pytest is not installed"),
        (2, 0, 2, "uv error"),
        (127, 0, 127, "uv error"),
    ],
)
def test_status_follows_uv_and_pytest(
    tmp_path: Path, probe: int, tests: int, status: int, output: str
) -> None:
    (tmp_path / "uv").write_text(STUB_UV)
    (tmp_path / "uv").chmod(0o755)
    env = {**os.environ, "PROBE": str(probe), "TESTS": str(tests)}
    env["PATH"] = f"{tmp_path}{os.pathsep}{env['PATH']}"

    result = subprocess.run(  # noqa: S603
        ["bash", str(TASK)],  # noqa: S607
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == status, result.stderr
    assert output in result.stdout + result.stderr
    assert ("ran pytest" in result.stdout) == (probe == 0)

"""Check the betterleaks hk step: silent on a clean run, loud on a finding."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.support import ROOT, run

pytestmark = pytest.mark.skipif(
    shutil.which("betterleaks") is None or shutil.which("pkl") is None,
    reason="needs betterleaks and pkl on PATH",
)


@pytest.fixture(scope="module")
def check() -> str:
    base = ROOT / "template/.config/hk/base.pkl"
    config = json.loads(run(["pkl", "eval", "--format", "json", str(base)], ROOT))
    return config["steps"]["betterleaks"]["check"]


def run_check(check: str, project: Path, text: str) -> subprocess.CompletedProcess[str]:
    (project / "notes.txt").write_text(text)
    return subprocess.run(  # noqa: S603
        ["sh", "-c", check.replace("{{files}}", "notes.txt")],  # noqa: S607
        cwd=project,
        capture_output=True,
        text=True,
        check=False,
    )


def test_betterleaks_prints_nothing_on_a_clean_run(check: str, tmp_path: Path) -> None:
    result = run_check(check, tmp_path, "hello\n")

    assert result.returncode == 0, result.stderr
    assert result.stdout + result.stderr == ""


def test_betterleaks_prints_a_finding_without_color_and_fails(
    check: str, tmp_path: Path
) -> None:
    # Built at runtime, so the repository scan does not flag this file.
    token = "ghp_" + "1234567890abcdefghijABCDEFGHIJ123456"

    result = run_check(check, tmp_path, f"token: {token}\n")

    output = result.stdout + result.stderr
    assert result.returncode == 1
    assert "leaks found: 1" in output
    assert "notes.txt" in output
    assert token not in output
    assert "\x1b[" not in output

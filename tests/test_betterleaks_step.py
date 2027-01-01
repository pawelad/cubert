"""Check the betterleaks hk step: silent on a clean run, loud on a finding."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.support import ROOT, run

# Built at runtime, so the repository scan does not flag this file.
TOKEN = "ghp_" + "1234567890abcdefghijABCDEFGHIJ123456"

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


def test_betterleaks_prints_a_redacted_finding_with_its_file_and_line(
    check: str, tmp_path: Path
) -> None:
    result = run_check(check, tmp_path, f"first\nsecond\ntoken: {TOKEN}\n")

    output = result.stdout + result.stderr
    assert result.returncode == 1
    assert "leaks found: 1" in output
    assert "notes.txt" in output
    assert re.search(r"^\W*3\W+token: REDACTED", output, re.MULTILINE)
    assert TOKEN not in output
    assert "\x1b[" not in output


def test_betterleaks_applies_a_root_config(check: str, tmp_path: Path) -> None:
    (tmp_path / ".betterleaks.toml").write_text(
        """filter = '''
finding.rule_id in ["github-pat"] && matchesAny(attributes["path"], [`^notes`])
'''

[extend]
useDefault = true
"""
    )

    result = run_check(check, tmp_path, f"token: {TOKEN}\n")

    assert result.returncode == 0, result.stdout + result.stderr


def test_betterleaks_skips_a_secret_in_a_root_ignore_file(
    check: str, tmp_path: Path
) -> None:
    digest = hashlib.sha256(TOKEN.encode()).hexdigest()
    (tmp_path / ".betterleaksignore").write_text(f"{digest}\n")

    result = run_check(check, tmp_path, f"token: {TOKEN}\n")

    assert result.returncode == 0, result.stdout + result.stderr

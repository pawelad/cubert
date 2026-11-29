"""Check the zizmor hk step: silent on a clean run, with findings and warnings kept."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.support import ROOT, load_script, run

check_zizmor = load_script("template/.config/hk/checks/check_zizmor.py")

pytestmark = pytest.mark.skipif(
    shutil.which("zizmor") is None or shutil.which("pkl") is None,
    reason="needs zizmor and pkl on PATH",
)

UNPINNED = """\
on: push
permissions: {}
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          persist-credentials: false
"""


@pytest.fixture(scope="module")
def argv() -> list[str]:
    base = ROOT / "template/.config/hk/base.pkl"
    config = json.loads(run(["pkl", "eval", "--format", "json", str(base)], ROOT))
    command: list[str] = config["steps"]["zizmor"]["check"]["command"]["argv"]
    # The step runs from a project root, where `.config/` is the template's copy.
    script = ROOT / "template" / command[0]
    return [str(script) if script.is_file() else command[0], *command[1:]]


# cubert's own workflow and lockfile, so zizmor sees the lockfile that projects have.
@pytest.fixture
def project(tmp_path: Path) -> Path:
    workflows = tmp_path / ".github/workflows"
    workflows.mkdir(parents=True)
    for name in ("pr-title.yml", "actions.lock"):
        shutil.copy(ROOT / ".github/workflows" / name, workflows)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)  # noqa: S607
    return tmp_path


def run_check(
    argv: list[str], project: Path, *files: str, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    index = argv.index("{{files}}")
    command = [*argv[:index], *files, *argv[index + 1 :]]
    return subprocess.run(  # noqa: S603
        command,
        cwd=project,
        env={**os.environ, **(env or {})},
        capture_output=True,
        text=True,
        check=False,
    )


# hk forces color, and zizmor then colors the lines that the step drops.
@pytest.mark.parametrize("env", [{}, {"FORCE_COLOR": "1"}], ids=["plain", "color"])
def test_clean_workflow_with_a_lockfile_prints_nothing(
    argv: list[str], project: Path, env: dict[str, str]
) -> None:
    result = run_check(argv, project, ".github/workflows/pr-title.yml", env=env)

    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout + result.stderr == ""


def test_finding_is_reported_with_its_summary(argv: list[str], project: Path) -> None:
    (project / ".github/workflows/bad.yml").write_text(UNPINNED)

    result = run_check(argv, project, ".github/workflows/bad.yml")

    assert result.returncode != 0
    assert "error[unpinned-uses]" in result.stdout
    assert "findings" in result.stdout


def test_unparsable_workflow_keeps_its_warning(argv: list[str], project: Path) -> None:
    (project / ".github/workflows/broken.yml").write_text("on: [\n")

    result = run_check(
        argv, project, ".github/workflows/pr-title.yml", ".github/workflows/broken.yml"
    )

    assert "failed to parse input" in result.stderr


def test_missing_zizmor_states_the_fix(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))

    assert check_zizmor.main(["ci.yml"]) == 1
    assert "Fix: mise install" in capsys.readouterr().err

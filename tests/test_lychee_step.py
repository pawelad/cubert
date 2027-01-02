"""Check the lychee hk step: config layers, path skips, anchors and clean-run output."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.support import ROOT, run

pytestmark = pytest.mark.skipif(
    shutil.which("lychee") is None or shutil.which("pkl") is None,
    reason="needs lychee and pkl on PATH",
)


@pytest.fixture(scope="module")
def check() -> str:
    base = ROOT / "template/.config/hk/base.pkl"
    config = json.loads(run(["pkl", "eval", "--format", "json", str(base)], ROOT))
    return config["steps"]["lychee"]["check"]


@pytest.fixture
def project(tmp_path: Path) -> Path:
    (tmp_path / ".config").mkdir()
    shutil.copy(ROOT / "template/.config/lychee.toml", tmp_path / ".config")
    for path in ("legacy/old.md", "docs/new.md"):
        (tmp_path / path).parent.mkdir(parents=True)
        (tmp_path / path).write_text("[gone](missing.md)\n")
    run(["git", "init", "--quiet"], tmp_path)
    return tmp_path


def run_check(
    check: str, project: Path, *files: str
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603
        ["sh", "-c", check.replace("{{files}}", " ".join(files))],  # noqa: S607
        cwd=project,
        capture_output=True,
        text=True,
        check=False,
    )


def test_lychee_skips_a_file_that_the_project_exclude_path_matches(
    check: str, project: Path
) -> None:
    (project / "lychee.toml").write_text('exclude_path = ["/legacy/"]\n')

    result = run_check(check, project, "legacy/old.md", "docs/new.md")

    assert result.returncode != 0
    assert "docs/new.md" in result.stdout
    assert "legacy/old.md" not in result.stdout


def test_lychee_passes_when_the_project_exclude_path_matches_every_file(
    check: str, project: Path
) -> None:
    (project / "lychee.toml").write_text('exclude_path = ["/legacy/"]\n')

    assert run_check(check, project, "legacy/old.md").returncode == 0


def test_lychee_checks_every_file_without_a_project_config(
    check: str, project: Path
) -> None:
    result = run_check(check, project, "legacy/old.md", "docs/new.md")

    assert result.returncode != 0
    assert "legacy/old.md" in result.stdout
    assert "docs/new.md" in result.stdout


def test_lychee_prints_nothing_on_a_clean_run(check: str, project: Path) -> None:
    (project / "docs/new.md").write_text("[old](../legacy/old.md)\n")

    result = run_check(check, project, "docs/new.md")

    assert result.returncode == 0, result.stdout
    assert result.stdout + result.stderr == ""


def test_lychee_fails_on_a_link_to_a_missing_heading(check: str, project: Path) -> None:
    (project / "legacy/old.md").write_text("# Old\n\n## Kept section\n")
    (project / "docs/new.md").write_text(
        "[kept](../legacy/old.md#kept-section)\n[moved](../legacy/old.md#moved)\n"
    )

    result = run_check(check, project, "docs/new.md")

    assert result.returncode != 0
    assert "old.md#moved" in result.stdout
    assert "old.md#kept-section" not in result.stdout


def test_lychee_finds_a_broken_link_in_a_tracked_file_that_did_not_change(
    check: str, project: Path
) -> None:
    (project / "legacy/old.md").write_text("# Old\n\n## Renamed\n")
    (project / "docs/new.md").write_text("[moved](../legacy/old.md#section)\n")
    (project / "docs/draft.md").write_text("[untracked](nowhere.md)\n")
    run(["git", "add", "docs/new.md"], project)

    result = run_check(check, project, "legacy/old.md")

    assert result.returncode != 0
    assert "old.md#section" in result.stdout
    assert "nowhere.md" not in result.stdout


def test_lychee_skips_a_frozen_or_deleted_tracked_file(
    check: str, project: Path
) -> None:
    (project / "docs/new.md").write_text("# New\n")
    frozen = project / "docs/vendor/upstream.md"
    frozen.parent.mkdir()
    frozen.write_text("[gone](missing.md)\n")
    run(["git", "add", "--all"], project)
    (project / "legacy/old.md").unlink()

    result = run_check(check, project, "docs/new.md")

    assert result.returncode == 0, result.stdout


def test_lychee_accepts_a_github_link_to_a_source_line(
    check: str, project: Path
) -> None:
    (project / "legacy/old.md").write_text("# Old\n")
    (project / "docs/new.md").write_text("[line](../legacy/old.md?plain=1#L1)\n")

    result = run_check(check, project, "docs/new.md")

    assert result.returncode == 0, result.stdout


def test_lychee_skips_a_tracked_symlink(check: str, project: Path) -> None:
    (project / "legacy/old.md").write_text("# Old\n")
    (project / "docs/new.md").write_text("[old](../legacy/old.md)\n")
    (project / "NEW.md").symlink_to("docs/new.md")
    run(["git", "add", "--all"], project)

    result = run_check(check, project, "docs/new.md")

    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize("exclude", ['List("legacy/")', 'Regex("old[.]md$")'])
def test_lychee_skips_a_slash_or_regex_exclude(project: Path, exclude: str) -> None:
    base = ROOT / "template/.config/hk/base.pkl"
    (project / "hk.pkl").write_text(
        f'amends "{base}"\nsteps {{ ["lychee"] {{ exclude = {exclude} }} }}\n'
    )
    config = json.loads(run(["pkl", "eval", "--format", "json", "hk.pkl"], project))
    (project / "docs/new.md").write_text("# New\n")
    run(["git", "add", "--all"], project)

    check = config["steps"]["lychee"]["check"]
    result = run_check(check, project, "docs/new.md")

    assert result.returncode == 0, result.stdout

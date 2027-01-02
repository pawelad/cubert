"""Test the python-version check that hk runs on mise.toml and .python-version files."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.support import load_script

SCRIPT = "template/.config/hk/checks/check_python_version.py"
check_python_version = load_script(SCRIPT)

MISE = '[tools]\npython = "3.14.11"\n'
# As in the template: a global gitignore often hides the file.
GITIGNORE = "!.python-version\n"


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    subprocess.run(["git", "init", "--quiet"], cwd=tmp_path, check=True)  # noqa: S607
    (tmp_path / "mise.toml").write_text(MISE)
    (tmp_path / ".gitignore").write_text(GITIGNORE)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_exact_match_passes(project: Path) -> None:
    (project / ".python-version").write_text("3.14.11\n")
    assert check_python_version.main([]) == 0


@pytest.mark.parametrize("version", ["3.14.8", "3.14"])
def test_another_patch_or_a_line_fails_with_the_exact_fix(
    project: Path, capsys: pytest.CaptureFixture[str], version: str
) -> None:
    (project / ".python-version").write_text(f"{version}\n")
    assert check_python_version.main([]) == 1
    assert capsys.readouterr().out == (
        f".python-version: {version} does not match mise.toml python (3.14.11)."
        " Fix: write 3.14.11. To change Python, edit mise.toml instead\n"
    )


@pytest.mark.parametrize(
    "config", ['[tools]\nuv = "0.14.0"\n', '[tools]\npython = "3.14"\n', ""]
)
def test_a_project_without_an_exact_python_pin_is_skipped(
    project: Path, config: str
) -> None:
    (project / "mise.toml").write_text(config)
    (project / ".python-version").write_text("3.13\n")
    assert check_python_version.main([]) == 0
    assert check_python_version.main(["--fix"]) == 0
    assert (project / ".python-version").read_text() == "3.13\n"


@pytest.mark.parametrize(
    "spec", ['{ version = "3.14.11", compile = false }', '["3.14.11", "3.13.18"]']
)
def test_a_table_or_list_pin_is_read(project: Path, spec: str) -> None:
    (project / "mise.toml").write_text(f"[tools]\npython = {spec}\n")
    (project / ".python-version").write_text("3.14.11\n")
    assert check_python_version.main([]) == 0
    (project / ".python-version").write_text("3.13.18\n")
    assert check_python_version.main([]) == 1


def test_each_drifted_file_is_reported_and_ignored_files_are_skipped(
    project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (project / ".gitignore").write_text(f"{GITIGNORE}vendor/\n")
    versions = {".": "3.14.11", "apps/api": "3.14", "apps/web": "3.13", "vendor": "3.9"}
    for directory, version in versions.items():
        (project / directory).mkdir(parents=True, exist_ok=True)
        (project / directory / ".python-version").write_text(f"{version}\n")

    assert check_python_version.main([]) == 1
    reported = [line.split(":")[0] for line in capsys.readouterr().out.splitlines()]
    assert reported == ["apps/api/.python-version", "apps/web/.python-version"]

    assert check_python_version.main(["--fix"]) == 0
    assert check_python_version.main([]) == 0
    assert (project / "vendor/.python-version").read_text() == "3.9\n"


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("3.14\n", "3.14.11\n"),
        ("# uv reads this\n3.14.8", "# uv reads this\n3.14.11\n"),
        ("", "3.14.11\n"),
    ],
)
def test_fix_writes_the_pin_and_keeps_comments(
    project: Path, before: str, after: str
) -> None:
    path = project / ".python-version"
    path.write_text(before)
    assert check_python_version.main(["--fix"]) == 0
    assert path.read_text() == after


def test_a_nested_mise_config_governs_the_files_below_it(
    project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (project / "legacy/app").mkdir(parents=True)
    (project / "legacy/mise.toml").write_text('[tools]\npython = "3.13.18"\n')
    path = project / "legacy/app/.python-version"
    path.write_text("3.13\n")

    assert check_python_version.main([]) == 1
    assert "legacy/mise.toml python (3.13.18)" in capsys.readouterr().out
    # An upgrade moves only the root pin, which nothing copies here.
    assert check_python_version.main(["--tools"]) == 0
    assert capsys.readouterr().out == ""
    assert check_python_version.main(["--fix"]) == 0
    assert path.read_text() == "3.13.18\n"


def test_a_nested_mise_config_without_python_inherits_the_root_pin(
    project: Path,
) -> None:
    (project / "infra").mkdir()
    (project / "infra/mise.toml").write_text('[env]\nREGION = "eu"\n')
    path = project / "infra/.python-version"
    path.write_text("3.14\n")
    assert check_python_version.main(["--fix"]) == 0
    assert path.read_text() == "3.14.11\n"


def test_tools_lists_python_only_when_a_file_copies_it(
    project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert check_python_version.main(["--tools"]) == 0
    assert capsys.readouterr().out == ""
    (project / ".python-version").write_text("3.14\n")
    assert check_python_version.main(["--tools"]) == 0
    assert capsys.readouterr().out == "python 3.14.11\n"


def test_runs_when_the_python_that_the_file_names_is_missing(project: Path) -> None:
    (project / ".python-version").write_text("3.14.99\n")
    # uv looks for the file from the script's directory, so copy it into the project.
    script = project / ".config/hk/checks/check_python_version.py"
    script.parent.mkdir(parents=True)
    shutil.copy2(Path(__file__).resolve().parent.parent / SCRIPT, script)
    result = subprocess.run(  # noqa: S603
        [script],
        env={**os.environ, "UV_PYTHON_DOWNLOADS": "never"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert "does not match mise.toml python (3.14.11)" in result.stdout, result.stderr


def test_file_in_a_non_ascii_path_is_checked(project: Path) -> None:
    (project / "app-\u00e9").mkdir()
    (project / "app-\u00e9/.python-version").write_text("3.13.1\n")
    assert check_python_version.main([]) == 1

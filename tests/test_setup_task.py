"""Check that setup pins the release that minimum_release_age allows (stub mise)."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.support import project_env, render_template

pytestmark = pytest.mark.skipif(
    shutil.which("copier") is None or shutil.which("uv") is None,
    reason="needs copier and uv on PATH",
)

# `mise latest` applies the cutoff. hk 2.99.0 stands in for the newest allowed release,
# and young-tool has no release that old.
STUB_MISE = """#!/bin/sh
printf '%s\\n' "$*" >> "$CALLS"
case "$1" in
  latest)
    case "$2" in hk*) echo 2.99.0 ;; young-tool*) exit 1 ;; *) echo 1.0.0 ;; esac ;;
esac
"""


@pytest.fixture
def project(tmp_path: Path) -> Path:
    return render_template(tmp_path)


def setup(
    tmp_path: Path, project: Path, stub: str = STUB_MISE
) -> subprocess.CompletedProcess[str]:
    """Run setup with a stub mise that logs each call to `tmp_path/calls`."""
    tools = tmp_path / "bin"
    tools.mkdir(exist_ok=True)
    (tools / "mise").write_text(stub)
    (tools / "mise").chmod(0o755)
    calls = tmp_path / "calls"
    env = project_env()
    env.update(PATH=f"{tools}{os.pathsep}{env['PATH']}", CALLS=str(calls), CI="1")
    subprocess.run(["git", "init", "--quiet"], cwd=project, check=True)  # noqa: S607
    return subprocess.run(
        ["bash", ".config/mise/tasks/setup"],  # noqa: S607
        cwd=project,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def run_setup(
    tmp_path: Path, project: Path, config: str | None, required: str = ""
) -> list[list[str]]:
    """Run setup with the stub and return the `mise use` requests, one list per call."""
    if config is not None:
        (project / "mise.toml").write_text(config)
    with (project / ".config/mise/required-tools").open("a") as file:
        file.write(required)
    result = setup(tmp_path, project)
    assert result.returncode == 0, result.stdout + result.stderr
    calls = tmp_path / "calls"
    prefix = "use --path mise.toml --pin "
    return [
        line.removeprefix(prefix).split()
        for line in calls.read_text().splitlines()
        if line.startswith(prefix)
    ]


def test_setup_pins_seeded_latest_tools_to_their_allowed_release(
    tmp_path: Path, project: Path
) -> None:
    [requests] = run_setup(tmp_path, project, None)

    assert "jq@1.0.0" in requests
    assert not [r for r in requests if r.endswith(("@latest", "@lts"))]
    # The template seeds the hk release that its shared config needs.
    assert not [r for r in requests if r.startswith("hk@")]


def test_setup_keeps_a_tool_on_its_major(tmp_path: Path, project: Path) -> None:
    with (project / ".config/mise/required-tools").open("a") as file:
        file.write("demo@2\n")
    seeded = run_setup(tmp_path, project, '[tools]\nuv = "1.0.0"\ndemo = "2"\n')
    added = run_setup(tmp_path, project, '[tools]\nuv = "1.0.0"\n')[-1]

    assert "demo@1.0.0" in [request for call in seeded for request in call]
    assert "demo@1.0.0" in added
    assert "latest demo@2" in (tmp_path / "calls").read_text().splitlines()


def test_setup_pins_added_tools_with_their_options_and_scopes(
    tmp_path: Path, project: Path
) -> None:
    requests = run_setup(tmp_path, project, '[tools]\nuv = "1.0.0"\n')

    added = requests[-1]
    assert "hk@2.99.0" in added
    assert "node@1.0.0" in added
    assert "yamllint[python=3.14]@1.0.0" in added
    assert "npm:@fission-ai/openspec@1.0.0" in added


# The stub's newest allowed fnox is 1.0.0, below the minimum that the list sets.
def test_setup_raises_an_added_tool_to_its_minimum(
    tmp_path: Path, project: Path
) -> None:
    requests = run_setup(tmp_path, project, '[tools]\nuv = "1.0.0"\n', "fnox>=1.50.0\n")

    added = requests[-1]
    assert "fnox@1.50.0" in added
    assert "hk@2.99.0" in added


def test_setup_raises_a_seeded_tool_to_its_minimum_in_one_pass(
    tmp_path: Path, project: Path
) -> None:
    [requests] = run_setup(tmp_path, project, None, "dprint>=2.0.0\n")

    assert "dprint@2.0.0" in requests


def test_setup_pins_the_minimum_when_the_cutoff_hides_every_release(
    tmp_path: Path, project: Path
) -> None:
    requests = run_setup(
        tmp_path, project, '[tools]\nuv = "1.0.0"\n', "young-tool>=3.0.0\n"
    )

    assert "young-tool@3.0.0" in requests[-1]


def test_setup_names_the_fix_when_a_mise_call_fails(
    tmp_path: Path, project: Path
) -> None:
    failing = STUB_MISE.replace('case "$1" in', 'case "$1" in\n  use) exit 1 ;;')

    result = setup(tmp_path, project, failing)

    assert result.returncode == 1
    assert result.stderr.count("rerun mise run setup") == 1


def test_setup_fails_on_upgrade_keep_major_and_names_its_replacement(
    tmp_path: Path, project: Path
) -> None:
    (project / "mise.toml").write_text('[env]\nUPGRADE_KEEP_MAJOR = "node"\n')

    result = setup(tmp_path, project)

    assert result.returncode == 1
    assert "UPGRADE_KEEP_LINE replaces UPGRADE_KEEP_MAJOR" in result.stderr


@pytest.mark.parametrize(("verify", "locks"), [("1", True), ("0", False)])
def test_setup_relocks_actions_only_when_the_lockfile_fails_verification(
    tmp_path: Path, project: Path, verify: str, locks: bool
) -> None:
    # A template update can bump an action ref and leave an existing lockfile stale.
    (project / ".github/workflows/actions.lock").write_text("version: 'v0.0.3'\n")
    stub = STUB_MISE.replace(
        'case "$1" in',
        f'case "$*" in *--verify-local*) exit {verify} ;; esac\ncase "$1" in',
    )

    result = setup(tmp_path, project, stub)

    assert result.returncode == 0, result.stdout + result.stderr
    calls = (tmp_path / "calls").read_text().splitlines()
    assert ("x -- gh-actions-lock --no-interactive" in calls) == locks


# `mise use` writes the pin that setup then copies.
STUB_PYTHON = STUB_MISE.replace(
    'case "$1" in',
    """case "$*" in
  "latest python@3.14") echo 3.14.11; exit ;;
  "latest python@3.13") echo 3.13.18; exit ;;
  use*python@*)
    pin="$*" pin="${pin##*python@}"
    printf '[tools]\\nuv = "1.0.0"\\npython = "%s"\\n' "${pin%% *}" > mise.toml ;;
esac
case "$1" in""",
    1,
)


@pytest.mark.parametrize(
    ("config", "before", "after"),
    [
        ('uv = "1.0.0"\npython = "3.14"', "3.14", "3.14.11"),
        ('uv = "1.0.0"\npython = "3.14.11"', "3.14.8", "3.14.11"),
        # A project that set Python only in .python-version keeps its line.
        ('uv = "1.0.0"', "3.13", "3.13.18"),
        ('uv = "1.0.0"', "3.13.2", "3.13.18"),
        ('uv = "1.0.0"', "# uv reads this\n3.13", "3.13.18"),
    ],
)
def test_setup_pins_python_and_copies_the_pin_to_python_version(
    tmp_path: Path, config: str, before: str, after: str
) -> None:
    project = render_template(tmp_path, python="true")
    (project / "mise.toml").write_text(f"[tools]\n{config}\n")
    (project / ".config/mise/required-tools").write_text("uv\npython@3.14\n")
    (project / ".python-version").write_text(f"{before}\n")

    result = setup(tmp_path, project, STUB_PYTHON)

    assert result.returncode == 0, result.stdout + result.stderr
    assert f'python = "{after}"' in (project / "mise.toml").read_text()
    assert (project / ".python-version").read_text().splitlines()[-1] == after


def test_setup_copies_the_pin_in_a_monorepo_without_the_python_option(
    tmp_path: Path, project: Path
) -> None:
    (project / "mise.toml").write_text('[tools]\nuv = "1.0.0"\npython = "3.14.11"\n')
    (project / ".config/mise/required-tools").write_text("uv\n")
    copy = project / "apps/backend/.python-version"
    copy.parent.mkdir(parents=True)
    copy.write_text("3.14\n")

    result = setup(tmp_path, project)

    assert result.returncode == 0, result.stdout + result.stderr
    assert copy.read_text() == "3.14.11\n"


def test_setup_passes_in_cubert_which_has_no_required_tools_file(
    tmp_path: Path, project: Path
) -> None:
    (project / ".config/mise/required-tools").unlink()

    result = setup(tmp_path, project)

    assert result.returncode == 0, result.stdout + result.stderr

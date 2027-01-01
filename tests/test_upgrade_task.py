"""Check that upgrade keeps the tools in UPGRADE_EXCLUDE and UPGRADE_KEEP_LINE."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "template/.config/mise/tasks/upgrade.jinja"
CHECK = ROOT / "template/.config/hk/checks/check_required_tools.py"
PYTHON_VERSION = ROOT / "template/.config/hk/checks/check_python_version.py"
DOCKER_PINS = (
    ROOT / "template/.config/hk/[% if docker %]checks[% endif %]/check_docker_pins.py"
)

# The newest Node major is not an LTS line, so --bump would move node off LTS.
STUB_MISE = """#!/bin/sh
case "$1" in
  ls) printf 'node  24.1.0  mise.toml  24.1.0\\nuv  0.9.0  mise.toml  0.9.0\\n'
    printf 'python  3.14.8  mise.toml  3.14.8\\n' ;;
  latest)
    printf '%s\\n' "$*" >> "$CALLS"
    case "$2" in
      node@lts) printf '%s\\n' "$LTS" ;;
      node@24) echo 24.3.0 ;;
      node@24.1) echo 24.1.4 ;;
      node@26) echo 26.2.0 ;;
      node) echo 27.0.0 ;;
      python@3.14) echo 3.14.11 ;;
      uv@0.9) echo 0.9.5 ;;
      uv@0) echo 0.10.0 ;;
    esac
    ;;
  *) printf '%s\\n' "$*" >> "$CALLS" ;;
esac
"""
# A successful run ends with this call, because `mise use` joins a wrapped entry.
FORMAT = "exec -- dprint fmt --allow-no-files mise.toml"
CONFIG = '[tools]\nnode = "24.1.0"\nuv = "0.9.0"\n'


def run_task(
    tmp_path: Path,
    *tools_to_upgrade: str,
    required: str = "uv\n",
    config: str = CONFIG,
    dockerfile: str | None = None,
    python_version: str | None = None,
    **env: str,
) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    """Run the task and return the result and the calls before the final format.

    A given Dockerfile turns on the Docker option.
    """
    (tmp_path / ".config/mise").mkdir(parents=True)
    (tmp_path / ".config/mise/required-tools").write_text(required)
    (tmp_path / ".config/hk/checks").mkdir(parents=True)
    shutil.copy2(CHECK, tmp_path / ".config/hk/checks")
    shutil.copy2(PYTHON_VERSION, tmp_path / ".config/hk/checks")
    (tmp_path / "mise.toml").write_text(config)
    task = tmp_path / "upgrade"
    docker = "true" if dockerfile is not None else "false"
    task.write_text(TEMPLATE.read_text().replace("[[ docker | lower ]]", docker))
    if dockerfile is not None:
        shutil.copy2(DOCKER_PINS, tmp_path / ".config/hk/checks")
        (tmp_path / "Dockerfile").write_text(dockerfile)
    if python_version is not None:
        (tmp_path / ".python-version").write_text(python_version)
        # As in the template: a global gitignore often hides the file.
        (tmp_path / ".gitignore").write_text("!.python-version\n")
    subprocess.run(["git", "init", "--quiet"], cwd=tmp_path, check=True)  # noqa: S607
    task.chmod(0o755)
    tools = tmp_path / "bin"
    tools.mkdir()
    (tools / "mise").write_text(STUB_MISE)
    (tools / "mise").chmod(0o755)
    calls = tmp_path / "calls"
    calls.touch()
    unset = {"UPGRADE_EXCLUDE", "UPGRADE_KEEP_LINE", "UPGRADE_KEEP_MAJOR"}
    full = {k: v for k, v in os.environ.items() if k not in unset}
    full.update(PATH=f"{tools}{os.pathsep}{os.environ['PATH']}", CALLS=str(calls))
    full.update(LTS="26.2.0")
    full.update(env)
    result = subprocess.run(  # noqa: S603
        [task, *tools_to_upgrade],
        cwd=tmp_path,
        env=full,
        capture_output=True,
        text=True,
        check=False,
    )
    logged = calls.read_text().splitlines()
    if result.returncode == 0:
        assert logged.pop() == FORMAT
    return result, logged


def test_upgrades_every_tool_without_upgrade_exclude(tmp_path: Path) -> None:
    result, calls = run_task(tmp_path)

    assert result.returncode == 0, result.stderr
    assert calls == ["upgrade --bump --no-global"]


def test_excludes_each_tool_in_upgrade_exclude(tmp_path: Path) -> None:
    result, calls = run_task(tmp_path, UPGRADE_EXCLUDE="node uv")

    assert result.returncode == 0, result.stderr
    assert calls == ["upgrade --bump --no-global --exclude node --exclude uv"]


def test_named_tools_override_upgrade_exclude(tmp_path: Path) -> None:
    result, calls = run_task(tmp_path, "node", UPGRADE_EXCLUDE="node")

    assert result.returncode == 0, result.stderr
    assert calls == ["upgrade --bump --no-global node"]


def test_fails_on_an_excluded_tool_that_no_config_requests(tmp_path: Path) -> None:
    result, calls = run_task(tmp_path, UPGRADE_EXCLUDE="nodee")

    assert result.returncode == 2
    assert "UPGRADE_EXCLUDE names nodee" in result.stderr
    assert calls == []


def test_does_not_expand_a_pattern_in_upgrade_exclude(tmp_path: Path) -> None:
    (tmp_path / "node").touch()
    result, calls = run_task(tmp_path, UPGRADE_EXCLUDE="n*")

    assert result.returncode == 2
    assert "UPGRADE_EXCLUDE names n*" in result.stderr
    assert calls == []


def test_treats_a_blank_upgrade_exclude_as_empty(tmp_path: Path) -> None:
    result, calls = run_task(tmp_path, UPGRADE_EXCLUDE="  ")

    assert result.returncode == 0, result.stderr
    assert "keeping" not in result.stdout
    assert calls == ["upgrade --bump --no-global"]


def test_moves_a_channel_tool_to_the_newest_release_of_its_channel(
    tmp_path: Path,
) -> None:
    result, calls = run_task(tmp_path, required="node@lts\nuv\n")

    assert result.returncode == 0, result.stderr
    assert calls == [
        "upgrade --bump --no-global --exclude node",
        "latest node@lts",
        "use --path mise.toml --pin node@26.2.0",
    ]


def test_keeps_a_channel_tool_that_is_newer_than_its_channel(tmp_path: Path) -> None:
    config = '[tools]\nnode = "27.0.0"\n'
    result, calls = run_task(tmp_path, required="node@lts\n", config=config)

    assert result.returncode == 0, result.stderr
    assert calls == ["upgrade --bump --no-global --exclude node", "latest node@lts"]


def test_keeps_a_channel_tool_when_its_channel_has_no_release(tmp_path: Path) -> None:
    result, calls = run_task(tmp_path, required="node@lts\n", LTS="")

    assert result.returncode == 0, result.stderr
    assert "found no lts release of node, so it stays at 24.1.0" in result.stderr
    assert calls == ["upgrade --bump --no-global --exclude node", "latest node@lts"]


def test_upgrade_exclude_keeps_a_channel_tool(tmp_path: Path) -> None:
    result, calls = run_task(tmp_path, required="node@lts\n", UPGRADE_EXCLUDE="node")

    assert result.returncode == 0, result.stderr
    assert calls == ["upgrade --bump --no-global --exclude node"]


def test_a_named_channel_tool_gets_the_newest_release(tmp_path: Path) -> None:
    result, calls = run_task(tmp_path, "node", required="node@lts\n")

    assert result.returncode == 0, result.stderr
    assert calls == ["upgrade --bump --no-global node"]


def test_moves_a_keep_line_tool_to_the_newest_release_of_its_major(
    tmp_path: Path,
) -> None:
    result, calls = run_task(tmp_path, UPGRADE_KEEP_LINE="node@24")

    assert result.returncode == 0, result.stderr
    assert calls == [
        "upgrade --bump --no-global --exclude node",
        "latest node@24",
        "use --path mise.toml --pin node@24.3.0",
    ]


def test_moves_a_keep_line_tool_to_the_newest_release_of_its_minor(
    tmp_path: Path,
) -> None:
    result, calls = run_task(tmp_path, UPGRADE_KEEP_LINE="node@24.1")

    assert result.returncode == 0, result.stderr
    assert calls == [
        "upgrade --bump --no-global --exclude node",
        "latest node@24.1",
        "use --path mise.toml --pin node@24.1.4",
    ]


def test_keeps_a_0x_tool_on_its_minor_line(tmp_path: Path) -> None:
    result, calls = run_task(tmp_path, UPGRADE_KEEP_LINE="uv@0.9")

    assert result.returncode == 0, result.stderr
    assert calls == [
        "upgrade --bump --no-global --exclude uv",
        "latest uv@0.9",
        "use --path mise.toml --pin uv@0.9.5",
    ]


def test_keep_line_overrides_the_channel_of_a_channel_tool(tmp_path: Path) -> None:
    result, calls = run_task(
        tmp_path, required="node@lts\n", UPGRADE_KEEP_LINE="node@24"
    )

    assert result.returncode == 0, result.stderr
    assert calls == [
        "upgrade --bump --no-global --exclude node",
        "latest node@24",
        "use --path mise.toml --pin node@24.3.0",
    ]


def test_named_tools_override_upgrade_keep_line(tmp_path: Path) -> None:
    result, calls = run_task(tmp_path, "node", UPGRADE_KEEP_LINE="node@24")

    assert result.returncode == 0, result.stderr
    assert calls == ["upgrade --bump --no-global node"]


def test_fails_on_a_keep_line_tool_that_no_config_requests(tmp_path: Path) -> None:
    result, calls = run_task(tmp_path, UPGRADE_KEEP_LINE="nodee@24")

    assert result.returncode == 2
    assert "UPGRADE_KEEP_LINE names nodee" in result.stderr
    assert calls == []


def test_fails_on_a_keep_line_entry_without_a_line(tmp_path: Path) -> None:
    result, calls = run_task(tmp_path, UPGRADE_KEEP_LINE="node")

    assert result.returncode == 2
    assert "entry node needs a tool and a numeric line" in result.stderr
    assert calls == []


def test_moves_a_pin_below_its_keep_line_up_to_the_line(tmp_path: Path) -> None:
    result, calls = run_task(tmp_path, UPGRADE_KEEP_LINE="node@26")

    assert result.returncode == 0, result.stderr
    assert calls == [
        "upgrade --bump --no-global --exclude node",
        "latest node@26",
        "use --path mise.toml --pin node@26.2.0",
    ]


@pytest.mark.parametrize("line", ["v24", "lts", "24.x"])
def test_fails_on_a_keep_line_that_is_not_numeric(tmp_path: Path, line: str) -> None:
    result, calls = run_task(tmp_path, UPGRADE_KEEP_LINE=f"node@{line}")

    assert result.returncode == 2
    assert f"entry node@{line} needs a tool and a numeric line" in result.stderr
    assert calls == []


def test_fails_on_a_tool_listed_twice_in_keep_line(tmp_path: Path) -> None:
    result, calls = run_task(tmp_path, UPGRADE_KEEP_LINE="node@24 node@24.1")

    assert result.returncode == 2
    assert "UPGRADE_KEEP_LINE lists node twice" in result.stderr
    assert calls == []


def test_fails_on_a_pin_past_its_keep_line(tmp_path: Path) -> None:
    result, calls = run_task(tmp_path, UPGRADE_KEEP_LINE="node@23")

    assert result.returncode == 2
    assert "node 24.1.0 is past its line 23" in result.stderr
    assert calls == []


def test_fails_on_a_tool_in_both_upgrade_lists(tmp_path: Path) -> None:
    result, calls = run_task(
        tmp_path, UPGRADE_EXCLUDE="node", UPGRADE_KEEP_LINE="node@24"
    )

    assert result.returncode == 2
    assert "node is in UPGRADE_EXCLUDE and UPGRADE_KEEP_LINE" in result.stderr
    assert calls == []


def test_fails_on_upgrade_keep_major_and_names_the_keep_line_value(
    tmp_path: Path,
) -> None:
    result, calls = run_task(tmp_path, UPGRADE_KEEP_MAJOR="node uv")

    assert result.returncode == 2
    assert 'Set UPGRADE_KEEP_LINE = "node@24 uv@0.9"' in result.stderr
    assert calls == []


NODE_IMAGE = "ARG NODE_VERSION=24.1.0\nFROM node:${NODE_VERSION}-slim\n"


def test_keeps_an_image_tool_on_its_current_line_without_a_list_entry(
    tmp_path: Path,
) -> None:
    result, calls = run_task(
        tmp_path, dockerfile=NODE_IMAGE, UPGRADE_KEEP_LINE="uv@0.9"
    )

    assert result.returncode == 0, result.stderr
    assert "keeping node@24 on their lines" in result.stdout
    assert "upgrade --bump --no-global --exclude uv --exclude node" in calls
    assert "use --path mise.toml --pin node@24.3.0" in calls


def test_upgrades_an_image_tool_on_its_keep_line(tmp_path: Path) -> None:
    result, calls = run_task(
        tmp_path, dockerfile=NODE_IMAGE, UPGRADE_KEEP_LINE="node@24"
    )

    assert result.returncode == 0, result.stderr
    assert "use --path mise.toml --pin node@24.3.0" in calls


@pytest.mark.parametrize("env", [{"UPGRADE_EXCLUDE": "node"}, {}])
def test_an_excluded_or_named_image_tool_passes_without_a_line(
    tmp_path: Path, env: dict[str, str]
) -> None:
    named = () if env else ("node",)
    result, _ = run_task(tmp_path, *named, dockerfile=NODE_IMAGE, **env)

    assert result.returncode == 0, result.stderr


PYTHON_CONFIG = '[tools]\npython = "3.14.8"\n'
MOVE_PYTHON = [
    "upgrade --bump --no-global --exclude python",
    "latest python@3.14",
    "use --path mise.toml --pin python@3.14.11",
]


@pytest.mark.parametrize("image", [None, "ARG PYTHON_VERSION=3.14.8\nFROM scratch\n"])
def test_keeps_python_on_its_line_when_a_python_version_file_copies_it(
    tmp_path: Path, image: str | None
) -> None:
    result, calls = run_task(
        tmp_path, config=PYTHON_CONFIG, dockerfile=image, python_version="3.14.8\n"
    )

    assert result.returncode == 0, result.stderr
    assert "keeping python@3.14 on their lines" in result.stdout
    assert calls == MOVE_PYTHON


def test_a_python_pin_past_its_required_line_keeps_its_own_line(
    tmp_path: Path,
) -> None:
    result, calls = run_task(
        tmp_path,
        required="python@3.13\n",
        config=PYTHON_CONFIG,
        python_version="3.14.8\n",
    )

    assert result.returncode == 0, result.stderr
    assert calls == MOVE_PYTHON


def test_upgrades_python_freely_without_a_python_version_file(tmp_path: Path) -> None:
    result, calls = run_task(tmp_path, config=PYTHON_CONFIG)

    assert result.returncode == 0, result.stderr
    assert calls == ["upgrade --bump --no-global"]


def test_copies_the_python_pin_to_python_version(tmp_path: Path) -> None:
    result, _ = run_task(
        tmp_path, "python", config=PYTHON_CONFIG, python_version="3.13\n"
    )

    assert result.returncode == 0, result.stderr
    assert (tmp_path / ".python-version").read_text() == "3.14.8\n"


def test_runs_when_uv_does_not_know_the_pinned_python(tmp_path: Path) -> None:
    config = '[tools]\npython = "3.14.99"\n'
    dockerfile = "ARG PYTHON_VERSION=3.14.8\nFROM scratch\n"
    result, _ = run_task(
        tmp_path,
        required="python@3.14\n",
        config=config,
        dockerfile=dockerfile,
        python_version="3.14.99\n",
    )

    assert result.returncode == 0, result.stderr
    assert "ARG PYTHON_VERSION=3.14.99" in (tmp_path / "Dockerfile").read_text()

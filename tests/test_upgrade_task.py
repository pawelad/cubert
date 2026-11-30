"""Check that upgrade keeps the tools in UPGRADE_EXCLUDE and UPGRADE_KEEP_MAJOR."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "template/.config/mise/tasks/upgrade.jinja"
CHECK = ROOT / "template/.config/hk/checks/check_required_tools.py"

# The newest Node major is not an LTS line, so --bump would move node off LTS.
STUB_MISE = """#!/bin/sh
case "$1" in
  ls) printf 'node  24.1.0  mise.toml  24.1.0\\nuv  0.9.0  mise.toml  0.9.0\\n' ;;
  latest)
    printf '%s\\n' "$*" >> "$CALLS"
    case "$2" in
      node@lts) printf '%s\\n' "$LTS" ;;
      node@24) echo 24.3.0 ;;
      node) echo 27.0.0 ;;
    esac
    ;;
  *) printf '%s\\n' "$*" >> "$CALLS" ;;
esac
"""
CONFIG = '[tools]\nnode = "24.1.0"\nuv = "0.9.0"\n'


def run_task(
    tmp_path: Path,
    *tools_to_upgrade: str,
    required: str = "uv\n",
    config: str = CONFIG,
    **env: str,
) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    """Run the task without the Docker option, and return the result and the calls."""
    (tmp_path / ".config/mise").mkdir(parents=True)
    (tmp_path / ".config/mise/required-tools").write_text(required)
    (tmp_path / ".config/hk/checks").mkdir(parents=True)
    shutil.copy2(CHECK, tmp_path / ".config/hk/checks")
    (tmp_path / "mise.toml").write_text(config)
    task = tmp_path / "upgrade"
    task.write_text(TEMPLATE.read_text().replace("[[ docker | lower ]]", "false"))
    task.chmod(0o755)
    tools = tmp_path / "bin"
    tools.mkdir()
    (tools / "mise").write_text(STUB_MISE)
    (tools / "mise").chmod(0o755)
    calls = tmp_path / "calls"
    calls.touch()
    unset = {"UPGRADE_EXCLUDE", "UPGRADE_KEEP_MAJOR"}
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
    return result, calls.read_text().splitlines()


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


def test_moves_a_keep_major_tool_to_the_newest_release_of_its_major(
    tmp_path: Path,
) -> None:
    result, calls = run_task(tmp_path, UPGRADE_KEEP_MAJOR="node")

    assert result.returncode == 0, result.stderr
    assert calls == [
        "upgrade --bump --no-global --exclude node",
        "latest node@24",
        "use --path mise.toml --pin node@24.3.0",
    ]


def test_keep_major_overrides_the_channel_of_a_channel_tool(tmp_path: Path) -> None:
    result, calls = run_task(tmp_path, required="node@lts\n", UPGRADE_KEEP_MAJOR="node")

    assert result.returncode == 0, result.stderr
    assert calls == [
        "upgrade --bump --no-global --exclude node",
        "latest node@24",
        "use --path mise.toml --pin node@24.3.0",
    ]


def test_named_tools_override_upgrade_keep_major(tmp_path: Path) -> None:
    result, calls = run_task(tmp_path, "node", UPGRADE_KEEP_MAJOR="node")

    assert result.returncode == 0, result.stderr
    assert calls == ["upgrade --bump --no-global node"]


def test_fails_on_a_keep_major_tool_that_no_config_requests(tmp_path: Path) -> None:
    result, calls = run_task(tmp_path, UPGRADE_KEEP_MAJOR="nodee")

    assert result.returncode == 2
    assert "UPGRADE_KEEP_MAJOR names nodee" in result.stderr
    assert calls == []


def test_fails_on_a_tool_in_both_upgrade_lists(tmp_path: Path) -> None:
    result, calls = run_task(
        tmp_path, UPGRADE_EXCLUDE="node", UPGRADE_KEEP_MAJOR="node"
    )

    assert result.returncode == 2
    assert "node is in UPGRADE_EXCLUDE and UPGRADE_KEEP_MAJOR" in result.stderr
    assert calls == []

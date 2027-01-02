"""Check the audit tasks: dependency audits and the link audit's frozen paths."""

from __future__ import annotations

import os
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

from tests.support import project_env, render_template, run

LOCKS = [
    ".mise/locks/pypi-copier/tool/uv.lock",
    "apps/backend/uv.lock",
    "apps/web/bun.lock",
    "skills/demo/hello/scripts/hello.py.lock",
]


def audit_deps(
    tmp_path: Path,
    *,
    scanner_status: int = 0,
    exclude: str | None = None,
    extra: tuple[str, ...] = (),
) -> tuple[Path, subprocess.CompletedProcess[str], list[str]]:
    """Run audit:deps on a project with `LOCKS`, and return the scanner's arguments.

    An `extra` lock under `gone/` is staged and then deleted.
    """
    project = render_template(tmp_path, openspec="none")
    run(["git", "init", "--quiet"], project)
    for name in [*LOCKS, *extra]:
        lock = project / name
        lock.parent.mkdir(parents=True)
        lock.write_text("fixture\n")
    run(["git", "add", "--all"], project)
    shutil.rmtree(project / "gone", ignore_errors=True)
    tools = tmp_path / "bin"
    tools.mkdir()
    scanner = tools / "osv-scanner"
    scanner.write_text(
        '#!/bin/sh\nprintf "%s\\n" "$@" >> "$SCANNER_CALLS"\nexit "$SCANNER_STATUS"\n'
    )
    scanner.chmod(0o755)
    calls = tmp_path / "scanner-calls"
    calls.touch()
    env = project_env()
    env.update(
        PATH=f"{tools}{os.pathsep}{env['PATH']}",
        SCANNER_CALLS=str(calls),
        SCANNER_STATUS=str(scanner_status),
    )
    if exclude is not None:
        env["AUDIT_DEPS_EXCLUDE"] = exclude

    result = subprocess.run(
        ["bash", ".config/mise/tasks/audit/deps"],  # noqa: S607
        cwd=project,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    return project, result, calls.read_text().splitlines()


@pytest.mark.parametrize("scanner_status", [0, 7])
def test_default_project_scans_tool_and_nested_application_lockfiles(
    tmp_path: Path, scanner_status: int
) -> None:
    project, result, arguments = audit_deps(tmp_path, scanner_status=scanner_status)

    config = tomllib.loads((project / "mise.toml").read_text())
    assert "osv-scanner" in config["tools"]
    required = (project / ".config/mise/required-tools").read_text().splitlines()
    assert "osv-scanner" in required
    assert result.returncode == scanner_status, result.stderr
    assert arguments[:2] == ["scan", "source"]
    assert arguments[2::2] == ["--lockfile"] * len(LOCKS)
    expected = [f"uv.lock:{n}" if n.endswith(".py.lock") else n for n in LOCKS]
    assert sorted(arguments[3::2]) == sorted(expected)


@pytest.mark.parametrize(
    "exclude",
    ["apps/*/uv.lock apps/web/*", "\n  apps/*/uv.lock\n  apps/web/*\n"],
)
def test_audit_deps_skips_the_locks_that_audit_deps_exclude_matches(
    tmp_path: Path, exclude: str
) -> None:
    _, result, arguments = audit_deps(tmp_path, exclude=exclude)

    assert result.returncode == 0, result.stderr
    assert sorted(arguments[3::2]) == [
        ".mise/locks/pypi-copier/tool/uv.lock",
        "uv.lock:skills/demo/hello/scripts/hello.py.lock",
    ]


def test_audit_deps_exclude_pattern_that_matches_no_lock_fails(
    tmp_path: Path,
) -> None:
    _, result, arguments = audit_deps(tmp_path, exclude="apps/backnd/uv.lock")

    assert result.returncode == 2
    assert "apps/backnd/uv.lock, which matches no lock" in result.stderr
    assert arguments == []


def test_audit_deps_scans_npm_tool_locks_apart_with_the_shared_config(
    tmp_path: Path,
) -> None:
    tool = ".mise/locks/npm-dclint/3.1.0/aube-lock.yaml"
    _, result, arguments = audit_deps(tmp_path, extra=(tool,))

    assert result.returncode == 0, result.stderr
    assert arguments.count("scan") == 2
    # `--config` would replace a project's own osv-scanner.toml for the other locks.
    assert arguments[-6:] == [
        "scan", "source", "--config", ".config/osv-scanner.toml",
        "--lockfile", f"pnpm-lock.yaml:{tool}",
    ]  # fmt: skip


@pytest.mark.parametrize(("status", "hint"), [(1, True), (128, False)])
def test_audit_deps_suggests_a_new_lock_only_for_an_advisory(
    tmp_path: Path, status: int, hint: bool
) -> None:
    tool = ".mise/locks/npm-dclint/3.1.0/aube-lock.yaml"
    _, result, _ = audit_deps(tmp_path, scanner_status=status, extra=(tool,))

    assert result.returncode == status
    assert ("mise lock --bump" in result.stderr) == hint


def test_audit_deps_finds_a_non_ascii_path_and_skips_a_deleted_lock(
    tmp_path: Path,
) -> None:
    extra = ("apps/caf\u00e9/uv.lock", "gone/uv.lock")
    _, result, arguments = audit_deps(tmp_path, extra=extra)

    assert result.returncode == 0, result.stderr
    assert sorted(arguments[3::2])[2] == "apps/caf\u00e9/uv.lock"
    assert "gone/uv.lock" not in arguments


@pytest.mark.skipif(
    shutil.which("lychee") is None or shutil.which("pkl") is None,
    reason="needs lychee and pkl on PATH",
)
def test_audit_links_skips_the_shared_and_project_frozen_paths(
    tmp_path: Path,
) -> None:
    project = render_template(tmp_path, openspec="none")
    run(["git", "init", "--quiet"], project)
    # hk skips the files under an excluded directory, so `notes` covers them.
    (project / "hk-frozen.pkl").write_text('paths = List("docs/legacy/**", "notes")\n')
    pages = ("docs/legacy/old.md", "notes/n.md", "lib/vendor/upstream.md", "broken.md")
    for name in pages:
        page = project / name
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text("[gone](./missing.md)\n")
    env = project_env()
    # A set token keeps the task from asking gh, and the links are relative only.
    env["GITHUB_TOKEN"] = "unused"  # noqa: S105

    result = subprocess.run(
        ["bash", ".config/mise/tasks/audit/links"],  # noqa: S607
        cwd=project,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    output = result.stdout + result.stderr
    assert result.returncode != 0, output
    assert "[./broken.md]" in output
    assert "docs/legacy" not in output
    assert "notes/" not in output
    assert "lib/vendor" not in output

"""Check selected-file routing and package test script dispatch."""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from tests.support import project_env, render_template


def run_task(
    project: Path, env: dict[str, str], *files: str
) -> subprocess.CompletedProcess[str]:
    """Run test:typescript with the files as its args, as mise passes them."""
    return subprocess.run(  # noqa: S603
        ["bash", ".config/mise/tasks/test/typescript", *files],  # noqa: S607
        cwd=project,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize(
    "directories",
    [
        "apps/web",
        [],
        {},
        [None],
        [123],
        [""],
        ["apps/my web"],
        ["apps/$web"],
        ['apps/"web"'],
        ["apps/`web`"],
        ["/apps/web"],
        ["apps/../web"],
        ["apps/web\nother"],
        ["-rf"],
        ["./-rf"],
        ["././-rf"],
        [".//-rf"],
        ["././/-rf"],
        ["./apps/web"],
        ["apps/web/"],
        ["./"],
        ["././apps/web"],
        ["apps/./web"],
        ["apps//web"],
        ["apps/web//"],
    ],
)
def test_unsupported_package_directories_fail_before_render(
    tmp_path: Path, directories: object
) -> None:
    with pytest.raises(
        AssertionError, match=r"Validation error for question.*typescript_dirs"
    ):
        render_template(
            tmp_path,
            typescript="true",
            typescript_dirs=json.dumps(directories),
            openspec="none",
        )


@pytest.mark.parametrize(
    "directory",
    [
        "apps/web",
        ".",
        "apps/-x",
        ".config/web",
    ],
)
@pytest.mark.parametrize("script", [False, True])
def test_selected_file_runs_in_its_package(
    tmp_path: Path, directory: str, script: bool
) -> None:
    project = render_template(
        tmp_path,
        typescript="true",
        typescript_dirs=json.dumps([directory]),
        openspec="none",
    )
    package = project / directory
    package.mkdir(parents=True, exist_ok=True)
    data = {"scripts": {"test": "vitest run"}} if script else {}
    (package / "package.json").write_text(json.dumps(data))
    tools = tmp_path / "bin"
    tools.mkdir()
    (tools / "bun").write_text('#!/bin/sh\nprintf "%s\\n" "$PWD" "$*" > "$BUN_CALLS"\n')
    (tools / "bun").chmod(0o755)
    calls = tmp_path / "bun-calls"
    env = project_env()
    normalized = Path(directory).as_posix()
    relative = (
        "example.test.ts"
        if normalized in {"", "."}
        else f"{normalized}/example.test.ts"
    )
    env.update(PATH=f"{tools}{os.pathsep}{env['PATH']}", BUN_CALLS=str(calls))
    (package / "example.test.ts").touch()

    result = run_task(project, env, f"./{relative}")

    assert result.returncode == 0, result.stderr
    called_directory, command = calls.read_text().splitlines()
    assert Path(called_directory).resolve() == package.resolve()
    prefix = "run test" if script else "test"
    assert command == f"{prefix} ./example.test.ts"

    # File selections can use redundant separators and dot components too.
    calls.unlink()
    result = run_task(project, env, f"././{relative.replace('/', '//')}")
    assert result.returncode == 0, result.stderr
    called_directory, command = calls.read_text().splitlines()
    assert Path(called_directory).resolve() == package.resolve()
    assert command == f"{prefix} ./example.test.ts"

    # A root package owns every relative file, so use the subdirectory cases here.
    if directory not in {".", "./"}:
        calls.unlink()
        (project / "unconfigured").mkdir()
        (project / "unconfigured/example.test.ts").touch()
        result = run_task(project, env, relative, "unconfigured/example.test.ts")
        assert result.returncode == 1
        assert "unconfigured/example.test.ts is not inside a configured package" in (
            result.stderr
        )
        assert not calls.exists()


PROTECTED = "apps/web/app/(protected)/[id]/a.test.ts"
PLAIN = "apps/web/my [x].test.ts"


@pytest.fixture(scope="module")
def rendered(tmp_path_factory: pytest.TempPathFactory) -> Path:
    project = render_template(
        tmp_path_factory.mktemp("render"),
        typescript="true",
        typescript_dirs=json.dumps(["apps/web"]),
        openspec="none",
    )
    for name in [PROTECTED, PLAIN]:
        (project / name).parent.mkdir(parents=True, exist_ok=True)
        (project / name).touch()
    return project


def bun_args(
    project: Path, tmp_path: Path, script: str | None, *files: str
) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    """Run the task on the files with a stub bun, and return the args that bun got."""
    data = {"scripts": {"test": script}} if script else {}
    (project / "apps/web/package.json").write_text(json.dumps(data))
    tools = tmp_path / "bin"
    tools.mkdir()
    (tools / "bun").write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$BUN_CALLS"\n')
    (tools / "bun").chmod(0o755)
    calls = tmp_path / "bun-calls"
    calls.touch()
    env = project_env()
    env.update(PATH=f"{tools}{os.pathsep}{env['PATH']}", BUN_CALLS=str(calls))
    return run_task(project, env, *files), calls.read_text().splitlines()


@pytest.mark.parametrize(
    ("script", "prefix"),
    [
        (None, ["test"]),
        ("vitest run --config jest.config.js", ["run", "test"]),
        ("jest --maxWorkers=50%", ["run", "test", "--runTestsByPath"]),
        ("TZ=UTC node_modules/.bin/jest", ["run", "test", "--runTestsByPath"]),
    ],
)
def test_each_runner_gets_literal_paths(
    tmp_path: Path, rendered: Path, script: str | None, prefix: list[str]
) -> None:
    result, args = bun_args(rendered, tmp_path, script, PROTECTED, PLAIN)

    assert result.returncode == 0, result.stderr
    assert args == [*prefix, "./app/(protected)/[id]/a.test.ts", "./my [x].test.ts"]


def test_jest_gets_escaped_patterns_when_a_path_is_a_directory(
    tmp_path: Path, rendered: Path
) -> None:
    result, args = bun_args(
        rendered, tmp_path, "jest", "apps/web/app/(protected)/", PLAIN
    )

    assert result.returncode == 0, result.stderr
    package = re.escape(str((rendered / "apps/web").resolve())).replace(r"\-", "-")
    assert args == [
        "run",
        "test",
        rf"^{package}/app/\(protected\)(/|$)",
        rf"^{package}/my \[x\]\.test\.ts(/|$)",
    ]


@pytest.mark.parametrize("files", [[], ["apps/web"], ["apps/web/", PLAIN]])
@pytest.mark.parametrize(
    ("script", "expected"),
    [("jest", ["run", "test"]), (None, ["test", "--pass-with-no-tests"])],
)
def test_a_package_directory_runs_the_whole_package(
    tmp_path: Path,
    rendered: Path,
    script: str | None,
    expected: list[str],
    files: list[str],
) -> None:
    result, args = bun_args(rendered, tmp_path, script, *files)

    assert result.returncode == 0, result.stderr
    assert args == expected


def test_a_path_that_leaves_its_package_fails(tmp_path: Path, rendered: Path) -> None:
    result, args = bun_args(rendered, tmp_path, None, "apps/web/../../mise.toml")

    assert result.returncode == 1
    assert "is not inside a configured package" in result.stderr
    assert args == []


@pytest.mark.parametrize("script", [None, "vitest run", "jest"])
def test_a_missing_file_fails_before_any_runner_starts(
    tmp_path: Path, rendered: Path, script: str | None
) -> None:
    result, args = bun_args(
        rendered, tmp_path, script, PROTECTED, "apps/web/missing.test.ts"
    )

    assert result.returncode == 1
    assert "no such file: apps/web/missing.test.ts" in result.stderr
    assert args == []


# The stub writes a lock for a package with dependencies, as `--lockfile-only` does.
STUB_BUN = """#!/bin/sh
printf '%s\\n' "$*" >> "$BUN_CALLS"
case "$*" in
  *--lockfile-only*) if grep -q dependencies apps/web/package.json; then
      touch apps/web/bun.lock; fi ;;
esac
"""


@pytest.mark.parametrize(
    ("package", "lock", "ci", "expected"),
    [
        ('{"dependencies": {}}', "apps/web/bun.lock", "1", (0, 1)),
        ('{"dependencies": {}}', "bun.lock", "1", (0, 1)),
        ('{"dependencies": {}}', "", "1", (1, 1)),
        ('{"dependencies": {}}', "apps/web/bun.lockb", "1", (1, 1)),
        ('{"dependencies": {}}', "", "", (0, 2)),
        ("{}", "", "1", (0, 2)),
    ],
)
def test_install_writes_a_missing_lock_and_fails_on_it_in_ci(
    tmp_path: Path, package: str, lock: str, ci: str, expected: tuple[int, int]
) -> None:
    project = render_template(
        tmp_path,
        typescript="true",
        typescript_dirs=json.dumps(["apps/web"]),
        openspec="none",
    )
    (project / "apps/web").mkdir(parents=True)
    (project / "apps/web/package.json").write_text(package)
    if lock:
        (project / lock).touch()
    tools = tmp_path / "bin"
    tools.mkdir()
    (tools / "bun").write_text(STUB_BUN)
    (tools / "bun").chmod(0o755)
    log = tmp_path / "bun-calls"
    env = project_env()
    env.update(PATH=f"{tools}{os.pathsep}{env['PATH']}", BUN_CALLS=str(log), CI=ci)

    result = subprocess.run(
        ["bash", ".config/mise/tasks/typescript/install"],  # noqa: S607
        cwd=project,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    calls = len(log.read_text().splitlines())
    assert (result.returncode, calls) == expected, result.stderr
    assert ("Commit the new one" in result.stderr) == (
        not lock.endswith("bun.lock") and "dependencies" in package
    )

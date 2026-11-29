"""Check selected-file routing and package test script dispatch."""

from __future__ import annotations

import json
import os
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

    result = run_task(project, env, f"./{relative}")

    assert result.returncode == 0, result.stderr
    called_directory, command = calls.read_text().splitlines()
    assert Path(called_directory).resolve() == package.resolve()
    prefix = "run test" if script else "test --pass-with-no-tests"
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
        result = run_task(project, env, "unconfigured/example.test.ts")
        assert result.returncode == 1
        assert "no selected files belong to a configured package" in result.stderr
        assert not calls.exists()


def test_selected_files_with_shell_characters_run_in_their_package(
    tmp_path: Path,
) -> None:
    project = render_template(
        tmp_path,
        typescript="true",
        typescript_dirs=json.dumps(["apps/web"]),
        openspec="none",
    )
    (project / "apps/web").mkdir(parents=True)
    (project / "apps/web/package.json").write_text("{}")
    tools = tmp_path / "bin"
    tools.mkdir()
    (tools / "bun").write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$BUN_CALLS"\n')
    (tools / "bun").chmod(0o755)
    calls = tmp_path / "bun-calls"
    env = project_env()
    env.update(PATH=f"{tools}{os.pathsep}{env['PATH']}", BUN_CALLS=str(calls))

    result = run_task(
        project, env, "apps/web/app/(protected)/a.test.ts", "apps/web/my [x].test.ts"
    )

    assert result.returncode == 0, result.stderr
    assert calls.read_text().splitlines() == [
        "test",
        "--pass-with-no-tests",
        "./app/(protected)/a.test.ts",
        "./my [x].test.ts",
    ]

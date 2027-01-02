"""Check cache initialization before OpenTofu reads its configuration."""

from __future__ import annotations

import os
import re
import subprocess
import tomllib
from pathlib import Path

import pytest

from tests.support import project_env, render_template, run


def validate_data_dir(project: Path) -> str:
    config = tomllib.loads((project / ".config/mise/config.toml").read_text())
    name: str = config["env"]["OPENTOFU_VALIDATE_DATA_DIR"]
    return name


@pytest.mark.parametrize("task", ["check/opentofu", "opentofu/lock", "opentofu/init"])
def test_task_creates_a_missing_provider_cache(tmp_path: Path, task: str) -> None:
    project = render_template(tmp_path, opentofu="true", openspec="none")
    script = (project / ".config/mise/tasks" / task).read_text()
    tools = tmp_path / "bin"
    tools.mkdir()
    (tools / "tofu").write_text('#!/bin/sh\n[ -d "$TF_PLUGIN_CACHE_DIR" ] || exit 9\n')
    (tools / "tofu").chmod(0o755)
    cache = tmp_path / "missing/cache"
    env = project_env()
    env.update(
        PATH=f"{tools}{os.pathsep}{env['PATH']}",
        TF_PLUGIN_CACHE_DIR=str(cache),
        usage_upgrade="true",
        OPENTOFU_VALIDATE_DATA_DIR=validate_data_dir(project),
        # Skip the mise exec rerun that loads the OpenTofu env.
        OPENTOFU_TASK_ENV="1",
    )

    result = subprocess.run(  # noqa: S603
        ["bash", "-c", script],  # noqa: S607
        cwd=project / "opentofu",
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert cache.is_dir()


@pytest.mark.parametrize("task", ["check/opentofu", "opentofu/lock"])
def test_backend_free_init_uses_the_ignored_validate_data_dir(
    tmp_path: Path, task: str
) -> None:
    project = render_template(tmp_path, opentofu="true", openspec="none")
    name = validate_data_dir(project)
    script = (project / ".config/mise/tasks" / task).read_text()
    tools = tmp_path / "bin"
    tools.mkdir()
    calls = tmp_path / "calls"
    (tools / "tofu").write_text(f'#!/bin/sh\necho "$TF_DATA_DIR $1" >> {calls}\n')
    (tools / "tofu").chmod(0o755)
    env = project_env()
    env.update(
        PATH=f"{tools}{os.pathsep}{env['PATH']}",
        usage_upgrade="true",
        OPENTOFU_VALIDATE_DATA_DIR=name,
        OPENTOFU_TASK_ENV="1",
    )

    result = subprocess.run(  # noqa: S603
        ["bash", "-c", script],  # noqa: S607
        cwd=project / "opentofu",
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert f"{name} init" in calls.read_text().splitlines()
    assert f"opentofu/{name}/" in (project / ".gitignore").read_text().splitlines()


@pytest.mark.parametrize("upgrade", ["true", "false"])
def test_lock_installs_modules_into_the_data_dir_that_providers_lock_reads(
    tmp_path: Path, upgrade: str
) -> None:
    # `providers lock` fails on a module call until init installs the module.
    project = render_template(tmp_path, opentofu="true", openspec="none")
    name = validate_data_dir(project)
    script = (project / ".config/mise/tasks/opentofu/lock").read_text()
    tools = tmp_path / "bin"
    tools.mkdir()
    calls = tmp_path / "calls"
    (tools / "tofu").write_text(f'#!/bin/sh\necho "$TF_DATA_DIR $*" >> {calls}\n')
    (tools / "tofu").chmod(0o755)
    env = project_env()
    env.update(
        PATH=f"{tools}{os.pathsep}{env['PATH']}",
        usage_upgrade=upgrade,
        OPENTOFU_VALIDATE_DATA_DIR=name,
        OPENTOFU_TASK_ENV="1",
    )

    result = subprocess.run(  # noqa: S603
        ["bash", "-c", script],  # noqa: S607
        cwd=project / "opentofu",
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    init, lock = calls.read_text().splitlines()
    assert init.startswith(f"{name} init -backend=false")
    assert ("-upgrade" in init) == (upgrade == "true")
    assert lock.startswith(f"{name} providers lock")


def test_git_ignores_the_plan_name_that_the_help_suggests(tmp_path: Path) -> None:
    project = render_template(tmp_path, opentofu="true", openspec="none")
    run(["git", "init", "--quiet"], project)
    help_text = (project / ".config/mise/tasks/opentofu/plan").read_text()
    [suggested] = re.findall(r"such as -out=(\S+)", help_text)

    for name in (suggested, "tfplan", "plans/a.tofuplan", "plans/a.tfplan"):
        plan = project / "opentofu" / name
        plan.parent.mkdir(exist_ok=True)
        plan.touch()
        run(["git", "check-ignore", "--quiet", f"opentofu/{name}"], project)

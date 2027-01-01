"""Keep nested render tasks independent of the enclosing project's mise config."""

from __future__ import annotations

import os
import subprocess
import tomllib
from pathlib import Path

from tests.support import ROOT, project_env


def test_relative_output_does_not_inherit_parent_tasks(tmp_path: Path) -> None:
    (tmp_path / "mise.toml").write_text('[tasks.parent-only]\nrun = "exit 9"\n')
    project = tmp_path / "out/project"
    project.mkdir(parents=True)
    (project / "mise.toml").write_text('[tasks.child-only]\nrun = "exit 0"\n')
    env = project_env()
    env.update(
        HELPER=str(ROOT / "scripts/e2e_env.sh"),
        MISE_TRUSTED_CONFIG_PATHS=str(tmp_path),
    )

    result = subprocess.run(
        [  # noqa: S607
            "bash",
            "-c",
            'out=out; source "$HELPER"; cd "$out/project"; mise tasks ls --no-header',
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "child-only" in result.stdout
    assert "parent-only" not in result.stdout


def test_e2e_runs_on_the_mise_that_ci_installs(tmp_path: Path) -> None:
    config = (ROOT / "template/.config/mise/config.toml").read_text()
    pin = tomllib.loads(config)["min_version"]
    # Each stub runs the command after `exec --` itself, as mise does.
    body = '#!/bin/sh\n[ "$1" = exec ] && shift 2 && exec "$@"\n'
    pinned = f'{body}echo "{pin} stub"\n'
    local = (
        f'{body}if [ "$1" = install-into ]; then\n'
        'mkdir -p "$3/bin" && cp "$PINNED" "$3/bin/mise" && echo "$2" >>"$INSTALLED"\n'
        'else echo "2099.1.1 stub"; fi\n'
    )
    (tmp_path / "bin").mkdir()
    for path, text in {"pinned": pinned, "bin/mise": local}.items():
        (tmp_path / path).write_text(text)
        (tmp_path / path).chmod(0o755)
    env = project_env()
    env.update(
        HELPER=str(ROOT / "scripts/e2e_env.sh"),
        PATH=f"{tmp_path / 'bin'}{os.pathsep}{env['PATH']}",
        PINNED=str(tmp_path / "pinned"),
        INSTALLED=str(tmp_path / "installed"),
        XDG_CACHE_HOME=str(tmp_path / "cache"),
    )

    for _ in range(2):
        result = subprocess.run(
            ["bash", "-euc", 'out=out; source "$HELPER"; mise version'],  # noqa: S607
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        assert result.stdout.splitlines()[-1] == f"{pin} stub"

    # The second run reuses the first one's copy.
    assert (tmp_path / "installed").read_text() == f"github:jdx/mise@{pin}\n"

"""Run the hk steps that cubert.pkl adds for the Docker and Ansible options."""

from __future__ import annotations

import shutil
import subprocess
from typing import TYPE_CHECKING

import pytest

from tests.support import project_env, render_template, run

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.skipif(
    any(shutil.which(tool) is None for tool in ("copier", "hk", "pkl", "yamllint")),
    reason="needs copier, hk, pkl and yamllint on PATH",
)

HEALTH = "    healthcheck:\n"


@pytest.fixture(scope="module")
def project(tmp_path_factory: pytest.TempPathFactory) -> Path:
    project = render_template(
        tmp_path_factory.mktemp("render"), docker="true", ansible="true"
    )
    run(["git", "init", "--quiet"], project)
    return project


def hk_check(
    project: Path, step: str, name: str, text: str
) -> subprocess.CompletedProcess[str]:
    """Write `text` to `name`, run one step on it with hk, and remove it again."""
    path = project / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    env = project_env()
    del env["HK"]
    try:
        return subprocess.run(  # noqa: S603
            ["hk", "check", "--step", step, name],  # noqa: S607
            cwd=project,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
    finally:
        path.unlink()


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("compose.yaml", "    healthcheck:\n      test: curl localhost\n"),
        ("docker-compose.yml", f"{HEALTH}      test: [CMD, curl, http://localhost]\n"),
        (
            "compose.yaml",
            f"{HEALTH}      test:\n        - CMD\n  # Hi\n        - curl localhost\n",
        ),
        ("compose.yaml", f"{HEALTH}      test:\n      - CMD\n      - curl localhost\n"),
        (
            "Dockerfile",
            "HEALTHCHECK --interval=5s \\\n  # A note.\n  CMD curl localhost\n",
        ),
        ("api.Dockerfile", "HEALTHCHECK CMD curl localhost\n"),
    ],
)
def test_healthcheck_on_localhost_fails(project: Path, name: str, text: str) -> None:
    result = hk_check(project, "healthcheck-host", name, text)

    assert result.returncode != 0
    assert "Use 127.0.0.1" in result.stdout + result.stderr


@pytest.mark.parametrize(
    ("name", "text"),
    [
        (
            "compose.yaml",
            f"{HEALTH}      test: curl 127.0.0.1\n    hostname: localhost\n",
        ),
        ("compose.yaml", f"{HEALTH}      test:\n        - CMD\n      url: localhost\n"),
        ("compose.yaml", "services:\n  test:\n    environment:\n      - H=localhost\n"),
        ("Dockerfile", "HEALTHCHECK CMD curl 127.0.0.1\nENV HOST=localhost\n"),
    ],
)
def test_localhost_outside_a_healthcheck_passes(
    project: Path, name: str, text: str
) -> None:
    result = hk_check(project, "healthcheck-host", name, text)

    assert result.returncode == 0, result.stdout + result.stderr


def test_yamllint_skips_a_vault_file_and_still_checks_the_others(project: Path) -> None:
    vault = "$ANSIBLE_VAULT;1.1;AES256\n6162\n"
    result = hk_check(project, "yamllint", "group_vars/all/vault.yml", vault)
    assert result.returncode == 0, result.stdout + result.stderr

    result = hk_check(project, "yamllint", "group_vars/all/vars.yml", "a: 1\na: 2\n")
    assert result.returncode != 0
    assert "duplication of key" in result.stdout + result.stderr


@pytest.mark.parametrize("name", ["Dockerfile.j2", "Dockerfile.dockerignore"])
def test_hadolint_skips_files_that_are_not_a_dockerfile(
    project: Path, name: str
) -> None:
    result = hk_check(project, "hadolint", name, "{{ not_docker }}\n")

    assert result.returncode == 0, result.stdout + result.stderr

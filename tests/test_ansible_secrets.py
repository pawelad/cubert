"""Check the fnox wiring that Ansible gets with `secrets_provider: proton-pass`."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

from tests.support import project_env, render_template, run


@pytest.fixture(scope="module")
def project(tmp_path_factory: pytest.TempPathFactory) -> Path:
    if shutil.which("copier") is None:
        pytest.skip("needs copier on PATH")
    root = render_template(
        tmp_path_factory.mktemp("render"),
        ansible="true",
        openspec="none",
        secrets_provider="proton-pass",
        secrets_vault="demo-vault",
    )
    run(["git", "init", "--quiet"], root)
    return root


def test_fnox_config_has_the_opentofu_settings_and_no_secrets(project: Path) -> None:
    fnox = tomllib.loads((project / "ansible/fnox.toml").read_text())

    assert fnox["if_missing"] == "error"
    assert fnox["env"] == "exec"
    assert fnox["redact_exec"] is True
    assert fnox["daemon"] == {"enabled": True, "idle_timeout": "1h"}
    assert fnox["providers"]["proton"] == {"type": "proton-pass", "vault": "demo-vault"}
    assert fnox["secrets"] == {}


def test_ansible_only_project_gets_no_opentofu_hook_or_vault_link(
    project: Path,
) -> None:
    wt = tomllib.loads((project / ".config/wt.toml").read_text())
    agents = (project / "AGENTS.md").read_text()

    assert "post-start" not in wt
    assert ".vault_pass" not in (project / ".worktreelinks").read_text()
    assert "`ansible:playbook` reads" in (project / "docs/setup.md").read_text()
    assert "such as with `mise run secrets:set`. One" in agents
    assert "- Never run `fnox set`." in agents


def test_vault_link_stays_without_proton_pass(tmp_path: Path) -> None:
    if shutil.which("copier") is None:
        pytest.skip("needs copier on PATH")
    root = render_template(tmp_path, ansible="true", openspec="none")

    assert "ansible/.vault_pass" in (root / ".worktreelinks").read_text()
    assert not (root / "ansible/fnox.toml").exists()


@pytest.mark.parametrize("fnox", [True, False])
def test_playbook_runs_in_fnox_exec_only_with_fnox_toml(
    tmp_path: Path, project: Path, fnox: bool
) -> None:
    root = tmp_path / "project"
    shutil.copytree(project, root, symlinks=True)
    if not fnox:
        (root / "ansible/fnox.toml").unlink()
    calls = tmp_path / "calls"
    tools = tmp_path / "bin"
    tools.mkdir()
    (tools / "ansible-playbook").write_text(
        f'#!/bin/sh\necho "ansible-playbook $*" >> {calls}\n'
    )
    (tools / "fnox").write_text(
        f'#!/bin/sh\necho "fnox $*" >> {calls}\n'
        'while [ "$1" != -- ]; do shift; done\nshift\nexec "$@"\n'
    )
    for tool in tools.iterdir():
        tool.chmod(0o755)
    env = project_env()
    env["PATH"] = f"{tools}{os.pathsep}{env['PATH']}"

    result = subprocess.run(  # noqa: S603
        ["bash", str(root / ".config/mise/tasks/ansible/playbook"),  # noqa: S607
         "playbooks/site.yml", "--tags", "web"],
        cwd=root / "ansible",
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )  # fmt: skip

    assert result.returncode == 0, result.stderr
    command = "ansible-playbook playbooks/site.yml --tags web"
    expected = [f"fnox exec -- {command}", command] if fnox else [command]
    assert calls.read_text().splitlines() == expected


def test_hook_step_rejects_a_lookup_without_default_undef(
    tmp_path: Path, project: Path
) -> None:
    root = tmp_path / "project"
    shutil.copytree(project, root, symlinks=True)
    steps = json.loads(
        run(["pkl", "eval", "--format", "json", ".config/hk/cubert.pkl"], root)
    )["steps"]
    (root / "ansible/ansible.cfg").write_text("[defaults]\ninventory = inventory/\n")
    (root / "ansible/inventory").mkdir()
    (root / "ansible/inventory/hosts.yml").write_text(
        "---\nall:\n  vars:\n    token: \"{{ lookup('env', 'TOKEN') }}\"\n"
    )

    result = subprocess.run(  # noqa: S603
        ["bash", "-c", steps["ansible-secrets"]["check"]],  # noqa: S607
        cwd=root / "ansible",
        env=project_env(),
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1, result.stderr
    assert "inventory/hosts.yml:4: write the lookup as" in result.stdout

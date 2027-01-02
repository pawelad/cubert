"""Check that secrets:set writes the field with pass-cli, then the fnox.toml entry."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest

from tests.support import project_env, render_template

TASK = ".config/mise/tasks/secrets/set"
# Logs each call as a JSON line, with stdin for `item create`.
STUB_PROTON = """#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
call = {"args": args}
if args[:2] == ["item", "create"]:
    call["stdin"] = json.loads(sys.stdin.read())
with open(os.environ["CALLS"], "a") as log:
    log.write(json.dumps(call) + "\\n")
if args[:2] == ["item", "list"]:
    if os.environ.get("PASS_FAIL"):
        sys.exit(1)
    if os.environ.get("EDIT"):
        with open(os.environ["EDIT"], "a") as fnox:
            fnox.write('OTHER = { provider = "proton", value = "O/o" }\\n')
    titles = os.environ["PASS_ITEMS"].split(",")
    # As pass-cli 2.8.2 prints it. A `~` marks a trashed item.
    print(json.dumps({"items": [
        {"title": title.strip("~"), "state": "Trashed" if "~" in title else "Active"}
        for title in titles
    ]}))
"""
STUB_FNOX = """#!/bin/sh
printf '%s\\n' "{\\"args\\": \\"$*\\", \\"cwd\\": \\"$(basename "$PWD")\\"}" >> "$CALLS"
"""


@pytest.fixture(scope="module")
def rendered(tmp_path_factory: pytest.TempPathFactory) -> Path:
    if shutil.which("copier") is None:
        pytest.skip("needs copier on PATH")
    return render_template(
        tmp_path_factory.mktemp("render"),
        opentofu="true",
        ansible="true",
        openspec="none",
        secrets_provider="proton-pass",
        secrets_vault="demo-vault",
    )


@pytest.fixture
def project(tmp_path: Path, rendered: Path) -> Path:
    """Copy the task and both fnox.toml files, so each test edits its own."""
    root = tmp_path / "project"
    for name in [TASK, "opentofu/fnox.toml", "ansible/fnox.toml"]:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(rendered / name, root / name)
    return root


def run_task(
    root: Path,
    *args: str,
    stdin: str = "s3cret\n",
    items: str = "Grafana",
    **usage: str,
) -> tuple[subprocess.CompletedProcess[str], list[dict[str, Any]]]:
    """Run the task with stub pass-cli and fnox, and return the result and the calls."""
    tools = root.parent / "bin"
    tools.mkdir(exist_ok=True)
    for name, body in {"pass-cli": STUB_PROTON, "fnox": STUB_FNOX}.items():
        (tools / name).write_text(body)
        (tools / name).chmod(0o755)
    calls = root.parent / "calls"
    calls.write_text("")
    env = project_env()
    env.update(
        PATH=f"{tools}{os.pathsep}{env['PATH']}", CALLS=str(calls), PASS_ITEMS=items
    )
    env.update({f"usage_{key}": value for key, value in usage.items()})
    name, ref = args
    env.update(usage_name=name, usage_ref=ref)
    result = subprocess.run(  # noqa: S603
        [sys.executable, root / TASK],
        cwd=root,
        env=env,
        input=stdin,
        capture_output=True,
        text=True,
        check=False,
    )
    return result, [json.loads(line) for line in calls.read_text().splitlines()]


def secrets(root: Path, tool: str) -> dict[str, dict[str, Any]]:
    return tomllib.loads((root / tool / "fnox.toml").read_text())["secrets"]


def test_new_item_gets_the_value_from_stdin_and_a_sorted_entry(project: Path) -> None:
    fnox = project / "ansible/fnox.toml"
    fnox.write_text(
        fnox.read_text()
        + 'A_TOKEN = { provider = "proton", value = "A/token" }\n'
        + 'Z_TOKEN = { provider = "proton", value = "Z/token" }\n'
    )

    result, calls = run_task(
        project,
        "GRAFANA_ADMIN_PASSWORD",
        "Grafana Cloud/admin_password",
        items="Grafana",
        **{"for": "ansible", "description": 'grafana "admin" password'},
    )

    assert result.returncode == 0, result.stderr
    [listing, create, clear] = calls
    assert listing["args"] == ["item", "list", "demo-vault", "--output", "json"]
    assert create["args"] == [
        "item", "create", "custom", "--vault-name", "demo-vault", "--from-template", "-"
    ]  # fmt: skip
    assert create["stdin"]["title"] == "Grafana Cloud"
    assert create["stdin"]["sections"][0]["fields"] == [
        {"field_name": "admin_password", "field_type": "hidden", "value": "s3cret"}
    ]
    assert clear == {"args": "daemon clear", "cwd": "ansible"}
    assert list(secrets(project, "ansible")) == [
        "A_TOKEN", "GRAFANA_ADMIN_PASSWORD", "Z_TOKEN"
    ]  # fmt: skip
    assert secrets(project, "ansible")["GRAFANA_ADMIN_PASSWORD"] == {
        "provider": "proton",
        "value": "Grafana Cloud/admin_password",
        "description": 'grafana "admin" password',
    }
    assert "default=undef()" in result.stdout
    assert "s3cret" not in result.stdout + result.stderr


def test_existing_item_gets_the_field_and_a_text_value_stays_readable(
    project: Path,
) -> None:
    result, calls = run_task(
        project,
        "TF_VAR_grafana_url",
        "Grafana/url",
        stdin="https://grafana.example.com",
        **{"for": "opentofu", "description": "Grafana URL", "text": "true"},
    )

    assert result.returncode == 0, result.stderr
    assert calls[1]["args"] == [
        "item", "update", "--vault-name", "demo-vault", "--item-title", "Grafana",
        "--field", "url=https://grafana.example.com", "--field-type", "text",
    ]  # fmt: skip
    assert secrets(project, "opentofu")["TF_VAR_grafana_url"]["sensitive"] is False
    assert secrets(project, "ansible") == {}


def test_rotation_finds_the_entry_without_for_or_description(project: Path) -> None:
    fnox = project / "ansible/fnox.toml"
    fnox.write_text(
        fnox.read_text()
        + 'DB_PASSWORD = { provider = "proton", value = "Db/password" }\n'
    )
    before = fnox.read_text()

    result, calls = run_task(project, "DB_PASSWORD", "Db/password", items="Db")

    assert result.returncode == 0, result.stderr
    assert calls[1]["args"][:2] == ["item", "update"]
    assert fnox.read_text() == before


def test_rotation_keeps_a_value_that_is_not_secret_in_a_text_field(
    project: Path,
) -> None:
    fnox = project / "ansible/fnox.toml"
    fnox.write_text(
        fnox.read_text()
        + 'DB_URL = { provider = "proton", value = "Db/url", sensitive = false }\n'
    )

    result, calls = run_task(project, "DB_URL", "Db/url", items="Db")

    assert result.returncode == 0, result.stderr
    assert calls[1]["args"][-2:] == ["--field-type", "text"]


def test_text_on_a_secret_entry_fails_before_any_write(project: Path) -> None:
    fnox = project / "ansible/fnox.toml"
    fnox.write_text(
        fnox.read_text()
        + 'DB_PASSWORD = { provider = "proton", value = "Db/password" }\n'
    )

    result, calls = run_task(
        project, "DB_PASSWORD", "Db/password", items="Db", text="true"
    )

    assert result.returncode == 1
    assert "set sensitive = false there first" in result.stderr
    assert calls == []


NEW_ANSIBLE = {"for": "ansible", "description": "d"}


@pytest.mark.parametrize(
    ("args", "usage", "stdin", "error"),
    [
        (("NEW", "Item/field"), {"description": "d"}, "v", "pass --for opentofu"),
        (("NEW", "Item/field"), {"for": "ansible"}, "v", "needs --description"),
        (("NEW", "Item/Field"), {"for": "ansible"}, "v", "snake_case field"),
        (("NEW", "field"), {"for": "ansible"}, "v", "snake_case field"),
        (("NEW", "Vault/Item/field"), {"for": "ansible"}, "v", "without a slash"),
        (("NEW", "id:abc/field"), {"for": "ansible"}, "v", "leading 'id:'"),
        (("1NEW", "Item/field"), {"for": "ansible"}, "v", "environment variable"),
        (("NEW", "Item/field"), {"for": "ansible", "description": "d"}, "\n", "empty"),
        (("NEW", "Item/field"), NEW_ANSIBLE, " \r\n", "empty"),
        (("NEW", "Item/field"), NEW_ANSIBLE, " v\n", "trims"),
        (("NEW", "Item/field"), {"for": "ansible", "description": "d"}, "\0", "binary"),
    ],
)
def test_bad_input_fails_before_any_write(
    project: Path,
    args: tuple[str, str],
    usage: dict[str, str],
    stdin: str,
    error: str,
) -> None:
    before = (project / "ansible/fnox.toml").read_text()

    result, calls = run_task(project, *args, stdin=stdin, **usage)

    assert result.returncode == 1
    assert error in result.stderr
    assert calls == []
    assert (project / "ansible/fnox.toml").read_text() == before


@pytest.mark.parametrize(
    ("items", "error"),
    [("Item~", "the trash of demo-vault"), ("Item,Item", "has 2 items named Item")],
)
def test_an_ambiguous_title_fails_before_any_write(
    project: Path, items: str, error: str
) -> None:
    result, calls = run_task(
        project,
        "NEW",
        "Item/field",
        items=items,
        **{"for": "ansible", "description": "d"},
    )

    assert result.returncode == 1
    assert error in result.stderr
    assert [call["args"][:2] for call in calls] == [["item", "list"]]
    assert "NEW" not in secrets(project, "ansible")


def test_a_table_it_cannot_edit_fails_before_any_write(project: Path) -> None:
    fnox = project / "ansible/fnox.toml"
    fnox.write_text(fnox.read_text().replace("[secrets]", "[ secrets ]"))
    before = fnox.read_text()

    result, calls = run_task(
        project, "NEW", "Item/field", **{"for": "ansible", "description": "d"}
    )

    assert result.returncode == 1
    assert "ansible/fnox.toml is unchanged" in result.stderr
    assert 'NEW = { provider = "proton", value = "Item/field"' in result.stderr
    assert "Traceback" not in result.stderr
    assert calls == []
    assert fnox.read_text() == before


def test_an_edit_made_during_the_write_survives(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The stub appends an entry as it lists the items, as a second secrets:set would.
    fnox = project / "ansible/fnox.toml"
    monkeypatch.setenv("EDIT", str(fnox))

    result, _ = run_task(
        project,
        "NEW",
        "Item/field",
        items="Item",
        **{"for": "ansible", "description": "d"},
    )

    text = fnox.read_text()
    assert "OTHER = " in text, result.stderr
    assert text.count("NEW = ") == 1


def test_an_entry_for_another_field_is_left_alone(project: Path) -> None:
    fnox = project / "opentofu/fnox.toml"
    fnox.write_text(
        fnox.read_text()
        + 'TF_VAR_token = { provider = "proton", value = "Old/token" }\n'
    )

    result, calls = run_task(project, "TF_VAR_token", "New/token")

    assert result.returncode == 1
    assert "reads another value" in result.stderr
    assert calls == []


def test_a_failed_listing_creates_nothing(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PASS_FAIL", "1")

    result, calls = run_task(
        project, "NEW", "Item/field", **{"for": "ansible", "description": "d"}
    )

    assert result.returncode == 1
    assert "pass-cli item list failed" in result.stderr
    assert [call["args"][:2] for call in calls] == [["item", "list"]]
    assert "NEW" not in secrets(project, "ansible")


def test_one_tool_needs_no_for_flag(tmp_path: Path) -> None:
    if shutil.which("copier") is None:
        pytest.skip("needs copier on PATH")
    root = render_template(
        tmp_path,
        ansible="true",
        openspec="none",
        secrets_provider="proton-pass",
        secrets_vault="demo-vault",
    )

    result, _ = run_task(
        root, "DB_PASSWORD", "Db/password", items="Db", description="db_password"
    )

    assert result.returncode == 0, result.stderr
    assert '#USAGE flag "--for' not in (root / TASK).read_text()
    assert "DB_PASSWORD" in secrets(root, "ansible")

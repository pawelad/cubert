"""Test that check_ansible_secrets.py accepts only strict, declared env lookups."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.support import load_script

check_ansible_secrets = load_script(
    "template/.config/hk/[% if ansible %]checks[% endif %]/check_ansible_secrets.py"
)
STRICT = "\"{{ lookup('ansible.builtin.env', 'DB_PASSWORD', default=undef()) }}\""


def make_project(
    root: Path,
    value: str = STRICT,
    *,
    inventory: str | None = "inventory/",
    secrets: tuple[str, ...] = ("DB_PASSWORD",),
    fnox: bool = True,
) -> Path:
    """Write ansible.cfg, an inventory and fnox.toml, and return the root.

    `value` is the YAML scalar of the `password` variable, quotes included.
    """
    cfg = "[defaults]\nroles_path = roles\n"
    if inventory is not None:
        cfg += f"inventory = {inventory}\n"
    (root / "ansible.cfg").write_text(cfg)
    (root / "inventory/group_vars").mkdir(parents=True)
    (root / "inventory/hosts.yml").write_text("---\nall:\n  hosts:\n    web:\n")
    (root / "inventory/group_vars/all.yml").write_text(
        f'---\nuser: "admin"\npassword: {value}\n'
    )
    if fnox:
        entries = "".join(
            f'{name} = {{ provider = "proton", value = "Db/password" }}\n'
            for name in secrets
        )
        (root / "fnox.toml").write_text(f"[secrets]\n{entries}")
    return root


def test_a_strict_declared_lookup_passes(tmp_path: Path) -> None:
    assert check_ansible_secrets.check(make_project(tmp_path)) == []


@pytest.mark.parametrize(
    "value",
    [
        "\"{{ lookup('env', 'DB_PASSWORD') }}\"",
        "\"{{ lookup('ansible.builtin.env', 'DB_PASSWORD') }}\"",
        "\"{{ lookup('ansible.builtin.env', 'DB_PASSWORD', default='') }}\"",
        "\"{{ lookup('ansible.builtin.env', 'DB_PASSWORD', default=Undefined) }}\"",
        '\'{{ lookup("ansible.builtin.env", "DB_PASSWORD", default=undef()) }}\'',
        '"{{ lookup(\\"env\\", \\"DB_PASSWORD\\") }}"',
        "\"{{ query('env', 'DB_PASSWORD') }}\"",
        "\"{{ q('env', 'DB_PASSWORD') }}\"",
        "\"{{ lookup('ansible.legacy.env', 'DB_PASSWORD') }}\"",
        "'{{ lookup(''env'', ''DB_PASSWORD'') }}'",
    ],
)
def test_any_other_lookup_form_fails_with_its_line(tmp_path: Path, value: str) -> None:
    errors = check_ansible_secrets.check(make_project(tmp_path, value))

    form = check_ansible_secrets.FORM
    assert errors == [f"inventory/group_vars/all.yml:3: write the lookup as {form}"]


def test_a_name_without_a_fnox_entry_fails(tmp_path: Path) -> None:
    errors = check_ansible_secrets.check(make_project(tmp_path, secrets=("OTHER",)))

    [error] = errors
    assert error.startswith("inventory/group_vars/all.yml:3: DB_PASSWORD has no entry")


def test_without_fnox_toml_nothing_is_checked(tmp_path: Path) -> None:
    root = make_project(tmp_path, "\"{{ lookup('env', 'HOME') }}\"", fnox=False)

    assert check_ansible_secrets.check(root) == []


def test_lookups_outside_the_inventory_are_not_checked(tmp_path: Path) -> None:
    root = make_project(tmp_path)
    (root / "roles/demo/tasks").mkdir(parents=True)
    (root / "roles/demo/tasks/main.yml").write_text(
        "---\n- ansible.builtin.debug:\n    msg: \"{{ lookup('env', 'HOME') }}\"\n"
    )

    assert check_ansible_secrets.check(root) == []


def test_each_inventory_path_in_ansible_cfg_is_checked(tmp_path: Path) -> None:
    root = make_project(tmp_path, inventory="inventory/hosts.yml, extra")
    (root / "inventory/group_vars/all.yml").write_text("---\nuser: admin\n")
    (root / "extra").mkdir()
    (root / "extra/prod.ini").write_text(
        "[web]\nweb1 token=\"{{ lookup('env', 'TOKEN') }}\"\n"
    )

    errors = check_ansible_secrets.check(root)

    assert [error.split(":", 1)[0] for error in errors] == ["extra/prod.ini"]


@pytest.mark.parametrize("folder", ["group_vars", "host_vars"])
def test_variables_next_to_an_inventory_file_are_checked(
    tmp_path: Path, folder: str
) -> None:
    root = make_project(tmp_path, inventory="inventory/hosts.yml")
    variables = root / "inventory" / folder / "web/main.yml"
    variables.parent.mkdir(parents=True)
    variables.write_text("---\ntoken: \"{{ lookup('env', 'TOKEN') }}\"\n")

    [error] = check_ansible_secrets.check(root)

    assert error.startswith(f"inventory/{folder}/web/main.yml:2:")


def test_a_comment_after_the_inventory_path_is_dropped(tmp_path: Path) -> None:
    value = "\"{{ lookup('env', 'DB_PASSWORD') }}\""
    root = make_project(tmp_path, value, inventory="inventory ; the hosts")

    assert len(check_ansible_secrets.check(root)) == 1


def test_an_absolute_inventory_path_is_checked(tmp_path: Path) -> None:
    root = tmp_path / "ansible"
    root.mkdir()
    shared = tmp_path / "shared"
    shared.mkdir()
    (shared / "hosts.ini").write_text("web1 x=\"{{ lookup('env', 'X') }}\"\n")
    make_project(root, inventory=str(shared))

    [error] = check_ansible_secrets.check(root)

    assert error.startswith(f"{shared}/hosts.ini:1:")


def test_secrets_with_a_misspelled_inventory_fail(tmp_path: Path) -> None:
    errors = check_ansible_secrets.check(make_project(tmp_path, inventory="invntory"))

    assert "names no inventory that exists" in errors[0]


def test_secrets_without_an_inventory_in_ansible_cfg_fail(tmp_path: Path) -> None:
    errors = check_ansible_secrets.check(make_project(tmp_path, inventory=None))

    assert errors[-1] == "Fix: set `inventory` under [defaults] in ansible.cfg."


def test_no_inventory_and_no_secrets_passes(tmp_path: Path) -> None:
    root = make_project(tmp_path, inventory=None, secrets=())

    assert check_ansible_secrets.check(root) == []


def test_main_prints_each_error_and_fails(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = make_project(tmp_path, secrets=())
    monkeypatch.setattr("sys.argv", ["check_ansible_secrets.py", str(root)])

    assert check_ansible_secrets.main() == 1
    assert "DB_PASSWORD has no entry" in capsys.readouterr().out


def test_main_without_a_directory_prints_usage(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.argv", ["check_ansible_secrets.py"])

    assert check_ansible_secrets.main() == 2
    assert "Usage:" in capsys.readouterr().err

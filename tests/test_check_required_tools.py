"""Test the check that `mise.toml` configures every tool the shared steps call."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from tests.support import load_script

if TYPE_CHECKING:
    from pathlib import Path

check_required_tools = load_script("template/.config/hk/checks/check_required_tools.py")


def test_configured_tools_pass() -> None:
    config = '[tools]\nhk = { version = "2.11.1" }\n"pypi:copier" = "9.19.1"\n'
    assert check_required_tools.missing("# Comment\nhk\npypi:copier\n", config) == []


def test_missing_tool_fails() -> None:
    missing = check_required_tools.missing("hk\njq\n", '[tools]\nhk = "2.11.1"\n')
    assert missing == ["jq"]


def test_config_without_tools_lists_every_tool() -> None:
    assert check_required_tools.missing("hk\n", "[settings]\n") == ["hk"]


def test_names_mode_prints_missing_tools_and_passes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / ".config/mise").mkdir(parents=True)
    (tmp_path / ".config/mise/required-tools").write_text("hk\njq\nuv\n")
    (tmp_path / "mise.toml").write_text('[tools]\nhk = "2.11.1"\n')
    monkeypatch.chdir(tmp_path)
    status = check_required_tools.main(["--names"])
    assert (status, capsys.readouterr().out) == (0, "jq\nuv\n")


def test_tool_below_its_minimum_fails() -> None:
    old = check_required_tools.outdated("hk>=2.11.1\n", '[tools]\nhk = "1.51.0"\n')
    assert old == [("hk", "2.11.1", "1.51.0")]


def test_tool_at_or_above_its_minimum_passes() -> None:
    required = "hk>=2.11.1\njq>=1.7\n"
    config = '[tools]\nhk = { version = "2.11.1" }\njq = "1.10.0"\n'
    assert check_required_tools.outdated(required, config) == []


def test_unpinned_tool_is_not_compared() -> None:
    config = '[tools]\nhk = "latest"\n'
    assert check_required_tools.outdated("hk>=2.11.1\n", config) == []


def test_minimum_is_not_part_of_the_tool_name() -> None:
    config = '[tools]\nhk = "2.11.1"\n'
    assert check_required_tools.missing("hk>=2.11.1\n", config) == []


def test_names_mode_keeps_the_minimum_of_a_missing_tool(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / ".config/mise").mkdir(parents=True)
    (tmp_path / ".config/mise/required-tools").write_text("fnox>=1.50.0\nuv\n")
    (tmp_path / "mise.toml").write_text('[tools]\nuv = "1.0.0"\n')
    monkeypatch.chdir(tmp_path)
    status = check_required_tools.main(["--names"])
    assert (status, capsys.readouterr().out) == (0, "fnox>=1.50.0\n")


def test_names_mode_prints_the_pinned_minimum_of_an_outdated_tool(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / ".config/mise").mkdir(parents=True)
    (tmp_path / ".config/mise/required-tools").write_text("hk>=2.11.1\njq\n")
    (tmp_path / "mise.toml").write_text('[tools]\nhk = "1.51.0"\n')
    monkeypatch.chdir(tmp_path)
    status = check_required_tools.main(["--names"])
    assert (status, capsys.readouterr().out) == (0, "jq\nhk@2.11.1\n")


def test_check_mode_names_the_outdated_tool(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / ".config/mise").mkdir(parents=True)
    (tmp_path / ".config/mise/required-tools").write_text("hk>=2.11.1\n")
    (tmp_path / "mise.toml").write_text('[tools]\nhk = "1.51.0"\n')
    monkeypatch.chdir(tmp_path)
    status = check_required_tools.main([])
    out = capsys.readouterr().out
    assert status == 1
    assert "hk 1.51.0 is below 2.11.1" in out
    assert "Fix: mise run setup" in out


def test_names_mode_adds_a_tool_from_its_channel(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / ".config/mise").mkdir(parents=True)
    required = "node@lts\nnpm:@fission-ai/openspec\n"
    (tmp_path / ".config/mise/required-tools").write_text(required)
    (tmp_path / "mise.toml").write_text("[tools]\n")
    monkeypatch.chdir(tmp_path)
    status = check_required_tools.main(["--names"])
    assert (status, capsys.readouterr().out) == (
        0,
        "node@lts\nnpm:@fission-ai/openspec\n",
    )


def test_channels_mode_prints_each_pinned_channel_tool(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / ".config/mise").mkdir(parents=True)
    (tmp_path / ".config/mise/required-tools").write_text("hk\nnode@lts\nbun@lts\n")
    # bun still holds its seed, which setup pins: upgrade has no version to compare.
    config = '[tools]\nhk = "2.11.1"\nnode = "24.11.0"\nbun = "lts"\n'
    (tmp_path / "mise.toml").write_text(config)
    monkeypatch.chdir(tmp_path)
    status = check_required_tools.main(["--channels"])
    assert (status, capsys.readouterr().out) == (0, "node lts 24.11.0\n")


def test_a_major_works_as_a_channel() -> None:
    required = "demo@2\njq\n"
    pinned = '[tools]\ndemo = "2.5.0"\njq = "1.8.2"\n'
    assert check_required_tools.missing(required, pinned) == []
    assert check_required_tools.channels(required, pinned) == [("demo", "2", "2.5.0")]


def test_a_seeded_major_is_unpinned_only_for_its_own_tool() -> None:
    config = '[tools]\ndemo = "2"\njq = "1"\n'
    assert check_required_tools.unpinned(config, "demo@2\njq\n") == ["demo@2"]


def test_a_seeded_line_is_unpinned() -> None:
    config = '[tools]\npython = "3.14"\n'
    assert check_required_tools.unpinned(config, "python@3.14\n") == ["python@3.14"]


def test_channel_is_not_part_of_the_tool_name() -> None:
    config = '[tools]\nnode = "24.11.0"\n'
    assert check_required_tools.missing("node@lts\n", config) == []


@pytest.mark.parametrize(
    ("configured", "expected"),
    [
        ('"9.19.1"', ["pypi:copier[python=3.14]@9.19.1"]),
        (
            '{ version = "9.19.1", python = "3.12" }',
            ["pypi:copier[python=3.14]@9.19.1"],
        ),
        ('{ version = "9.19.1", python = "3.14" }', []),
        (
            '["9.19.1", "9.18.0"]',
            [
                "pypi:copier[python=3.14]@9.19.1",
                "pypi:copier[python=3.14]@9.18.0",
            ],
        ),
    ],
)
def test_runtime_repairs_preserve_configured_versions(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    configured: str,
    expected: list[str],
) -> None:
    (tmp_path / ".config/mise").mkdir(parents=True)
    (tmp_path / ".config/mise/required-tools").write_text("pypi:copier[python=3.14]\n")
    (tmp_path / "mise.toml").write_text(f'[tools]\n"pypi:copier" = {configured}\n')
    monkeypatch.chdir(tmp_path)
    assert check_required_tools.main(["--names"]) == 0
    assert capsys.readouterr().out.split() == expected


def test_seeded_inline_options_can_put_the_version_in_any_position() -> None:
    config = '[tools]\nyamllint = { python = "3.14", version = "latest" }\n'
    assert check_required_tools.unpinned(config) == ["yamllint@latest"]


def test_seeded_version_list_preserves_its_pinned_versions() -> None:
    config = '[tools]\nnode = ["24.22.2", "lts"]\n'
    assert check_required_tools.unpinned(config) == ["node@24.22.2", "node@lts"]


def test_seeded_latest_tool_carries_its_minimum() -> None:
    config = '[tools]\nfnox = "latest"\n'
    assert check_required_tools.unpinned(config, "fnox>=1.50.0\n") == [
        "fnox@latest>=1.50.0"
    ]


def test_names_mode_adds_a_missing_tool_with_its_options(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / ".config/mise").mkdir(parents=True)
    required = "github:github/gh-actions-lock[bin=gh-actions-lock]>=0.5.1\n"
    (tmp_path / ".config/mise/required-tools").write_text(required)
    (tmp_path / "mise.toml").write_text("[tools]\n")
    monkeypatch.chdir(tmp_path)
    assert check_required_tools.main(["--names"]) == 0
    assert capsys.readouterr().out == required


def test_runtime_repair_keeps_the_other_options(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / ".config/mise").mkdir(parents=True)
    required = "pypi:demo[bin=demo,python=3.14]\n"
    (tmp_path / ".config/mise/required-tools").write_text(required)
    (tmp_path / "mise.toml").write_text('[tools]\n"pypi:demo" = "1.0.0"\n')
    monkeypatch.chdir(tmp_path)
    assert check_required_tools.main(["--names"]) == 0
    assert capsys.readouterr().out == "pypi:demo[bin=demo,python=3.14]@1.0.0\n"


def test_missing_tool_retains_its_private_runtime_selector() -> None:
    assert check_required_tools.missing("yamllint[python=3.14]\n", "[tools]\n") == [
        "yamllint"
    ]


ANSIBLE = (
    '[tools]\n"pypi:ansible-core" = { version = "2.22.0", python = "3.14" }\n'
    '"pypi:ansible-lint" = { version = "26.11.0", python = "3.14"%s }\n'
)


def test_ansible_lint_without_a_core_pin_drifts() -> None:
    found = check_required_tools.shared_pins(ANSIBLE % "")
    assert found == [("pypi:ansible-lint", "ansible-core==2.22.0", [])]


def test_ansible_lint_with_an_old_core_pin_drifts_and_keeps_other_entries() -> None:
    config = ANSIBLE % ', with = ["ansible-core==2.21.1", "jmespath==1.1.0"]'
    found = check_required_tools.shared_pins(config)
    assert found == [
        ("pypi:ansible-lint", "ansible-core==2.22.0", ["ansible-core==2.21.1"])
    ]


def test_ansible_lint_with_the_project_core_pin_passes() -> None:
    config = ANSIBLE % ', with = ["ansible-core==2.22.0", "ansible-core-extras"]'
    assert check_required_tools.shared_pins(config) == []


def test_shared_pin_is_skipped_without_a_pinned_source() -> None:
    config = '[tools]\n"pypi:ansible-lint" = { version = "26.11.0" }\n'
    assert check_required_tools.shared_pins(config) == []


def test_check_fails_on_a_drifted_shared_pin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / ".config/mise").mkdir(parents=True)
    (tmp_path / ".config/mise/required-tools").write_text("")
    (tmp_path / "mise.toml").write_text(ANSIBLE % "")
    monkeypatch.chdir(tmp_path)
    status = check_required_tools.main([])
    out = capsys.readouterr().out
    assert status == 1
    assert "pypi:ansible-lint needs ansible-core==2.22.0" in out
    assert "Fix: mise run setup" in out


def test_ansible_lint_with_a_string_core_pin_is_read_as_a_list() -> None:
    config = ANSIBLE % ', with = "jmespath==1.1.0, ansible-core==2.22.0"'
    assert check_required_tools.shared_pins(config) == []


@pytest.mark.parametrize("pinned", [True, False])
def test_fixing_shared_pins_ends_with_a_formatted_config(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, pinned: bool
) -> None:
    (tmp_path / ".config/mise").mkdir(parents=True)
    (tmp_path / ".config/mise/required-tools").write_text("")
    entries = ', with = ["ansible-core==2.22.0"]' if pinned else ""
    (tmp_path / "mise.toml").write_text(ANSIBLE % entries)
    monkeypatch.chdir(tmp_path)
    calls: list[tuple[str, ...]] = []
    monkeypatch.setattr(check_required_tools, "_mise", lambda *args: calls.append(args))
    assert check_required_tools.main(["--fix-shared-pins"]) == 0
    assert calls[-1][:4] == ("exec", "--", "dprint", "fmt")
    assert calls[-1][-1] == "mise.toml"
    assert ("config" in {call[0] for call in calls}) is not pinned

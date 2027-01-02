"""Test the pins check that hk runs on mise.toml."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.support import load_script

if TYPE_CHECKING:
    from pathlib import Path

    import pytest

check_pins = load_script("template/.config/hk/checks/check_pins.py")


def run_on(tmp_path: Path, name: str, text: str) -> int:
    path = tmp_path / name
    path.write_text(text)
    (tmp_path / "mise.lock").write_text('[[tools.hk]]\nversion = "2.11.1"\n')
    return check_pins.main([str(path)])


def test_mise_exact_version_passes(tmp_path: Path) -> None:
    assert run_on(tmp_path, "mise.toml", '[tools]\nhk = "2.11.1"\n') == 0


def test_mise_latest_fails(tmp_path: Path) -> None:
    assert run_on(tmp_path, "mise.toml", '[tools]\nhk = "latest"\n') == 1


def test_mise_lts_fails(tmp_path: Path) -> None:
    assert run_on(tmp_path, "mise.toml", '[tools]\nnode = "lts"\n') == 1


def test_mise_floating_versions_fail(tmp_path: Path) -> None:
    for version in ("stable", "lts-iron", "sub-1", "20", "ref:main", ""):
        text = f'[tools]\nnode = "{version}"\n'
        assert run_on(tmp_path, "mise.toml", text) == 1, version


def test_mise_exact_version_forms_pass(tmp_path: Path) -> None:
    for version in ("1.7", "v1.2.3", "2026.11.0", "1.2.3-rc.1", "9.19.1+build5"):
        config = tmp_path / "mise.toml"
        config.write_text(f'[tools]\ntool = "{version}"\n')
        (tmp_path / "mise.lock").write_text(f'[[tools.tool]]\nversion = "{version}"\n')
        assert check_pins.main([str(config)]) == 0, version


def test_templated_version_fails_with_a_literal_pin_fix(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = tmp_path / "mise.toml"
    config.write_text(
        "[tools]\npython = \"{{ exec(command='cat .python-version') | trim }}\"\n"
    )
    (tmp_path / "mise.lock").write_text('[[tools.python]]\nversion = "3.14.8"\n')
    assert check_pins.main([str(config)]) == 1
    assert "Fix: write the version literally" in capsys.readouterr().out


def test_partial_request_does_not_match_its_resolved_patch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = tmp_path / "mise.toml"
    config.write_text('[tools]\nnode = "24.22"\n')
    (tmp_path / "mise.lock").write_text('[[tools.node]]\nversion = "24.22.2"\n')
    assert check_pins.main([str(config)]) == 1
    assert f'Fix: pin node = "24.22.2" in {config}' in capsys.readouterr().out


def test_partial_pin_hint_quotes_a_backend_key(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = tmp_path / "mise.toml"
    config.write_text('[tools]\n"npm:typescript" = "7.0"\n')
    (tmp_path / "mise.lock").write_text(
        '[[tools."npm:typescript"]]\nversion = "7.0.2"\n'
    )
    assert check_pins.main([str(config)]) == 1
    assert 'Fix: pin "npm:typescript" = "7.0.2"' in capsys.readouterr().out


def test_stale_exact_request_suggests_mise_lock(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = tmp_path / "mise.toml"
    config.write_text('[tools]\nnode = "24.22.3"\n')
    (tmp_path / "mise.lock").write_text('[[tools.node]]\nversion = "24.22.2"\n')
    assert check_pins.main([str(config)]) == 1
    assert "Fix: mise lock" in capsys.readouterr().out


def test_exact_request_without_a_lock_entry_fails(tmp_path: Path) -> None:
    config = tmp_path / "mise.toml"
    config.write_text('[tools]\nnode = "24.22.2"\n')
    (tmp_path / "mise.lock").write_text('[[tools.hk]]\nversion = "2.11.1"\n')
    assert check_pins.main([str(config)]) == 1


def test_missing_lockfile_fails_once_with_its_fix(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = tmp_path / "mise.toml"
    config.write_text('[tools]\nnode = "24.22.2"\nhk = "2.11.1"\n')
    assert check_pins.main([str(config)]) == 1
    assert capsys.readouterr().out.splitlines() == [
        f"{tmp_path / 'mise.lock'}: missing, so no pin can be verified. Fix: mise lock"
    ]


def test_version_prefix_can_differ_from_the_locked_spelling(tmp_path: Path) -> None:
    config = tmp_path / "mise.toml"
    config.write_text('[tools]\nnode = "v24.22.2"\n')
    (tmp_path / "mise.lock").write_text('[[tools.node]]\nversion = "24.22.2"\n')
    assert check_pins.main([str(config)]) == 0


def test_request_equal_to_a_prefixed_locked_version_passes(tmp_path: Path) -> None:
    for version in ("jq-1.8.2", "temurin-21.0.5"):
        config = tmp_path / "mise.toml"
        config.write_text(f'[tools]\ntool = "{version}"\n')
        (tmp_path / "mise.lock").write_text(f'[[tools.tool]]\nversion = "{version}"\n')
        assert check_pins.main([str(config)]) == 0, version


def test_moving_tag_that_the_lock_repeats_fails(tmp_path: Path) -> None:
    config = tmp_path / "mise.toml"
    config.write_text('[tools]\ntool = "nightly"\n')
    (tmp_path / "mise.lock").write_text('[[tools.tool]]\nversion = "nightly"\n')
    assert check_pins.main([str(config)]) == 1


def test_golang_matches_the_lock_entry_of_go(tmp_path: Path) -> None:
    config = tmp_path / "mise.toml"
    config.write_text('[tools]\ngolang = "1.25.3"\n')
    (tmp_path / "mise.lock").write_text('[[tools.go]]\nversion = "1.25.3"\n')
    assert check_pins.main([str(config)]) == 0


def test_drifted_prefixed_version_names_its_fix(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    config = tmp_path / "mise.toml"
    (tmp_path / "mise.lock").write_text('[[tools.java]]\nversion = "temurin-21.0.5"\n')
    pin = 'pin java = "temurin-21.0.5"'
    for version, fix in (("temurin-21.0.6", "mise lock"), ("temurin-21.0", pin)):
        config.write_text(f'[tools]\njava = "{version}"\n')
        assert check_pins.main([str(config)]) == 1
        assert f"Fix: {fix}" in capsys.readouterr().out

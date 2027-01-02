"""Check the prose rules: the skip marker and the step order."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.support import ROOT, run

pytestmark = pytest.mark.skipif(shutil.which("pkl") is None, reason="needs pkl on PATH")

EM_DASH = "\u2014"
MARKER = "spellchecker:disable-line"


@pytest.fixture(scope="module")
def config() -> dict[str, Any]:
    base = ROOT / "template/.config/hk/base.pkl"
    evaluated: dict[str, Any] = json.loads(
        run(["pkl", "eval", "--format", "json", str(base)], ROOT)
    )
    return evaluated


@pytest.fixture(scope="module")
def steps(config: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return config["steps"]


def run_step(command: str, path: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603
        ["bash", "-c", command.replace("{{files}}", path.name)],  # noqa: S607
        cwd=path.parent,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize(
    ("step", "name", "line"),
    [
        ("no-british-english", "notes.md", "The card color is grey."),
        ("no-british-english-comments", "card.yaml", "# The card color is grey."),
        ("no-em-dashes", "notes.md", f"One {EM_DASH} two."),
        ("no-em-dashes-comments", "card.yaml", f"# One {EM_DASH} two."),
    ],
)
def test_prose_check_skips_only_marked_lines(
    tmp_path: Path,
    steps: dict[str, dict[str, Any]],
    step: str,
    name: str,
    line: str,
) -> None:
    path = tmp_path / name
    path.write_text(f"{line} # {MARKER}\n")

    assert run_step(steps[step]["check"], path).returncode == 0

    path.write_text(f"{line} # {MARKER}\n{line}\n")
    result = run_step(steps[step]["check"], path)

    assert result.returncode == 1
    assert result.stdout.splitlines() == [f"{name}:2:{line}"]


@pytest.mark.parametrize(
    ("step", "name", "line"),
    [
        ("no-em-dashes", "notes.md", f"One {EM_DASH} two."),
        ("no-em-dashes-comments", "card.yaml", f"# One {EM_DASH} two."),
    ],
)
def test_em_dash_fixer_leaves_marked_lines_as_written(
    tmp_path: Path,
    steps: dict[str, dict[str, Any]],
    step: str,
    name: str,
    line: str,
) -> None:
    path = tmp_path / name
    marked = f"{line} # {MARKER}"
    path.write_text(f"{marked}\n{line}\n")

    assert run_step(steps[step]["fix"], path).returncode == 0

    assert path.read_text() == f"{marked}\n{line.replace(EM_DASH, '-')}\n"


CLOSED_MARKERS = [
    ("notes.md", f"<!-- {MARKER} -->"),
    ("page.j2", f"{{# {MARKER} #}}"),
    ("site.css", f"/* {MARKER} */"),
    ("query.sql", f"-- {MARKER}"),
]


@pytest.mark.parametrize(("name", "marker"), CLOSED_MARKERS)
@pytest.mark.parametrize("step", ["no-british-english", "no-em-dashes"])
def test_prose_check_skips_a_marker_in_any_comment_style(
    tmp_path: Path,
    steps: dict[str, dict[str, Any]],
    step: str,
    name: str,
    marker: str,
) -> None:
    path = tmp_path / name
    path.write_text(f"The card color is grey, {EM_DASH} as the API says. {marker}\n")

    assert run_step(steps[step]["check"], path).returncode == 0


@pytest.mark.parametrize("step", ["no-british-english", "no-em-dashes"])
def test_prose_check_flags_a_bare_marker_outside_a_comment(
    tmp_path: Path, steps: dict[str, dict[str, Any]], step: str
) -> None:
    path = tmp_path / "notes.md"
    path.write_text(f"The card color is grey, {EM_DASH} as the API says. {MARKER}\n")

    assert run_step(steps[step]["check"], path).returncode == 1


def test_em_dash_fixer_rewrites_a_line_with_a_bare_marker(
    tmp_path: Path, steps: dict[str, dict[str, Any]]
) -> None:
    path = tmp_path / "notes.md"
    path.write_text(f"One {EM_DASH} two. {MARKER}\n")

    assert run_step(steps["no-em-dashes"]["fix"], path).returncode == 0

    assert path.read_text() == f"One - two. {MARKER}\n"


@pytest.mark.parametrize(("name", "marker"), CLOSED_MARKERS)
def test_em_dash_fixer_leaves_a_marker_with_a_closer_as_written(
    tmp_path: Path, steps: dict[str, dict[str, Any]], name: str, marker: str
) -> None:
    path = tmp_path / name
    marked = f"One {EM_DASH} two. {marker}\n"
    path.write_text(marked)

    assert run_step(steps["no-em-dashes"]["fix"], path).returncode == 0

    assert path.read_text() == marked


@pytest.mark.skipif(shutil.which("typos") is None, reason="needs typos on PATH")
@pytest.mark.parametrize(
    ("name", "marker"), [*CLOSED_MARKERS, ("app.py", f"# {MARKER}")]
)
def test_typos_skips_a_marker_in_any_comment_style(
    tmp_path: Path, name: str, marker: str
) -> None:
    path = tmp_path / name
    path.write_text(f"teh {marker}\nteh\n")  # spellchecker:disable-line
    config = ROOT / "template/.config/typos.toml"

    result = subprocess.run(  # noqa: S603
        ["typos", "--config", str(config), "--format", "brief", name],  # noqa: S607
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    flagged = [line.split(":")[:2] for line in result.stdout.splitlines()]
    assert flagged == [[name, "2"]]


@pytest.mark.parametrize(
    ("twin", "full"),
    [
        ("fix-smart-quotes-comments", "fix-smart-quotes"),
        ("no-british-english-comments", "no-british-english"),
        ("no-em-dashes-comments", "no-em-dashes"),
        ("no-emojis-comments", "no-emojis"),
    ],
)
def test_comment_twin_runs_after_its_full_file_step(
    steps: dict[str, dict[str, Any]], twin: str, full: str
) -> None:
    assert steps[twin]["depends"] == [full]


@pytest.mark.parametrize(
    ("step", "line", "status"),
    [
        ("no-british-english", "In favour of it.", 1),  # spellchecker:disable-line
        ("no-british-english", "Parallelise the jobs.", 1),  # spellchecker:disable-line
        ("no-british-english", "A greyhound runs.", 0),
        ("no-british-english", "It is grey", 1),  # spellchecker:disable-line
        ("no-emojis", "A star \u2b50", 1),
        ("no-emojis", "Up \u2b06\ufe0f", 1),
        ("no-emojis", "Flag \U0001f1f5\U0001f1f1", 1),
        ("no-emojis", "A plain arrow \u2192", 0),
        ("no-dividers", "# " + "\u2500" * 5, 1),
        ("no-dividers", "# ---- Helpers ----", 1),
        ("no-dividers", "/* ===== */", 1),
        ("no-dividers", "-" * 8, 0),
        ("no-dividers", "# --- a diff header", 0),
        ("executable-shebangs", "#!/bin/sh", 1),
        ("executable-shebangs", "#![allow(unused)]", 0),
    ],
)
def test_pattern_steps_find_what_their_rule_names(
    tmp_path: Path,
    steps: dict[str, dict[str, Any]],
    step: str,
    line: str,
    status: int,
) -> None:
    path = tmp_path / "sample"
    path.write_text(f"{line}\n")

    assert run_step(steps[step]["check"], path).returncode == status


@pytest.mark.parametrize("prefix", ["", "> "])
def test_em_dash_fixer_leaves_a_line_that_would_become_a_list_item(
    tmp_path: Path, steps: dict[str, dict[str, Any]], prefix: str
) -> None:
    path = tmp_path / "notes.md"
    text = f"{prefix}{EM_DASH} Leonardo\n"
    path.write_text(text)

    assert run_step(steps["no-em-dashes"]["fix"], path).returncode == 0

    assert path.read_text() == text
    assert run_step(steps["no-em-dashes"]["check"], path).returncode == 1


@pytest.mark.parametrize("glob", ["mise-tasks/**", ".config/mise/tasks/**", "*.mts"])
def test_comment_rules_cover_file_tasks_and_module_extensions(
    steps: dict[str, dict[str, Any]], glob: str
) -> None:
    for name in ("no-dividers", "no-em-dashes-comments", "no-emojis-comments"):
        assert glob in steps[name]["glob"]


SCISSORS = "# ------------------------ >8 ------------------------"


@pytest.mark.parametrize(
    ("message", "status"),
    [
        (f"docs: add a box\n{SCISSORS}\n+.colour-box {{}}\n", 0),
        ("docs: add a colour\n", 1),
        (f"docs: add a {EM_DASH} dash\n", 1),
    ],
)
def test_commit_wording_reads_only_the_message(
    tmp_path: Path, config: dict[str, Any], message: str, status: int
) -> None:
    check = config["hooks"]["commit-msg"]["steps"]["commit-msg-wording"]["check"]
    path = tmp_path / "COMMIT_EDITMSG"
    path.write_text(message)

    result = run_step(check.replace("{{commit_msg_file}}", "{{files}}"), path)

    assert result.returncode == status
    assert ("American English" in result.stderr) == (status == 1)

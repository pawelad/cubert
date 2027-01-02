"""Check that the ownership table, `_skip_if_exists` and `template/` agree.

copier.yml only records project-owned files, so the table alone separates
template-owned from merged files. This test cannot check that split.
"""

from __future__ import annotations

import re
from fnmatch import fnmatch
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
KINDS = ("Template-owned", "Merged", "Project-owned")
# Copier writes and updates this file itself, so no row describes it.
COPIER_MANAGED = {".copier-answers.yml"}

CONDITIONAL = re.compile(r"\[% if [^%]+ %\](.*?)\[% endif %\]")


def rendered_path(template_path: str) -> str:
    """Return the path a project gets, with every optional part present."""
    parts = []
    for raw in template_path.removeprefix("template/").split("/"):
        part = raw.removesuffix(".jinja")
        part = part.replace("[[ _copier_conf.answers_file ]]", ".copier-answers.yml")
        part = part.replace("[[ opentofu_dir ]]", "<opentofu_dir>")
        part = part.replace("[[ ansible_dir ]]", "<ansible_dir>")
        parts.append(CONDITIONAL.sub(r"\1", part))
    return "/".join(parts)


def template_files() -> list[str]:
    """List the rendered path of each template file."""
    return sorted(
        rendered_path(path.relative_to(ROOT).as_posix())
        for path in (ROOT / "template").rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    )


def table_rows() -> dict[str, list[str]]:
    """Read the first table of File ownership in conventions.md, one list per kind."""
    rows: dict[str, list[str]] = {}
    for line in (ROOT / "template/docs/conventions.md").read_text().splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if line.startswith("|") and cells[0] in KINDS:
            rows[cells[0]] = re.findall(r"`([^`]+)`", cells[1])
    return rows


def raw_skip_if_exists() -> list[str]:
    """Read `_skip_if_exists` from copier.yml as written. No YAML parser needed."""
    entries = []
    in_list = False
    for line in (ROOT / "copier.yml").read_text().splitlines():
        if line.startswith("_skip_if_exists:"):
            in_list = True
        elif in_list and (match := re.match(r'\s+- "(.+)"', line)):
            entries.append(match.group(1))
        elif in_list and line.strip() and not line.lstrip().startswith("#"):
            break
    return entries


def skip_if_exists() -> list[str]:
    """Return each `_skip_if_exists` entry as a project path."""
    entries = []
    for entry in raw_skip_if_exists():
        path = entry.removeprefix("/")
        for name in ("opentofu_dir", "ansible_dir"):
            path = path.replace(f"[[ {name} ]]", f"<{name}>")
        entries.append(path)
    return entries


def matches(entry: str, path: str) -> bool:
    """A trailing slash makes the entry a directory prefix."""
    return path.startswith(entry) if entry.endswith("/") else path == entry


def kinds_of(path: str, rows: dict[str, list[str]]) -> list[str]:
    # An exact entry beats its directory: `.config/wt.toml` is merged inside `.config/`.
    exact = [kind for kind, entries in rows.items() if path in entries]
    if exact:
        return exact
    return [
        kind
        for kind, entries in rows.items()
        if any(matches(entry, path) for entry in entries)
    ]


def test_table_has_all_three_kinds() -> None:
    assert set(table_rows()) == set(KINDS)


def test_every_template_file_is_in_exactly_one_row() -> None:
    rows = table_rows()
    problems = []
    for path in template_files():
        if path in COPIER_MANAGED:
            continue
        found = kinds_of(path, rows)
        if len(found) != 1:
            problems.append(f"{path}: {found or 'no row'}")
    assert not problems, "\n".join(problems)


def test_project_owned_row_matches_skip_if_exists() -> None:
    files = [path for path in template_files() if path not in COPIER_MANAGED]
    rows = table_rows()
    skipped = set(skip_if_exists())
    # A row entry with no template file is a project-only path, such as `mise-tasks/`.
    in_row = {
        path
        for path in files
        if any(matches(entry, path) for entry in rows["Project-owned"])
    }
    assert in_row == skipped & set(files)
    stale = skipped - set(files)
    assert not stale, f"_skip_if_exists lists files that template/ lacks: {stale}"


def test_every_skip_if_exists_entry_is_anchored_to_the_project_root() -> None:
    # Copier matches like .gitignore: `biome.json` also skips `.config/biome.json`.
    unanchored = [entry for entry in raw_skip_if_exists() if not entry.startswith("/")]
    assert not unanchored, f"Start each entry with /: {unanchored}"


@pytest.mark.parametrize(
    "path", [".github/dependabot.yml", "template/.github/dependabot.yml.jinja"]
)
def test_dependabot_sets_semver_cooldowns_only_where_github_supports_them(
    path: str,
) -> None:
    # With an unsupported one, Dependabot did not run at all, and CI cannot see it.
    entries = (ROOT / path).read_text().split('- package-ecosystem: "')[1:]
    with_semver = {
        entry.split('"', 1)[0]
        for entry in entries
        if re.search(r"^\s+semver-\w+-days:", entry, re.MULTILINE)
    }

    assert entries
    assert with_semver <= {"uv", "bun"}


def test_dependabot_skips_only_the_template_owned_action_files() -> None:
    # A project's Dependabot bump to a template-owned pin conflicts on the next update.
    text = (ROOT / "template/.github/dependabot.yml.jinja").read_text()
    excluded = re.findall(r'^      - "(\.github/[^"]+)"$', text, re.MULTILINE)
    owned = [
        path
        for path in template_files()
        if path.startswith((".github/workflows/", ".github/actions/"))
        and kinds_of(path, table_rows()) == ["Template-owned"]
    ]
    missed = [path for path in owned if not any(fnmatch(path, g) for g in excluded)]
    assert owned
    assert not missed, f"Add to exclude-paths in dependabot.yml: {missed}"
    # Dependabot's own fnmatch also lets `*` cross `/`, so this matches what it skips.
    project_owned = [
        path
        for path in template_files()
        if path.startswith((".github/workflows/", ".github/actions/"))
        and kinds_of(path, table_rows()) == ["Project-owned"]
    ]
    hidden = [p for p in project_owned if any(fnmatch(p, g) for g in excluded)]
    assert project_owned
    assert not hidden, f"exclude-paths skips project-owned files: {hidden}"

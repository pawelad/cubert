"""Check that the hk.pkl snippets in docs/conventions/hooks.md evaluate in a project."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import textwrap
from pathlib import Path
from typing import Any

import pytest

from tests.support import project_env, render_template, run

pytestmark = pytest.mark.skipif(
    shutil.which("copier") is None
    or shutil.which("pkl") is None
    or shutil.which("hk") is None,
    reason="needs copier, pkl and hk on PATH",
)

# hk.pkl.jinja renders the amends line last, so a snippet appends below it.
HEADER = 'amends ".config/hk/cubert.pkl"\n'
# The `hooks["check"]` snippet turns off a project step, so the test adds one.
VECTOR_STEP = 'steps { ["vector"] = new Step { check = "true" } }\n'
FRAGMENT_LOOP = "[name] { exclude = super.exclude + frozenPaths }"


@pytest.fixture(scope="module")
def project(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return render_template(tmp_path_factory.mktemp("render"), typescript="true")


@pytest.fixture(scope="module")
def snippets(project: Path) -> list[str]:
    """Return each pkl block of the rendered hooks.md, in document order."""
    text = (project / "docs/conventions/hooks.md").read_text()
    blocks = re.findall(r"^( *)```pkl\n(.*?)^\1```", text, re.MULTILINE | re.DOTALL)
    return [textwrap.dedent(body) for _, body in blocks]


def evaluate(project: Path, body: str) -> dict[str, Any]:
    """Write `body` as the project hk.pkl, validate it with hk and return its JSON."""
    (project / "hk.pkl").write_text(HEADER + body)
    run(["hk", "validate"], project)
    config: dict[str, Any] = json.loads(
        run(["pkl", "eval", "--format", "json", "hk.pkl"], project)
    )
    return config


def snippet(snippets: list[str], marker: str) -> str:
    [found] = [s for s in snippets if marker in s]
    return found


def test_depends_snippet_runs_expo_types_before_tsc(
    project: Path, snippets: list[str]
) -> None:
    config = evaluate(project, snippet(snippets, '["expo-types"]'))

    assert config["steps"]["tsc"]["depends"] == ["expo-types"]


def test_generator_snippet_gives_the_step_a_fixer_that_runs_before_biome(
    project: Path, snippets: list[str]
) -> None:
    config = evaluate(project, snippet(snippets, '["api-types"]'))

    step = config["steps"]["api-types"]
    assert step["fix"] == step["check"]
    assert config["steps"]["biome"]["depends"] == ["api-types"]


def test_hook_snippet_keeps_a_step_out_of_the_check_hook(
    project: Path, snippets: list[str]
) -> None:
    config = evaluate(project, VECTOR_STEP + snippet(snippets, 'hooks {\n  ["check"]'))

    assert config["hooks"]["check"]["steps"]["vector"]["condition"] == "false"


def test_frozen_loop_snippet_excludes_the_paths_from_shared_steps(
    project: Path, snippets: list[str]
) -> None:
    config = evaluate(project, snippet(snippets, "for (name, step in shared.steps)"))

    assert "docs/legacy/**" in config["steps"]["typos"]["exclude"]
    assert "docs/legacy/**" in config["steps"]["dprint"]["exclude"]
    assert "docs/legacy/**" not in config["steps"]["yamllint"].get("exclude", [])


def test_hk_skips_the_frozen_loop_paths(project: Path, snippets: list[str]) -> None:
    # hk evaluates with pklr, which can differ from `pkl eval` and skip a loop silently.
    evaluate(project, snippet(snippets, "for (name, step in shared.steps)"))
    run(["git", "init", "--quiet"], project)
    (project / "docs/legacy").mkdir(parents=True, exist_ok=True)
    (project / "docs/legacy/old.md").write_text("colour\n")
    (project / "new.md").write_text("colour\n")

    result = subprocess.run(
        ["hk", "check", "--step", "no-british-english", "docs/legacy/old.md", "new.md"],  # noqa: S607
        cwd=project,
        env=project_env(),
        capture_output=True,
        text=True,
        check=False,
    )

    output = result.stdout + result.stderr
    assert "new.md:1:colour" in output
    assert "docs/legacy/old.md" not in output


def plan(project: Path, hook: str, path: str) -> dict[str, str]:
    """Return each step's planned status when hk runs `hook` on `path`."""
    result = subprocess.run(  # noqa: S603
        ["hk", "run", hook, "--plan", "--json", path],  # noqa: S607
        cwd=project,
        env=project_env(),
        capture_output=True,
        text=True,
        check=True,
    )
    steps = json.loads(result.stdout)["steps"]
    return {step["name"]: step["status"] for step in steps}


def test_hk_keeps_the_shared_frozen_paths_beside_the_frozen_loop(
    project: Path, snippets: list[str]
) -> None:
    # The loop snippet defines a `local frozenPaths`, which must not hide base.pkl's.
    evaluate(project, snippet(snippets, "for (name, step in shared.steps)"))
    run(["git", "init", "--quiet"], project)

    steps = plan(project, "check", "lib/vendor/a.md")

    assert steps["typos"] == "skipped"
    assert steps["no-emojis"] == "skipped"


def test_hk_frozen_snippet_skips_its_paths_in_the_frozen_steps(
    project: Path, snippets: list[str]
) -> None:
    run(["git", "init", "--quiet"], project)
    (project / "hk.pkl").write_text(HEADER)
    (project / "docs/legacy").mkdir(parents=True, exist_ok=True)
    (project / "docs/legacy/old.md").write_text("old\n")
    frozen = project / "hk-frozen.pkl"
    frozen.unlink(missing_ok=True)
    # hk caches the config, so the first plan proves that a new file reaches the cache.
    assert plan(project, "check", "docs/legacy/old.md")["typos"] == "included"
    frozen.write_text(snippet(snippets, "paths = List("))
    try:
        for hook in ("check", "pre-commit"):
            steps = plan(project, hook, "docs/legacy/old.md")
            assert steps["typos"] == "skipped"
            assert steps["no-em-dashes"] == "skipped"
            assert steps["dprint"] == "skipped"
        why = run(
            ["hk", "run", "check", "--why", "typos", "docs/legacy/old.md"], project
        )
        assert "no files matched filters" in why
        # mise run format runs pkl, which calls the flatMap only on a found file.
        config = json.loads(run(["pkl", "eval", "--format", "json", "hk.pkl"], project))
        assert "docs/legacy/**" in config["steps"]["typos"]["exclude"]
    finally:
        frozen.unlink()
    assert plan(project, "check", "docs/legacy/old.md")["typos"] == "included"


def test_dprint_leaves_a_file_under_a_hk_frozen_path_as_written(
    project: Path, snippets: list[str]
) -> None:
    run(["git", "init", "--quiet"], project)
    (project / "hk.pkl").write_text(HEADER)
    (project / "docs/legacy").mkdir(parents=True, exist_ok=True)
    frozen_file = project / "docs/legacy/recorded.json"
    frozen_file.write_text('{"a":1,   "b":2}\n')
    other = project / "other.json"
    other.write_text('{"a":1,   "b":2}\n')
    frozen = project / "hk-frozen.pkl"
    frozen.write_text(snippet(snippets, "paths = List("))
    try:
        run(["hk", "fix", "--step", "dprint", str(frozen_file), str(other)], project)
    finally:
        frozen.unlink()

    assert frozen_file.read_text() == '{"a":1,   "b":2}\n'
    assert other.read_text() == '{ "a": 1, "b": 2 }\n'


def test_dprint_config_excludes_every_shared_frozen_path(project: Path) -> None:
    # An editor runs dprint without hk, so only dprint.json keeps it off these paths.
    frozen = json.loads(
        run(["pkl", "eval", "--format", "json", ".config/hk/frozen.pkl"], project)
    )
    config = json.loads((project / ".config/dprint.json").read_text())

    assert set(frozen["paths"]) <= set(config["excludes"])


def test_glob_snippet_checks_whole_files_of_a_type(
    project: Path, snippets: list[str]
) -> None:
    config = evaluate(project, snippet(snippets, '["no-em-dashes"] { glob'))

    for full in ("no-em-dashes", "no-british-english"):
        assert "*.j2" in config["steps"][full]["glob"]
        twin = config["hooks"]["check"]["steps"][f"{full}-comments"]
        assert "*.j2" in twin["exclude"]
        assert "**/vendor/**" in twin["exclude"]


def widened(glob: str, path: str) -> str:
    """Return a full step body that widens the glob to `glob` and excludes `path`."""
    return (
        f'glob = super.glob + List("{glob}"); exclude = super.exclude + List("{path}")'
    )


# The full step widens its glob to YAML and skips one file there.
WIDENED = widened("*.yaml", "a.yaml")


def validate(project: Path, body: str) -> subprocess.CompletedProcess[str]:
    """Write `body` as the project hk.pkl and run `hk validate` without a check."""
    (project / "hk.pkl").write_text(HEADER + body)
    return subprocess.run(
        ["hk", "validate"],  # noqa: S607
        cwd=project,
        env=project_env(),
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize(
    ("glob", "path"),
    [
        ("*.yaml", "a.yaml"),
        ("*.json", "apps/x.py"),
        ("*.json", "legacy/**"),
        # hk skips the files under an excluded directory.
        ("*.json", "apps/frontend"),
    ],
)
def test_hk_rejects_a_widened_step_that_excludes_a_path_its_twin_checks(
    project: Path, glob: str, path: str
) -> None:
    body = widened(glob, path)

    result = validate(project, f'steps {{ ["no-em-dashes"] {{ {body} }} }}\n')

    assert result.returncode != 0
    assert (
        f"excludes {path}, which no-em-dashes-comments checks. Fix: mark the line"
        " spellchecker:disable-line, exclude the path from no-em-dashes-comments"
        " too, or list it in hk-frozen.pkl." in result.stderr
    )


def test_hk_omits_the_line_marker_for_a_step_that_ignores_it(project: Path) -> None:
    result = validate(project, f'steps {{ ["no-emojis"] {{ {WIDENED} }} }}\n')

    assert result.returncode != 0
    assert "which no-emojis-comments checks. Fix: exclude the path" in result.stderr


@pytest.mark.parametrize("path", ["CHANGELOG.md", "apps/frontend/app.json"])
def test_hk_accepts_a_widened_step_that_excludes_a_path_no_twin_glob_matches(
    project: Path, path: str
) -> None:
    body = widened("*.json", path)

    result = validate(project, f'steps {{ ["no-british-english"] {{ {body} }} }}\n')

    assert result.returncode == 0, result.stderr


def test_hk_skips_a_json_file_that_a_widened_step_excludes(project: Path) -> None:
    body = widened("*.json", "apps/frontend/app.json")
    result = validate(project, f'steps {{ ["no-british-english"] {{ {body} }} }}\n')
    assert result.returncode == 0, result.stderr
    run(["git", "init", "--quiet"], project)
    (project / "apps/frontend").mkdir(parents=True, exist_ok=True)
    (project / "apps/frontend/app.json").write_text("{}\n")
    (project / "apps/other.json").write_text("{}\n")

    assert plan(project, "check", "apps/frontend/app.json")["no-british-english"] == (
        "skipped"
    )
    assert plan(project, "check", "apps/other.json")["no-british-english"] == (
        "included"
    )


def test_hk_accepts_a_widened_step_whose_twin_excludes_the_same_path(
    project: Path,
) -> None:
    twin = 'exclude = super.exclude + List("a.yaml")'
    body = (
        f'steps {{ ["no-em-dashes"] {{ {WIDENED} }}\n'
        f'["no-em-dashes-comments"] {{ {twin} }} }}\n'
    )

    config = evaluate(project, body)

    assert (
        "a.yaml"
        in config["hooks"]["check"]["steps"]["no-em-dashes-comments"]["exclude"]
    )


def loop_with_user_text(snippets: list[str]) -> str:
    """Return the frozen loop with the glob fragment in it, as the text describes."""
    loop = snippet(snippets, "for (name, step in shared.steps)")
    fragment = snippet(snippets, "[name] {\n  exclude = super.exclude + frozenPaths\n")
    assert FRAGMENT_LOOP in loop
    body = loop.replace(FRAGMENT_LOOP, textwrap.indent(fragment, "      ").strip())
    # The text asks for the glob snippet's userText next to frozenPaths.
    glob = snippet(snippets, '["no-em-dashes"] { glob')
    [user_text] = [line for line in glob.splitlines() if "local userText" in line]
    return body.replace("\nsteps {", f"\n{user_text}\n\nsteps {{", 1)


def test_loop_fragment_sets_the_glob_inside_the_frozen_loop(
    project: Path, snippets: list[str]
) -> None:
    config = evaluate(project, loop_with_user_text(snippets))

    steps = config["steps"]
    check = config["hooks"]["check"]["steps"]
    assert "*.j2" in steps["no-em-dashes"]["glob"]
    assert "docs/legacy/**" in steps["no-em-dashes"]["exclude"]
    assert "*.j2" in check["no-em-dashes-comments"]["exclude"]
    assert "docs/legacy/**" in check["no-em-dashes-comments"]["exclude"]
    assert "*.j2" not in check["no-emojis-comments"]["exclude"]


def test_check_prints_a_comment_error_in_a_widened_glob_once(
    project: Path, snippets: list[str]
) -> None:
    # mise run check passes --no-fail-fast, so a matching twin would report it too.
    evaluate(project, loop_with_user_text(snippets))
    run(["git", "init", "--quiet"], project)
    (project / "card.j2").write_text("{# One \u2014 two. #}\n-- One \u2014 two.\n")

    result = subprocess.run(
        [  # noqa: S607
            "hk",
            "check",
            "--no-fail-fast",
            "--step",
            "no-em-dashes",
            "--step",
            "no-em-dashes-comments",
            "card.j2",
        ],
        cwd=project,
        env=project_env(),
        capture_output=True,
        text=True,
        check=False,
    )

    output = result.stdout + result.stderr
    assert result.returncode != 0, output
    # hk marks each failed step with a cross and an en dash.
    failed = re.findall(r"^\u2717 (\S+) \u2013 ERROR", output, re.MULTILINE)
    assert failed == ["no-em-dashes"], output


def test_change_step_snippet_adds_to_the_shared_excludes(project: Path) -> None:
    text = (project / "docs/conventions/hooks.md").read_text()
    [body] = re.findall(r"Change a shared step:\s*`(steps \{.*?\} \})`", text)

    config = evaluate(project, body + "\n")

    exclude = config["steps"]["typos"]["exclude"]
    assert "gen/**" in exclude
    assert "**/vendor/**" in exclude


def test_hk_keeps_the_shared_frozen_paths_beside_a_project_local_named_frozen(
    project: Path,
) -> None:
    # hk's evaluator resolved base.pkl's import by name in the project's scope.
    body = (
        'local frozen = List("db/**")\n'
        'steps { ["typos"] { exclude = super.exclude + frozen } }\n'
    )

    config = evaluate(project, body)

    assert {"db/**", "**/vendor/**"} <= set(config["steps"]["typos"]["exclude"])

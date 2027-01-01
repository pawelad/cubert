#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.14"
# ///
"""Fail when the template ships a tool version that cubert would have to keep current.

The template seeds `latest` (or `lts`), and the project's `mise run setup` pins it.
A tool that the required list keeps on a line (`name@2`, `python@3.14`) seeds that.
`check:repo` requires each seeded tool. The hk seed, the hk package and the hk minimum
in the required list must match cubert's own hk tool.
Dependabot skips `.jinja` workflows, so their actions must match the versions in the
template workflows that it bumps. Template workflows name tags, which the project's
`actions.lock` locks.
"""

from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path

TEMPLATE_TOOLS = Path("template/mise.toml.jinja")
REQUIRED_TOOLS = Path("template/.config/mise/required-tools.jinja")
HK_CONFIGS = (
    Path("template/.config/hk/base.pkl"),
    Path("template/.config/hk/cubert.pkl.jinja"),
    Path("hk.pkl"),
)
UNPINNED = {"latest", "lts"}

TOOL_LINE = re.compile(
    r'^"?(?P<name>[^"=\s]+)"? = (?:\{ version = )?"(?P<version>[^"]+)"(?:,.*\})?$'
)
USES = re.compile(r'uses:\s*"?(?P<action>[^"@\s.][^"@\s]*)@(?P<ref>[^"\s#]+)')
SHA = re.compile(r"[0-9a-f]{40}")
HK_PACKAGE = re.compile(r"hk/releases/download/v(?P<tag>[^/]+)/hk@(?P<version>[^#]+)#")


def template_tools(text: str) -> dict[str, str]:
    """Return the tool versions that the template seeds, across every feature block."""
    tools: dict[str, str] = {}
    in_tools = False
    for line in text.splitlines():
        if line.startswith("[") and not line.startswith("[%"):
            in_tools = line == "[tools]"
            continue
        match = TOOL_LINE.match(line)
        if in_tools and match:
            tools[match["name"]] = match["version"]
    return tools


def required_tools(text: str) -> set[str]:
    """Return the tools that `check:repo` requires, across every feature block."""
    return {
        re.sub(r"\[[^]]+\]|@(?:[a-z]+|\d+(?:\.\d+)?)$", "", line.partition(">=")[0])
        for line in text.splitlines()
        if line and not line.startswith(("[%", "#"))
    }


def required_lines(text: str) -> dict[str, str]:
    """Return the line of each tool that the required list keeps on one."""
    return dict(re.findall(r"^([^#\s]+)@(\d+(?:\.\d+)?)$", text, re.MULTILINE))


def required_minimums(text: str) -> dict[str, str]:
    """Return the minimum version of each tool that the required list gives one."""
    return dict(
        re.sub(r"\[[^]]+\]", "", line).split(">=")
        for line in text.splitlines()
        if ">=" in line and not line.startswith("#")
    )


def action_refs(text: str) -> dict[str, str]:
    """Return the version of each remote action that a workflow uses."""
    return {match["action"]: match["ref"] for match in USES.finditer(text)}


def tool_failures(root: Path) -> list[str]:
    """Return each seeded tool with a version, and any drift from the required list."""
    found: list[str] = []
    seeded = template_tools((root / TEMPLATE_TOOLS).read_text())
    required_text = (root / REQUIRED_TOOLS).read_text()
    lines = required_lines(required_text)
    # The shared config imports one hk release. As `latest`, one badly signed hk release
    # would stop the setup of every new project.
    lines["hk"] = tomllib.loads((root / "mise.toml").read_text())["tools"]["hk"]
    # mise rejects fnox 1.60.0, which is signed from main and not from its tag.
    # TODO: Seed `latest` when min_version has https://github.com/jdx/mise/pull/18152
    lines["fnox"] = "1.59.0"
    for name, version in seeded.items():
        wanted = lines.get(name, "latest")
        if version != wanted and (name in lines or version not in UNPINNED):
            found.append(f'{TEMPLATE_TOOLS}: seed {name} = "{wanted}", not {version!r}')

    required = required_tools(required_text)
    if required != set(seeded):
        found.append(
            f"{REQUIRED_TOOLS}: required tools differ from {TEMPLATE_TOOLS}:"
            f" {sorted(required ^ set(seeded))}"
        )
    return found


def hk_failures(root: Path) -> list[str]:
    """Return each hk package import whose version differs from cubert's hk tool."""
    own = tomllib.loads((root / "mise.toml").read_text())["tools"]["hk"]
    return [
        f"{path}: hk package {match['version']!r}, mise.toml has {own!r}"
        for path in HK_CONFIGS
        for match in HK_PACKAGE.finditer((root / path).read_text())
        if not match["tag"] == match["version"] == own
    ]


def hk_minimum_failures(root: Path) -> list[str]:
    """Return a failure when the required hk minimum differs from cubert's hk tool."""
    own = tomllib.loads((root / "mise.toml").read_text())["tools"]["hk"]
    minimum = required_minimums((root / REQUIRED_TOOLS).read_text()).get("hk")
    if minimum == own:
        return []
    return [f"{REQUIRED_TOOLS}: hk minimum is {minimum!r}, mise.toml has {own!r}"]


def action_failures(root: Path) -> list[str]:
    """Return each action in a `.jinja` workflow that Dependabot bumped elsewhere."""
    found: list[str] = []
    bumped: dict[str, str] = {}
    # Not template/.github/actions/: composite actions keep SHA pins.
    for path in sorted(root.glob("template/.github/workflows/*.yml")):
        bumped |= action_refs(path.read_text())
    # Not *.yml.jinja: a conditional name ends in `[% endif %].jinja`.
    for path in sorted(root.glob("template/.github/**/*.jinja")):
        for action, ref in action_refs(path.read_text()).items():
            if action in bumped and bumped[action] != ref:
                found.append(
                    f"{path.relative_to(root)}: {action}@{ref},"
                    f" other workflows use @{bumped[action]}"
                )
    return found


def sha_pin_failures(root: Path) -> list[str]:
    """Return each action that a template workflow pins to a commit instead of a tag."""
    found: list[str] = []
    # A project's setup rewrites the pin to a tag, so each update would conflict.
    for path in sorted(root.glob("template/.github/workflows/*")):
        for action, ref in action_refs(path.read_text()).items():
            # A reusable workflow from another repository cannot use the lockfile.
            if SHA.fullmatch(ref) and "/.github/workflows/" not in action:
                found.append(
                    f"{path.relative_to(root)}: {action}@{ref} is a SHA pin."
                    " Fix: name its tag, such as @v1.2.3"
                )
    return found


def failures(root: Path) -> list[str]:
    """Return every failure in the repository at `root`."""
    return (
        tool_failures(root)
        + hk_failures(root)
        + hk_minimum_failures(root)
        + action_failures(root)
        + sha_pin_failures(root)
    )


def main() -> int:
    """Print the failures in the current directory."""
    found = failures(Path())
    for failure in found:
        print(failure)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())

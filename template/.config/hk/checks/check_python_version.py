#!/usr/bin/env -S uv run --no-config --script
# /// script
# requires-python = ">=3.11"
# ///
"""Fail when a `.python-version` differs from the `python` pin in its `mise.toml`.

On a line such as `3.14`, uv prefers its own managed Python over mise's, and keeps a
`.venv` from an older patch. `mise run setup` and `mise run upgrade` pass `--fix`.
With `--tools`, print `python` and the root pin when a `.python-version` copies it.
"""

# --no-config: uv would otherwise need the Python that a stale .python-version names.

from __future__ import annotations

import re
import subprocess
import sys
import tomllib
from pathlib import Path

CONFIG = Path("mise.toml")


def python_spec(config: Path) -> object:
    """Return the `python` entry of a mise config, or None."""
    if not config.is_file():
        return None
    return tomllib.loads(config.read_text()).get("tools", {}).get("python")


def governing_config(path: Path) -> Path | None:
    """Return the nearest `mise.toml` above `path` that sets `python`, as mise does."""
    configs = (parent / CONFIG for parent in path.parents)
    return next((config for config in configs if python_spec(config)), None)


def python_pin(config: Path) -> str | None:
    """Return the exact Python version that `config` pins, if any."""
    spec = python_spec(config)
    # mise activates the first version of a list.
    first = spec[0] if isinstance(spec, list) and spec else spec
    value = first.get("version") if isinstance(first, dict) else first
    # A line such as `3.14` names no patch to copy, and the pins check reports it.
    if isinstance(value, str) and re.match(r"\d+\.\d+\.\d+", value):
        return value
    return None


def version_files() -> list[Path]:
    """Return each `.python-version` that git tracks or would track."""
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],  # noqa: S607
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split("\0")
    paths = {Path(name) for name in listed if name}
    return sorted(p for p in paths if p.name == ".python-version" and p.is_file())


def drift(path: Path, config: Path, pin: str, *, fix: bool) -> str | None:
    """Return how the version in `path` differs from the pin, if it does."""
    lines = path.read_text().splitlines()
    # uv skips comments and reads the first version.
    requests = (
        (index, line.strip())
        for index, line in enumerate(lines)
        if line.strip() and not line.lstrip().startswith("#")
    )
    index, actual = next(requests, (len(lines), ""))
    if actual == pin:
        return None
    if fix:
        lines[index : index + 1] = [pin]
        path.write_text("\n".join(lines) + "\n")
        return f"{path}: {actual or 'empty'} -> {pin}"
    return (
        f"{path}: {actual or 'empty'} does not match {config} python ({pin})."
        f" Fix: write {pin}. To change Python, edit {config} instead"
    )


def main(argv: list[str]) -> int:
    """Print each drifted `.python-version`, or with `--fix`, rewrite it to the pin."""
    fix = "--fix" in argv
    copies = [
        (path, config, pin)
        for path in version_files()
        if (config := governing_config(path)) and (pin := python_pin(config))
    ]
    if "--tools" in argv:
        root = {pin for _, config, pin in copies if config == CONFIG}
        print("".join(f"python {pin}\n" for pin in root), end="")
        return 0
    found = (drift(path, config, pin, fix=fix) for path, config, pin in copies)
    failures = [failure for failure in found if failure]
    for failure in failures:
        print(failure)
    return 0 if fix else 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

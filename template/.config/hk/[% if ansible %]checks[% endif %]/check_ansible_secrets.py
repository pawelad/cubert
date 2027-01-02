#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""Fail when the Ansible inventory reads a secret that fnox may not supply.

With `<ansible dir>/fnox.toml`, `fnox exec` exports each `[secrets]` name. The inventory
that `ansible.cfg` names reads one with the lookup below. Without `default=undef()`, an
unset name deploys an empty string. Without fnox.toml, the check passes.

Usage: check_ansible_secrets.py <ansible dir>
"""

from __future__ import annotations

import configparser
import re
import sys
import tomllib
from pathlib import Path

USAGE = __doc__.strip().splitlines()[-1]
FORM = "lookup('ansible.builtin.env', '<NAME>', default=undef())"
# Any env lookup, in any quoting: YAML escapes a quote as \" in a double-quoted string
# and doubles it in a single-quoted one. Each one must then match STRICT exactly.
ANY_ENV = re.compile(
    r"""\b(?:lookup|query|q)\(\s*(?:\\?['"]|'')"""
    r"""(?:ansible\.(?:builtin|legacy)\.)?env(?:\\?['"]|'')"""
)
STRICT = re.compile(
    r"lookup\('ansible\.builtin\.env', '([A-Za-z_][A-Za-z0-9_]*)', default=undef\(\)\)"
)


def inventory_files(ansible_dir: Path) -> list[Path] | None:
    """Return the files in the inventory that ansible.cfg names, or None without one."""
    # Ansible reads `inventory = hosts ; prod` as `hosts`.
    parser = configparser.ConfigParser(
        interpolation=None, inline_comment_prefixes=(";",)
    )
    parser.read(ansible_dir / "ansible.cfg")
    value = parser.get("defaults", "inventory", fallback="")
    paths = [
        ansible_dir / Path(part.strip()).expanduser()
        for part in value.split(",")
        if part.strip()
    ]
    if not any(path.exists() for path in paths):
        return None
    files: list[Path] = []
    for path in paths:
        if path.is_file():
            files.append(path)
            # Ansible also loads the variables next to an inventory file.
            folders = [path.parent / "group_vars", path.parent / "host_vars"]
        else:
            folders = [path]
        for folder in folders:
            files += sorted(p for p in folder.rglob("*") if p.is_file())
    return list(dict.fromkeys(files))


def check(ansible_dir: Path) -> list[str]:
    """Return one error line per bad lookup, unknown name or unchecked fnox.toml."""
    fnox = ansible_dir / "fnox.toml"
    if not fnox.is_file():
        return []
    declared = set(tomllib.loads(fnox.read_text()).get("secrets", {}))
    files = inventory_files(ansible_dir)
    if files is None:
        if not declared:
            return []
        return [
            "fnox.toml lists secrets, but ansible.cfg names no inventory that exists.",
            "Fix: set `inventory` under [defaults] in ansible.cfg.",
        ]
    errors = []
    for path in files:
        rel = (
            path.relative_to(ansible_dir) if path.is_relative_to(ansible_dir) else path
        )
        text = path.read_text(errors="replace")
        for match in ANY_ENV.finditer(text):
            number = text.count("\n", 0, match.start()) + 1
            strict = STRICT.match(text, match.start())
            if not strict:
                errors.append(f"{rel}:{number}: write the lookup as {FORM}")
            elif strict.group(1) not in declared:
                errors.append(
                    f"{rel}:{number}: {strict.group(1)} has no entry in fnox.toml,"
                    " so fnox never sets it"
                )
    return errors


def main() -> int:
    """Print each error and return 1 if there is one."""
    args = sys.argv[1:]
    if len(args) != 1:
        print(USAGE, file=sys.stderr)
        return 2
    errors = check(Path(args[0]))
    for error in errors:
        print(error)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

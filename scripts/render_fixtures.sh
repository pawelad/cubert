# shellcheck shell=bash disable=SC2154
# Sourced by render.sh, which sets ts_dirs, opentofu_dir, ansible_dir and changes_tracked.
# Small projects and known errors for each render.
# hk skips a step when no file matches its glob, so a bare render proves nothing.

# Prose rules must leave values alone: an external API can use a British spelling in a
# field name or send an em dash or a smart quote. Both files pass, and so does a
# fixtures dir.
prose_fixture() {
  mkdir -p fixtures
  printf '{\n  "colour": "red \xe2\x80\x94 \xe2\x80\x9edark\xe2\x80\x9d"\n}\n' >data.json
  printf -- '---\ncolour: "grey \xe2\x80\x94 dark"\n' >settings.yaml
  # A Markdown heading in a string is not a divider.
  printf 'story: |\n  ###### Fine print\n' >>settings.yaml
  printf '# Legacy\n\nThe colour is grey.\n' >fixtures/legacy.md
}

python_fixture() {
  mkdir -p tests
  printf '"""Demo module."""\n\n\ndef add(a: int, b: int) -> int:\n    """Return the sum of two numbers."""\n    return a + b\n' >demo.py
  printf 'from demo import add\n\n\ndef test_add_sums_two_numbers() -> None:\n    assert add(1, 2) == 3\n' >tests/test_demo.py
  skill_fixture
}

# An Agent Skill with a PEP 723 script, laid out as in a public skills repo.
skill_fixture() {
  mkdir -p skills/demo/hello/scripts tests/demo
  cat >skills/demo/hello/SKILL.md <<'MD'
---
name: hello
description: Greets a person by name. Use when the user asks for a greeting.
---

# Hello

Run `uv run scripts/hello.py --name <name>`.
MD
  cat >skills/demo/hello/scripts/hello.py <<'PY'
#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["rich"]
#
# [tool.uv]
# exclude-newer = "7 days"
# ///
"""Greet a person by name."""

import argparse

from rich.text import Text


def main() -> None:
    """Print the greeting."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True)
    name: str = parser.parse_args().name
    print(Text.assemble("Hello, ", (name, "bold"), "!").plain)


if __name__ == "__main__":
    main()
PY
  chmod +x skills/demo/hello/scripts/hello.py
  # A committed lock: the mypy step syncs it with --locked, and audit:deps scans it.
  uv lock --quiet --script skills/demo/hello/scripts/hello.py
  cat >tests/demo/test_hello.py <<'PY'
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).parents[2] / "skills/demo/hello/scripts/hello.py"


def test_hello_greets_by_name() -> None:
    result = subprocess.run(  # noqa: S603
        ["uv", "run", "--script", str(SCRIPT), "--name", "Ada"],  # noqa: S607
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout == "Hello, Ada!\n"
PY
}

typescript_fixture() {
  local dir
  for dir in $(tr -d '[]",' <<<"$ts_dirs"); do
    mkdir -p "$dir/src"
    printf '{\n  "name": "demo",\n  "private": true,\n  "type": "module"\n}\n' >"$dir/package.json"
    printf '{\n  "compilerOptions": {\n    "strict": true,\n    "noEmit": true,\n    "module": "ESNext",\n    "moduleResolution": "bundler"\n  },\n  "include": ["src"],\n  "exclude": ["src/**/*.test.ts"]\n}\n' >"$dir/tsconfig.json"
    printf 'export const add = (a: number, b: number): number => a + b;\n' >"$dir/src/add.ts"
    printf 'import { expect, test } from "bun:test";\nimport { add } from "./add";\n\ntest("add sums two numbers", () => {\n  expect(add(1, 2)).toBe(3);\n});\n' >"$dir/src/add.test.ts"
  done
}

docker_fixture() {
  # Unpinned apt and apk packages, which the shared hadolint step allows.
  cat >Dockerfile <<'DOCKERFILE'
FROM alpine:3.22 AS tools
RUN apk add --no-cache curl

FROM debian:12.11-slim
RUN apt-get update \
  && apt-get install -y --no-install-recommends curl \
  && rm -rf /var/lib/apt/lists/*
CMD ["sleep", "infinity"]
DOCKERFILE
  cat >compose.yaml <<'YAML'
---
services:
  app:
    build: "."
    healthcheck:
      test: ["CMD", "true"]
      interval: "30s"
YAML
}

# A mise tool image reads its pin from an ARG, which must match mise.toml. Setup pins
# hadolint, so this runs after it.
docker_pin_fixture() {
  local pin
  pin="$(sed -n 's/^hadolint = "\(.*\)"$/\1/p' mise.toml)"
  # Docker expands the ARG in FROM, not the shell.
  # shellcheck disable=SC2016
  printf 'ARG HADOLINT_VERSION=%s\nFROM hadolint/hadolint:${HADOLINT_VERSION} AS lint\n' "$pin" \
    | cat - Dockerfile >Dockerfile.new
  mv Dockerfile.new Dockerfile
}

# A local dependency tests installation without adding a registry or another tool.
typescript_dependency_fixture() {
  local dir
  for dir in $(tr -d '[],"' <<<"$ts_dirs"); do
    mkdir -p "$dir/fixtures/library"
    printf '{"name":"demo-library","version":"1.0.0","main":"index.js","types":"index.d.ts"}\n' \
      >"$dir/fixtures/library/package.json"
    printf 'export const offset = 0;\n' >"$dir/fixtures/library/index.js"
    printf 'export declare const offset: number;\n' >"$dir/fixtures/library/index.d.ts"
    mise x -- jq '.dependencies = {"demo-library": "file:./fixtures/library"}' \
      "$dir/package.json" >"$dir/package.json.new"
    mv "$dir/package.json.new" "$dir/package.json"
    printf 'import { offset } from "demo-library";\n\nexport const add = (a: number, b: number): number => a + b + offset;\n' \
      >"$dir/src/add.ts"
    mise x -- bun install --cwd "$dir"
    # Commit the lock, then reproduce a fresh CI checkout without node_modules.
    rm -rf "$dir/node_modules"
  done
  mise run format --all
}

opentofu_fixture() {
  printf 'output "greeting" {\n  value = "hello"\n}\n' >"$opentofu_dir/main.tf"
}

ansible_fixture() {
  mkdir -p "$ansible_dir/playbooks/nested" "$ansible_dir/playbooks/tasks" \
    "$ansible_dir/playbooks/group_vars" "$ansible_dir/roles/demo/tasks" \
    "$ansible_dir/roles/demo/templates"
  # Playbooks in playbooks/ do not find roles/ on their own.
  printf '[defaults]\nroles_path = roles\njinja2_extensions = jinja2.ext.do\n' >"$ansible_dir/ansible.cfg"
  printf -- '---\nprofile: "production"\n' >"$ansible_dir/.ansible-lint"
  cat >"$ansible_dir/playbooks/nested/site.yml" <<'YAML'
---
- name: "Configure the demo hosts"
  hosts: "all"
  roles:
    - role: "demo"
  tasks:
    - name: "Include the shared tasks"
      ansible.builtin.import_tasks: "../tasks/common.yml"
YAML
  cat >"$ansible_dir/playbooks/tasks/common.yml" <<'YAML'
---
- name: "Say hello from an included task"
  ansible.builtin.debug:
    msg: "hello"
YAML
  printf -- '---\ngreeting: "hello"\n' >"$ansible_dir/playbooks/group_vars/all.yml"
  # Parsing must not resolve variables or filters that the project supplies at runtime.
  printf '{%% do values.append(greeting) %%}\n{{ greeting | demo.custom_filter }}\n' \
    >"$ansible_dir/roles/demo/templates/config.j2"
  printf "#jinja2:variable_start_string:'[[', variable_end_string:']]'\n[[ greeting ]]\n" \
    >"$ansible_dir/roles/demo/templates/custom.j2"
  cat >"$ansible_dir/roles/demo/tasks/main.yml" <<'YAML'
---
- name: "Say hello"
  ansible.builtin.debug:
    msg: "hello"
YAML
  if [ "$secrets_provider" = proton-pass ]; then ansible_secrets_fixture; fi
}

# An inventory that reads one secret from fnox, which the ansible-secrets hook checks.
ansible_secrets_fixture() {
  mkdir -p "$ansible_dir/inventory/group_vars"
  printf 'inventory = inventory/\n' >>"$ansible_dir/ansible.cfg"
  printf -- '---\nall:\n  hosts:\n    localhost:\n' >"$ansible_dir/inventory/hosts.yml"
  cat >"$ansible_dir/inventory/group_vars/all.yml" <<'YAML'
---
demo_password: "{{ lookup('ansible.builtin.env', 'DEMO_PASSWORD', default=undef()) }}"
YAML
  printf 'DEMO_PASSWORD = { provider = "proton", value = "Demo/password", description = "demo_password" }\n' \
    >>"$ansible_dir/fnox.toml"
}

openspec_fixture() {
  mkdir -p openspec/changes/improve-greeting
  printf 'schema: "%s"\n' "$openspec" >openspec/changes/improve-greeting/.openspec.yaml
  if [ "$openspec" = changes-only ]; then
    # `openspec new change` marks schemas without a specs artifact the same way.
    printf 'skip_specs: true\n' >>openspec/changes/improve-greeting/.openspec.yaml
  fi
  cat >openspec/changes/improve-greeting/proposal.md <<'MARKDOWN'
# Improve the greeting

## Why

The demo needs a consistent greeting so callers receive the same friendly response.

## What Changes

- Return a friendly greeting to callers.

## Impact

- The demo greeting behavior.
MARKDOWN
  if [ "$openspec" = spec-driven ]; then
    mkdir -p openspec/specs/greeting openspec/changes/improve-greeting/specs/greeting
    cat >openspec/specs/greeting/spec.md <<'MARKDOWN'
# Greeting

## Purpose

Define the greeting returned to callers so the demo has a consistent response.

## Requirements

### Requirement: Greeting

The system SHALL return a greeting.

#### Scenario: Request a greeting

- **WHEN** a caller requests a greeting
- **THEN** the system returns hello
MARKDOWN
    {
      printf '## MODIFIED Requirements\n\n'
      sed -n '/^### Requirement:/,$p' openspec/specs/greeting/spec.md
    } >openspec/changes/improve-greeting/specs/greeting/spec.md
  fi
}

break_openspec_warning() {
  perl -0pi -e 's/The system SHALL return a greeting\./"The system SHALL return a greeting. " x 20/e' \
    openspec/specs/greeting/spec.md
}

break_openspec_info() {
  perl -pi -e 's/^### Requirement: Greeting$/### Requirement: Missing greeting/' \
    openspec/changes/improve-greeting/specs/greeting/spec.md
}

# An advisory must fail hk even when OpenSpec's strict exit status stays successful.
expect_openspec_info() {
  local info_log="$out/$name.openspec-info.log"
  break_openspec_info
  mise x -- openspec validate --all --strict >"$info_log" 2>&1
  grep -qF '[INFO]' "$info_log" || {
    cat "$info_log" >&2
    echo "render: the advisory fixture did not produce INFO" >&2
    return 1
  }
  # An ignored change is never staged, so no commit hook sees it.
  if [ "$changes_tracked" = true ]; then expect_hook_failure openspec_info openspec; fi
}

# hk prefixes each line that a step prints with the step name, and its command line with a
# file count. So any other prefixed line is output that a clean run must not show.
expect_quiet_steps() {
  local log="$1" ignore="${2:-^$}" noisy
  # ansible-compat parses Ansible's random temp path as Python, which warns on a digit
  # before a keyword. ansible-lint resets the warning filters, so no setting stops it.
  ignore="$ignore|^  ansible-[a-z-]+ – <unknown>:1: SyntaxWarning: invalid decimal literal$"
  noisy="$(sed -E 's/^\[[^]]+\] //' "$log" | grep -E '^  [A-Za-z0-9_.:-]+ – ' \
    | grep -vE '^  [A-Za-z0-9_.:-]+ – [0-9]+ files? – ' | grep -vE -- "$ignore" || true)"
  [ -z "$noisy" ] || {
    printf '%s\n' "$noisy" >&2
    echo "an hk step printed output on a clean run. Print it only on a failure." >&2
    return 1
  }
}

# Each case writes one known error. A check that stays green on it is not running.
break_prose() { printf '# Notes\n\nThe colour is red.\n' >notes.md; }
break_comment() { printf '# The colour is red.\n' >>settings.yaml; }
break_dash() { printf '# One \xe2\x80\x94 two.\n' >>settings.yaml; }
break_quote() { printf '# One \xe2\x80\x9ctwo\xe2\x80\x9d.\n' >>settings.yaml; }
break_divider() { printf '# ----------\n' >>settings.yaml; }
# Default yamllint allows a plain string, so this fails only with the shared rules.
break_yaml() { printf 'plain: text\n' >>settings.yaml; }
break_typo() { printf '# Notes\n\nWe recieve data.\n' >notes.md; } # spellchecker:disable-line
break_link() { printf '[Gone](docs/gone.md)\n' >notes.md; }
# Split, so that no scanner flags this script.
break_secret() { printf 'token = "ghp_%s"\n' 'qOomCIZBWchHR4v5FPp9UiQRS9CyigrCkXXuIJQPfe63f12a' >notes.txt; }
# The line that uv would resolve to its own managed Python.
break_python_version() { printf '3.14\n' >.python-version; }
break_python() { printf 'x: int = "text"\n' >>demo.py; }
# The mypy step must check a script against its inline block, which now misses rich.
# The lock follows the block, so the failure is the import and not a stale lock.
break_script_dependency() {
  sed -i.bak 's/^# dependencies = \["rich"\]$/# dependencies = []/' skills/demo/hello/scripts/hello.py
  rm skills/demo/hello/scripts/hello.py.bak
  uv lock --quiet --script skills/demo/hello/scripts/hello.py
}
break_typescript() {
  local dir
  dir="$(tr -d '[]",' <<<"$ts_dirs" | cut -d' ' -f1)"
  printf 'export const bad: number = "text";\n' >"$dir/src/bad.ts"
}
break_docker() { printf 'FROM debian\n' >Dockerfile; }
break_docker_pin() {
  sed -i.bak 's/^ARG HADOLINT_VERSION=.*/ARG HADOLINT_VERSION=0.0.1/' Dockerfile
  rm Dockerfile.bak
}
break_workflow() {
  printf 'on:\n  push:\n    branch: main\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: "true"\n' \
    >.github/workflows/broken.yml
}
# A template update to setup-mise changes an action that the lockfile does not cover.
break_action_lock() {
  sed -i.bak 's|jdx/mise-action@[0-9a-f]*|jdx/mise-action@0000000000000000000000000000000000000000|' \
    .github/actions/setup-mise/action.yml
  rm .github/actions/setup-mise/action.yml.bak
}
break_opentofu() { printf 'output "greeting" {\nvalue = "hello"\n}\n' >"$opentofu_dir/main.tf"; }
# Only the role changes, and the playbook that includes it stays as it is.
break_ansible() {
  printf -- '- name: "Say hello"\n  ansible.builtin.no_such_module:\n    msg: "hello"\n' \
    >"$ansible_dir/roles/demo/tasks/main.yml"
}
# A pin that ansible:install never installed. The check needs no network.
break_ansible_collections() {
  printf -- '---\ncollections:\n  - name: "demo.pinned"\n    version: "1.0.0"\n' \
    >"$ansible_dir/requirements.yml"
}
# Without default=undef(), an unset name deploys an empty string.
break_ansible_secrets() {
  printf -- '---\ndemo_password: "{{ lookup(\x27env\x27, \x27DEMO_PASSWORD\x27) }}"\n' \
    >"$ansible_dir/inventory/group_vars/all.yml"
}
break_ansible_template_expression() {
  printf '{{ greeting\n' >"$ansible_dir/roles/demo/templates/config.j2"
}
break_ansible_template_statement() {
  printf '{%% if %%}\n' >"$ansible_dir/roles/demo/templates/config.j2"
}
break_ansible_template_custom() {
  printf "#jinja2:variable_start_string:'[[', variable_end_string:']]'\n[[ greeting\n" \
    >"$ansible_dir/roles/demo/templates/custom.j2"
}

# A package test script must replace bun test, so a failing one fails the task.
expect_test_script() {
  local dir
  dir="$(tr -d '[]",' <<<"$ts_dirs" | awk '{ print $NF }')"
  mise x -- jq '.scripts.test = "exit 7"' "$dir/package.json" >"$dir/package.json.new"
  mv "$dir/package.json.new" "$dir/package.json"
  if mise run test:typescript >/dev/null 2>&1; then
    echo "render: test:typescript did not run the package test script" >&2
    return 1
  fi
  git checkout --quiet -- "$dir/package.json"
}

# CI must reject a uv.lock that no longer matches pyproject.toml. Install fails first.
expect_stale_uv_lock() {
  local log
  sed -i.bak 's/^version = "0.1.0"$/version = "0.2.0"/' pyproject.toml && rm pyproject.toml.bak
  if log="$(CI=true mise run ci:check 2>&1)" || ! grep -q 'needs to be updated' <<<"$log"; then
    echo "$log"
    echo "render: ci:check accepted a stale uv.lock" >&2
    return 1
  fi
  git checkout --quiet -- pyproject.toml
}

# Format skips check-only steps, so a fixer must fail here: arbitre cannot fix the
# key typo. That failure must not stop the other fixers.
expect_format_despite_failure() {
  break_workflow
  printf '{"a":1}\n' >format.json
  git add --all
  if mise run format --all >/dev/null 2>&1; then
    echo "render: format --all passed on a workflow error that arbitre cannot fix" >&2
    return 1
  fi
  if [ "$(cat format.json)" = '{"a":1}' ]; then
    echo "render: a failing fixer stopped format --all" >&2
    return 1
  fi
  git reset --quiet --hard HEAD
}

# Stage one error, expect the pre-commit step to fail on it, then undo it. The staged
# file selects the step, as in a real commit, and --check stops fixers from repairing it.
expect_hook_failure() {
  local feature="$1" step="$2" expected="${3:-}" log
  "break_$feature"
  git add --all
  if log="$(mise x -- hk run pre-commit --check --step "$step" 2>&1)"; then
    echo "$log"
    echo "render: $step passed on a known $feature error" >&2
    return 1
  fi
  # hk also fails when no step has this name, and then no check ran.
  if grep -q '^Error: unknown step' <<<"$log"; then
    echo "$log"
    echo "render: hk has no step $step" >&2
    return 1
  fi
  # With a terminal, ansible-lint wraps rule names in color and hyperlink escapes.
  if [ -n "$expected" ] \
    && ! perl -pe 's/\e\][^\e]*\e\\//g; s/\e\[[0-9;]*m//g' <<<"$log" | grep -qF -- "$expected"; then
    echo "$log"
    echo "render: $step failed without the expected diagnostic: $expected" >&2
    return 1
  fi
  git reset --quiet --hard HEAD
}

# `clean` must run each project clean:<area> task.
expect_clean() {
  printf '\n[tasks."clean:demo"]\nrun = "touch .cleaned"\n' >>mise.toml
  mise run clean >/dev/null
  if [ ! -e .cleaned ]; then
    echo "render: clean did not run clean:demo" >&2
    return 1
  fi
  git checkout --quiet -- mise.toml
  rm .cleaned
}

# Cut two releases with the release task, so a header or format drift fails the render.
changelog_release() {
  local base origin
  # The release task commits and tags, and a CI runner has no git identity.
  export GIT_AUTHOR_NAME=render GIT_AUTHOR_EMAIL=render@example.com
  export GIT_COMMITTER_NAME=render GIT_COMMITTER_EMAIL=render@example.com
  base="$(git rev-parse HEAD)"
  origin="$(mktemp -d)/origin.git"
  git init --quiet --bare --initial-branch=main "$origin"
  git remote add origin "$origin"
  git push --quiet origin main
  mise run release 0.1.0 --no-push
  git -c user.name=render -c user.email=render@example.com commit --quiet --no-verify \
    --allow-empty -m "feat: add a feature with a subject long enough that dprint must wrap the entry"
  mise run release:preview | grep -q '^## \[Unreleased\]'
  git push --quiet origin main
  mise run release 0.2.0 --no-push
  if [ "$(grep -c '^# Changelog' CHANGELOG.md)" -ne 1 ]; then
    echo "render: the second release wrote a second changelog header" >&2
    return 1
  fi
  mise x -- dprint check CHANGELOG.md
  git tag --list 'v0.2.0' --format='%(contents)' | grep -q 'dprint must wrap'
  git tag --delete v0.1.0 v0.2.0 >/dev/null
  git remote remove origin
  git reset --quiet --hard "$base"
}

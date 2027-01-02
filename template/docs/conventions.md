# Conventions

This project uses the [cubert](https://github.com/pawelad/cubert) template. This file
belongs to the template: change it in cubert, not here. Project setup lives in
[setup.md](./setup.md).

More conventions, by topic:

| File                                                             | Covers                                                                       |
| ---------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| [conventions/tools.md](./conventions/tools.md)                   | Tool versions, pins and lockfiles, Python versions, upgrades, required tools |
| [conventions/hooks.md](./conventions/hooks.md)                   | Git hooks, prose rules, skipped paths, formatting                            |
| [conventions/ci.md](./conventions/ci.md)                         | CI, GitHub Actions, Dependabot, audits, changelog and releases               |
| [conventions/infrastructure.md](./conventions/infrastructure.md) | OpenTofu and Ansible options: tasks, state backup, operator credentials      |

## File ownership

| Kind           | Files                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | On `copier update`            |
| -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| Template-owned | `.config/` except `wt.toml`, `.editorconfig`, `.shellcheckrc`, `.dclintrc.yaml`, `.github/actions/setup-mise/`, `.github/workflows/cubert-check.yml`, `.github/workflows/cubert-audit.yml`, `.github/workflows/pr-title.yml`, `.github/workflows/opentofu-state-backup.yml`, `.github/zizmor.yml`, `.github/CODEOWNERS`, `docs/conventions.md`, `docs/conventions/`, `openspec/schemas/`                                                                                   | Takes the template's changes  |
| Merged         | `AGENTS.md`, `README.md`, `docs/README.md`, `.config/wt.toml`, `.gitignore`, `.git-blame-ignore-revs`, `.github/dependabot.yml`, `openspec/config.yaml`                                                                                                                                                                                                                                                                                                                    | Merges your additions         |
| Project-owned  | `mise.toml`, `hk.pkl`, `dprint.json`, `.yamllint`, `biome.json`, `mise-tasks/`, `.github/workflows/ci.yml`, `.github/workflows/audit.yml`, `.worktreeinclude`, `.worktreelinks`, `docs/setup.md`, `LICENSE`, `CONTRIBUTING.md`, `pyproject.toml`, `.python-version`, `cliff.toml`, `CHANGELOG.md`, `<opentofu_dir>/versions.tf`, `<opentofu_dir>/mise.toml`, `<opentofu_dir>/fnox.toml`, `<ansible_dir>/fnox.toml`, `openspec/changes/.gitkeep`, `openspec/specs/.gitkeep` | Created once, then left alone |

Copier treats template-owned and merged files the same way: a 3-way merge of the
template's change and your edit. The kinds differ in how you edit them. A change to a
template-owned file overlaps the template's own lines, so the next update conflicts with
it. Add to a merged file below the shared part, and the merge stays clean.

Each project-owned file layers on its template-owned file, so a project change goes
there:

| Tool     | Template-owned                                    | Project-owned | How the project file layers               |
| -------- | ------------------------------------------------- | ------------- | ----------------------------------------- |
| mise     | `.config/mise/config.toml`, `tasks/`              | `mise.toml`   | mise loads both; `mise.toml` wins         |
| hk       | `.config/hk/cubert.pkl`, `base.pkl`, `frozen.pkl` | `hk.pkl`      | `hk.pkl` amends `cubert.pkl`              |
| dprint   | `.config/dprint.json`                             | `dprint.json` | `dprint.json` extends it; excludes add up |
| Biome    | `.config/biome.json`                              | `biome.json`  | `biome.json` extends it (`typescript`)    |
| yamllint | `.config/yamllint.yaml`                           | `.yamllint`   | `.yamllint` extends it; `ignore` replaces |

What an update does to a missing or removed file:

- A project-owned file that you delete comes back, with the new template's content.
- A template-owned or merged file that you delete stays deleted.
- A file that the new template drops is deleted, even if you edited it.

## Tasks

`mise tasks` lists every task. Names follow `<area>:<verb>`, where the area is the noun
that the task acts on (`kif:deploy`, `opentofu:init`). A wildcard runs every task that
matches it, in parallel: `mise run 'test:*'`. Never run a wildcard over an area with
deploy tasks. `mise run 'kif:*'` runs `kif:deploy` and `kif:provision` together.

Four tasks run a group: `check`, `test`, `audit` and `clean`. A task that one of them
runs takes the verb first, with one area after it: `check:opentofu`, `test:backend`,
`clean:worktree`. Every other task keeps `<area>:<verb>`. A deeper name, such as
`check:tools:sync`, is not run.

The shared tasks are file tasks in `.config/mise/tasks/`. mise names each one from its
path, so `check/repo` is `check:repo`:

| Task                 | Does                                                                     |
| -------------------- | ------------------------------------------------------------------------ |
| `setup`              | Adds and pins tools, installs them and the git hooks, runs `install`     |
| `install`            | Nothing. The project replaces it with its dependency installs            |
| `check`              | Runs every `check:*` task                                                |
| `check:repo`         | Runs hk on every file, plus the repository guards                        |
| `check:opentofu`     | OpenTofu option: runs `tofu validate`, with no backend or credentials    |
| `opentofu:lock`      | OpenTofu option: locks the providers for macOS and Linux (`--upgrade`)   |
| `opentofu:init`      | OpenTofu option: initializes the providers and the state backend         |
| `opentofu:plan`      | OpenTofu option: shows the plan. Extra flags, such as `-out`, go to tofu |
| `opentofu:apply`     | OpenTofu option: applies a saved plan or the current configuration       |
| `ci:check`           | Runs `install`, `check`, then `test`: the CI check job                   |
| `audit`              | Runs every `audit:*` task. Needs the network, so `check` skips it        |
| `audit:actions`      | Runs zizmor's online audits, such as actions with known vulnerabilities  |
| `audit:actions-lock` | Checks that GitHub would run each commit in `actions.lock`               |
| `audit:deps`         | Scans dependency and tool locks for known vulnerabilities                |
| `audit:links`        | Checks every link in the Markdown files, URLs included                   |
| `test`               | Runs every `test:*` task. Rejects file paths                             |
| `test:python`        | Python option: runs `uv run pytest` on the given files, or all tests     |
| `test:typescript`    | TypeScript option: runs each directory's test script, or `bun test`      |
| `typescript:install` | TypeScript option: runs `bun install` in each directory                  |
| `ansible:install`    | Ansible option: installs exactly the pinned collections                  |
| `ansible:playbook`   | Ansible option: runs a playbook, in `fnox exec` with `fnox.toml`         |
| `secrets:set`        | Proton Pass: writes a value from stdin, and adds its `fnox.toml` entry   |
| `release`            | Changelog option: changelog, commit and tag, then push after you confirm |
| `release:preview`    | Changelog option: prints the entries since the last release tag          |
| `format`             | Runs the hk fixers on changed and untracked files (`--all` for all)      |
| `clean`              | Runs every `clean:*` task, `clean:worktree` among them                   |
| `clean:worktree`     | Empties the worktrunk trash                                              |
| `upgrade`            | Bumps the tools in `mise.toml`, and the files that copy their versions   |
| `hooks:install`      | Installs the hk hooks and the `post-checkout` worktree hook              |
| `template:update`    | Updates the template-owned and merged files from cubert                  |
| `template:check`     | Fails if a newer cubert version exists                                   |
| `worktree:setup`     | Sets up a new worktree once (see [Worktrees](#worktrees))                |

### Adding a check or a test suite

- **A check**: add a `check:<area>` task. `check` runs it with no other change.
  `clean:<area>` and `audit:<area>` tasks work the same way.
- **A test suite**: add a `test:<area>` task. `test` runs it, and so does CI. Let it
  take test file paths (`#USAGE arg "[files]..."`), so a run can cover only the touched
  files.

`test` runs the suites in parallel. A suite that starts a stack, such as Docker E2E
tests, can then starve for CPU. Let it wait for the others with
`wait_for = ["test:backend", "test:frontend"]` under `[tasks."test:e2e"]`. mise then
starts it after them, in `test` and in `ci:check`. The other suites still run in
parallel.

### Project tasks

- A short task is a TOML task in `mise.toml`.
- A task with logic, or with more than one line, is a file task in `mise-tasks/`. hk
  then runs shellcheck and shfmt on it. Header lines declare its metadata:
  `#MISE description="..."` and `#USAGE arg "<name>"`.
- File tasks run in the project root, from any directory.
- mise sets a `usage_*` variable for each `#USAGE` arg and flag. A list arg holds
  shell-quoted words, such as `'a\(b\)'`. A file task reads a list from `"$@"`, which
  also holds the flags. A TOML task gets no `$@`. It sets the list as its arguments with
  `eval`, which is safe because mise quotes each word:

  ```toml
  [tasks."test:scripts"]
  usage = 'arg "[files]..." help="Test files (default: scripts/)"'
  run = '''
  eval "set -- ${usage_files:-scripts/}"
  pytest "$@"
  '''
  ```

### Overriding a shared task

A TOML task in `mise.toml` merges with the file task of the same name. Each field that
the TOML task sets wins, and the rest come from the file. Give an override its own
`run`: an override with only `depends` still runs the shared body after them. Replace
`install` this way, or `setup` if the project needs more steps.

A file task does not override a shared task: mise runs the one in `.config/mise/tasks/`.
The `task-names` hk step fails on that clash, and on two files in one directory that
share a name, such as `deploy.sh` and `deploy.py`.

mise runs only one `postinstall` hook, and the hook in `.config/mise/config.toml` wins.
Put project install steps in the `install` task.

### Scripts

Pick the lightest tier that fits:

1. **Bash**: a short sequence of CLI calls with no data processing.
2. **Standalone Python** (`uv run --script`, PEP 723 inline dependencies): parsing, API
   calls or real branching.

Repo scripts and hk checks parse their arguments with `argparse`, which needs no
install. A script whose inline block already lists packages can use Cyclopts. A Python
package that ships a CLI always uses Cyclopts. Agents read its
[llms.txt](https://cyclopts.readthedocs.io/en/latest/llms.txt) first.

With the `python` option, the `mypy` hk step checks each PEP 723 script in its own uv
environment, which holds only the inline dependencies. An import that the block misses
then fails the check, as it would for the person who runs the script. mypy checks the
script for the oldest Python that its `requires-python` allows, or mypy's own oldest
target when that is newer (3.10 for mypy 2.x). The project's `[tool.mypy]` settings
still apply.

- The inline block holds only the libraries that the script imports at runtime. Tools
  such as pytest and mypy come from the project's dev group.
- The one exception is stub packages, such as `types-requests`. The mypy step finds
  stubs only in the script's environment, so add them to the inline block.
- Test a script the way its users run it: `uv run <script>` in a subprocess.
- The first check of a script needs the network to install its dependencies.
- For the project's 7-day cooldown, add `exclude-newer = "7 days"` under `[tool.uv]` in
  the block.
- To pin what users install, run `uv lock --script <script>` and commit `<script>.lock`.
  `uv run` then installs from it, and `audit:deps` scans it. The check fails while the
  lock is stale.
- ruff formats for the project's `requires-python`. For a script that allows an older
  Python, add it to `per-file-target-version` under `[tool.ruff]`, such as
  `"skills/**/scripts/*.py" = "py311"`. Otherwise mypy rejects ruff's newer syntax.
- A plain file that matches `per-file-target-version` is checked for that Python. Use it
  for a file that a host runs on an older system Python. A script's `requires-python`
  still decides its own check.
- mypy checks the plain files for one Python in one call. Files that share a module
  name, such as `lib/shared.py` and a copy in a script's folder, go to separate calls.

`scripts/` holds only code that is not a task: check scripts that hk calls with
`{{files}}`, modules with tests, and git hook shims.

### Python tasks

The `python` option adds `test:python`, which runs `uv run pytest`:

- A full run uses pytest-xdist (`-n auto`) when the dev group has it. A run with test
  files runs in one process.
- pytest's exit code 5 (no tests collected) is a pass, so a fresh project passes
  `mise run test`.
- A project without pytest in its dev group skips with a message. Add it with
  `uv add --dev pytest`.

### TypeScript tasks

The `typescript` option asks for `typescript_dirs`: the directories that hold a
`package.json`, `["."]` by default. A monorepo lists each one, such as `apps/web`.
`typescript:install`, `test:typescript` and Dependabot use that list. The tasks skip a
directory without `package.json`.

Bun installs the packages. `test:typescript` runs the `test` script of a `package.json`
that has one, such as Jest or Vitest. Otherwise it runs `bun test`, which passes when a
full run finds no tests.

- Given file paths, it runs only the packages that hold them. A package directory runs
  the whole package.
- Write each path literally, from the repository root, also one such as
  `app/(protected)/a.test.tsx`.
- A test file that imports `bun:test` needs `bun add --dev @types/bun` for `tsc`.

## Agent skills

Each person picks the agents that get skills, so no task installs them. The agent dirs
are gitignored. With the OpenSpec option, install its skills once in each clone, and
update them after an OpenSpec bump:

```console
$ openspec init --tools claude,pi,antigravity
$ openspec update
```

A new worktree links the agent dirs from the primary checkout, so it needs neither step.
`openspec init` writes skills from the pinned CLI. `skillsScope: "project"` in
`openspec/config.yaml` keeps them in the clone, where OpenSpec 2.1 and later would
install them globally. Before you add another skill installer, check what it installs:
some fetch the latest skills, not the version that `mise.toml` pins.

In a repository that publishes skills, `npx skills add ./ --list` also lists the skills
in the agent dirs, such as OpenSpec's. A clone has no agent dirs, so
`npx skills add <owner>/<repo>` offers only the published skills. To test locally, point
the CLI at the skills dir: `npx skills add ./skills`. A `skills.sh.json` cannot help:
its `paths` add to the standard locations and do not replace them (skills 1.9.0).

## Worktrees

Every way to create a worktree runs `mise run worktree:setup`:

- `wt switch --create` runs it from the `[pre-start]` hook in `.config/wt.toml`. That
  file is merged, so a project adds its commit guidance at the end of `template-append`.
  Worktrunk reads that guidance from no other file.
- Plain `git worktree add`, and agent tools that use it (Superset, Jean, herdr, Orca),
  fire the `post-checkout` hook, which runs it.

`worktree:setup` exits in the primary checkout. In a new worktree it:

1. Links `tmp/` and the agent dirs (`.claude`, `.codex`, ...) to the primary checkout,
   so agent output outlives the worktree.
2. Links each path in `.worktreelinks` to the primary checkout. Use it for operator
   credentials, which are the same on every branch (`<opentofu_dir>/.env` with
   `secrets_provider: none`, and `<ansible_dir>/.vault_pass` without Proton Pass). A
   path with a trailing `/` is a directory that setup creates in the primary checkout
   first, such as `openspec/changes/`.
3. Copies the gitignored files listed in `.worktreeinclude` (default `/.env`). List a
   nested file by its path: an unanchored `.env` also copies each nested `.env`.
4. Runs `mise run install`.
5. Writes the marker `cubert-worktree-setup-done` in the worktree's git dir.

Notes:

- The marker makes setup run once. The `post-checkout` all-zero ref does not work: Orca
  pre-warms detached worktrees and finalizes them later with a plain `git checkout`.
- The hook is a script in the hooks dir, not a config-based hook. GUI apps on macOS run
  Apple Git, which has no config-based hooks.
- An existing project hook stays in place. `hooks:install` writes `post-checkout.cubert`
  and prints the delegation command to add. `check:repo` accepts that command, with
  optional `exec`, when the delegated copy is executable and current. A hook that only
  ran worktree setup, such as one from before cubert, goes with
  `mise run hooks:install --replace`. It moves the old hook to `post-checkout.bak`, and
  stops when that backup already exists.
- A real directory blocks its link. Move its contents to the primary checkout, then run
  `mise run worktree:setup --force`.

### Untracked OpenSpec changes

With `openspec_changes_tracked: false`, git ignores `openspec/changes`. The changes stay
in the primary checkout, and `worktree:setup` links the directory into each worktree. CI
validates no change. A project that changes the answer to `false` later does two steps
by hand:

- It adds `openspec/changes/` to `.worktreelinks`, which is project-owned.
- It runs `git rm -r --cached --ignore-unmatch openspec/changes`. Git keeps tracking a
  file after an ignore rule matches it.

## Template updates

`mise run template:update` runs `copier update` from the latest cubert tag. It needs a
clean tree and keeps your earlier answers. `-d <question>=<answer>` changes an answer,
and you can repeat it.

1. Run `mise run template:update`. On a conflict, it stops and lists the files.
2. Resolve the conflicts.
3. Run `mise run setup`, because the update can change tools, hooks and action refs.
4. Run `mise run check`.
5. Remove each workaround that cubert now covers. The task lists every `cubert-gap:`
   comment, which marks a project workaround for something that cubert lacks.
6. Commit the result as one commit.

Run Copier only through this task. Copier commits in temporary repos, and global hk
hooks there drop `mise.lock` from the update. The task runs Copier with `HK=0`.

### Changing an option

An update never edits a project-owned file. After `-d <question>=<answer>`, edit these
by hand, then run `mise run setup`:

| Change                            | Edit                                                                         |
| --------------------------------- | ---------------------------------------------------------------------------- |
| `docker`                          | Add `.config/dprint-docker.json` to `extends` in `dprint.json`               |
| `python`, `typescript`, `ansible` | Add the dependency command to `[tasks.install]` in `mise.toml`               |
| `opentofu`, `ansible`             | Add `<opentofu_dir>/.env` or `<ansible_dir>/.vault_pass` to `.worktreelinks` |
| `opentofu_dir`, `ansible_dir`     | Move the directory with `git mv` first, in a commit of its own               |

To turn an option off, remove the same entries. Remove its tools from `mise.toml` too,
and delete its project-owned files, such as `cliff.toml` or `.python-version`. For
`secrets_provider`, see
[Operator credentials](./conventions/infrastructure.md#operator-credentials).

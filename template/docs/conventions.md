# Conventions

This project uses the [cubert](https://github.com/pawelad/cubert) template. This file
belongs to the template: change it in cubert, not here. Project setup lives in
[setup.md](./setup.md).

## File ownership

| Kind           | Files                                                                                                                                                                                                                                                                                                                                                                                                                                                                      | On `copier update`            |
| -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| Template-owned | `.config/` except `wt.toml`, `.editorconfig`, `.shellcheckrc`, `.dclintrc.yaml`, `.github/actions/setup-mise/`, `.github/workflows/cubert-check.yml`, `.github/workflows/cubert-audit.yml`, `.github/workflows/pr-title.yml`, `.github/workflows/opentofu-state-backup.yml`, `.github/zizmor.yml`, `.github/CODEOWNERS`, `docs/conventions.md`, `openspec/schemas/`                                                                                                        | Takes the template's changes  |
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

## Tools

mise is the source of truth for tool versions, on every machine and in CI. CI installs
tools with `mise install`, not with setup actions. `min_version` in
`.config/mise/config.toml` pins mise itself: CI installs exactly that release, and an
older local mise stops.

To add a tool, add `<tool> = "latest"` to `[tools]` in `mise.toml` and run
`mise run setup`, which pins it. `mise use --pin <tool>` can pick an installed release
that `minimum_release_age` (7 days) hides, then fail to lock it.

### Where a Python tool goes

| Tool                                                                      | Goes in                                  |
| ------------------------------------------------------------------------- | ---------------------------------------- |
| A Python CLI that does not touch the project's code: yamllint, copier     | mise, as a `pypi:` tool                  |
| A tool that only reads code: ruff                                         | mise                                     |
| A tool that imports the code or loads plugins: pytest, pytest-xdist, mypy | The uv `dev` group, which `uv.lock` pins |

- Do not run `uvx` or `pipx` directly.
- The `dev` group also applies in a repo that is not a package (`package = false` under
  `[tool.uv]`, or no `[build-system]`).
- mypy is the only type checker. ty is not offered: it is pre-1.0, and its 0.0.x
  releases make breaking changes. Recheck at ty 1.0. Pyrefly 1.0 is the other candidate.
- A project with `npm:` tools pins `node` in `mise.toml` too.
- The `typescript` option seeds `bun`, `biome` and `npm:typescript` (the `tsc`
  compiler). The project does not list `typescript` in `package.json`.

### Pins and lockfiles

- A new project's `mise.toml` seeds `latest` (`lts` for Node). The first
  `mise run setup` pins each one to the newest release that `minimum_release_age`
  allows. cubert holds no tool versions except the two Python lines, hk and fnox. The hk
  seed is the release that `.config/hk/base.pkl` imports. The fnox seed is a release
  whose signature mise accepts.
- Each pin is an exact version, such as `24.22.2`, not a prefix or a template. The
  `pins` check compares it with `mise.lock`. When a file such as `VERSION` must hold the
  same version, keep the two in sync with a `check:<area>` task.
- Commit `.mise/locks/` with `mise.lock`. It holds the npm and Python dependency graphs,
  which the `lockfile` check verifies with their digests. `check:repo` also verifies
  them after edits that change only a graph.
- Docker option: pin an image of a mise tool with `ARG <TOOL>_VERSION=<pin>`, and read
  it in `FROM`, such as `FROM node:${NODE_VERSION}-slim`. The tool name is uppercase,
  with `-` as `_`. Dependabot cannot bump these tags, so `mise run upgrade` rewrites
  them, and the `docker-pins` check compares them with `mise.toml`. Write other images,
  such as `redis:8.10`, literally, so Dependabot bumps them.

### Python versions

A project has two Pythons that move independently: the application's, and a private one
for the Python CLI tools.

- **The application's Python** is the `python` pin in `mise.toml`. uv reads
  `.python-version`, so `mise run setup` and `mise run upgrade` copy the pin to each
  tracked one. The `python-version` check fails when a copy differs.
  - The pin is exact, such as `3.14.11`. With a line such as `3.14`, uv prefers its own
    managed Python over mise's, and keeps a `.venv` from an older patch. With no exact
    pin, the check skips the copy.
  - The nearest `mise.toml` that sets `python` governs a copy, so a subproject can pin
    its own.
  - The Python option requires `python`, and seeds the line `3.14`. `setup` pins it to
    the newest allowed patch. When only the root `.python-version` names a Python,
    `setup` pins the newest patch on that line instead.
  - The check covers every project, so a monorepo without the option adds `python` to
    `mise.toml` itself.
- **The private Python** is the 3.14 runtime that Python CLI tools select through their
  `python` option. mise installs it before the tools and limits their graphs to that
  line. cubert holds this line, because CLI wheels lag a new one. A cubert release moves
  it in `.config/mise/required-tools`, and `setup` then updates each tool's option.

Outside mise, such as on a server, uv still reads the `.python-version` in a script's
checkout. uv fails when it is too old to know that Python:

- Run a standalone script with `uv run --no-config <script>`, so its own
  `requires-python` applies.
- For a script that runs by its shebang, set `UV_NO_CONFIG=1`.
- For `uv sync`, keep that machine's uv as new as the pin.

### GitHub Actions

- A workflow names each action by its full tag, such as
  `uses: "actions/checkout@v7.0.1"`. A tag can move, so `.github/workflows/actions.lock`
  holds the commit that GitHub runs. Commit it. Copier never writes it, because its
  entries depend on the project's own workflows.
- `gh-actions-lock` writes the lockfile, and rewrites a SHA pin in a workflow to its
  tag. `mise run setup` runs it when the lockfile is missing or stale. Run it yourself
  after you change an action ref by hand, a template update changes one, or Dependabot
  bumps a composite action of your own. Then review the diff. For an action in a
  workflow, Dependabot updates the tag and the lockfile together.
- The `actions-lock` hk step checks the lockfile's coverage offline, and
  `audit:actions-lock` checks each locked commit online.
- A composite action (`action.yml`) and a reusable workflow call from another repository
  cannot use the lockfile. Pin them to a commit SHA, with the version in a comment:
  `uses: "actions/cache@<sha>" # v6.1.0`. Dependabot updates both. A workflow that uses
  the same action by tag, as `cubert-check.yml` does, then has two lockfile entries for
  it. Both hold the same commit.
- An action or reusable workflow in the same repository uses `$/`, such as
  `uses: "$/.github/actions/setup-mise"`. Unlike `./`, it always loads the running
  commit, never a file that an earlier step wrote.
- zizmor enforces the pins, and accepts a tag that the lockfile covers. It also audits
  workflows for injection and credential leaks. arbitre checks workflow syntax, with its
  `correctness` profile, so the two tools never report the same finding.

### GitHub API limits

mise calls the GitHub API to resolve and lock tools, and GitHub limits calls without a
token. With `gh` logged in, run this once per machine. mise ignores the setting in a
project's config:

```console
$ mise settings set github.credential_command "gh auth token"
```

`audit:actions`, `audit:actions-lock`, `audit:links` and gh-actions-lock in `setup` use
the `gh` token too.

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
| `audit:deps`         | Scans `uv.lock`, `bun.lock` and script locks for known vulnerabilities   |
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
`[tasks."test:e2e"] wait_for = ["test:backend", "test:frontend"]`. mise then starts it
after them, in `test` and in `ci:check`. The other suites still run in parallel.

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

### OpenTofu tasks

The `opentofu` option adds `check:opentofu` and the `opentofu:` tasks. Each `opentofu:`
task also answers to `tofu:`, the CLI's name, such as `tofu:init`.

`opentofu:init`, `opentofu:plan` and `opentofu:apply` run from any directory. They load
`<opentofu_dir>/mise.toml`, and read the credentials as
[Operator credentials](#operator-credentials) describes. The root `mise.toml` never
loads the credentials, so other tasks and hooks do not see them. Extra arguments go to
`tofu`, and paths are relative to the OpenTofu directory. Name a saved plan
`*.tofuplan`, which `.gitignore` covers:

```console
$ mise run tofu:plan -out=reviewed.tofuplan
$ mise run tofu:apply reviewed.tofuplan
```

**Init.** Run `mise run opentofu:init` once per checkout before a plan or apply. `setup`
and worktree setup never run it, because it contacts the state backend and needs the
operator's login. With `secrets_provider: proton-pass`, a `[post-start]` hook in
`.config/wt.toml` runs it in a new worktree, when `pass-cli info` finds a session. It
never waits on a login prompt. Put a project's own `post-start` hooks in that table,
because a second `[post-start]` header is a TOML error.

**Validation.** `check:opentofu` runs during `check` and in CI, and the OpenTofu hook
checks only formatting. Keep a project hook if validation must also run before commits
or pushes. `check:opentofu` needs no credentials: it uses `init -backend=false` in its
own data directory, and leaves the real `.terraform` alone. `OPENTOFU_VALIDATE_DATA_DIR`
names that directory, `.terraform-validate` in `<opentofu_dir>`. A project test that
reuses its providers sets `TF_DATA_DIR` from that variable.

**Provider locks.** `check:opentofu` never changes `.terraform.lock.hcl`, and fails when
it lacks a provider. `mise run opentofu:lock` adds the hashes for macOS and Linux, with
no backend login. After a version constraint change, add `--upgrade`. `tofu init` would
lock only the local platform, and CI would change the file.

**Provider cache.** `.config/mise/config.toml` sets `TF_PLUGIN_CACHE_DIR`, so each
worktree reuses the providers that another one downloaded. The tasks create that
directory. A project that replaces `opentofu:init` must create it too.

`mise trust --all` trusts `<opentofu_dir>/mise.toml`, so a run with no terminal, such as
an agent's, prints no trust warning.

### OpenTofu state backup

The `opentofu_state_backup` option keeps an offsite copy of the encrypted state. The
state lives in the R2 bucket `opentofu_state_bucket`, as `terraform.tfstate`. The
`opentofu-state-backup.yml` workflow copies it to the B2 bucket `<bucket>-backups`. It
runs on Mondays at 04:00 UTC, and `opentofu:apply` dispatches it after a state change.
The workflow reads ciphertext only and never gets the state passphrase. It refuses to
copy a state that is not encrypted.

With this option, `opentofu:apply` runs these steps:

1. Reads the ETag of the raw state object, without decrypting it.
2. Saves the encrypted state to `tmp/opentofu-state/`. It stops if the state is not
   encrypted, because the backup would then leak it.
3. Runs `tofu apply` with your arguments, such as a saved plan.
4. Dispatches the workflow with `gh` when the ETag changed. A failed dispatch only
   warns, because the apply succeeded. The weekly run copies the state too.

The task reads the state credentials from `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`
and `AWS_ENDPOINT_URL_S3`, as the S3 backend does. The seeded `fnox.toml` lists them.
With Proton Pass, they are fields of the `Cloudflare` item: `state_access_key_id`,
`state_secret_access_key` and `state_endpoint_url`. The dispatch needs a `gh` login.

The project's OpenTofu code creates the rest, because providers and accounts differ:

- The B2 bucket `<bucket>-backups`, with a compliance file lock. A key for it without
  `deleteFiles`, so the workflow can hide versions but never purge them.
- A Cloudflare token with read access to the state bucket only.
- A Healthchecks.io check with the schedule `0 4 * * 1` in UTC, and a grace period.
- The `infrastructure` GitHub Actions environment, limited to `main`, with these
  secrets: `HEALTHCHECKS_PING_URL`, `RCLONE_CONFIG_B2_ACCOUNT`, `RCLONE_CONFIG_B2_KEY`,
  `RCLONE_CONFIG_R2_ACCESS_KEY_ID`, `RCLONE_CONFIG_R2_SECRET_ACCESS_KEY` and
  `RCLONE_CONFIG_R2_ENDPOINT`.

GitHub disables scheduled workflows in a public repository after 60 days without
activity. The Healthchecks.io check then reports the missed run. Enable the workflow
again with `gh workflow enable opentofu-state-backup.yml`.

### Ansible tasks

**Layout.** The hooks check `playbooks/`, `roles/` and `collections/` under
`<ansible_dir>`. Put playbooks in `<ansible_dir>/playbooks/`: the hooks skip a
`site.yml` at the root. The syntax check finds nested playbooks, but not in directories
named `tasks`, `handlers`, `vars`, `group_vars`, `host_vars`, `roles`, `templates` or
`files`. Those hold fragments, variables and assets.

**Linting.**

- The `yamllint` hook checks Ansible YAML with the project's `.yamllint`, so the
  `ansible-lint` hook skips its own `yaml` rule. Do not pass `--yamllint-file`: yamllint
  resolves `extends` from the working directory, and ansible-lint runs in
  `<ansible_dir>`.
- ansible-lint runs with `--offline`, so it lints against the collections that
  `ansible:install` installed and never downloads them.
- ansible-lint imports its own copy of ansible-core. `setup` and `upgrade` pin that copy
  to the `pypi:ansible-core` version, through the `with` option of `pypi:ansible-lint`
  in `mise.toml`. Lint then checks against the core that deploys use. The
  `required-tools` hook fails when the two drift.
- The `ansible-template` hook parses changed `.j2` files with a custom ansible-lint
  rule. It follows Ansible's configured extensions and `#jinja2:` delimiter overrides.
  It does not render values or resolve filters, so a pass does not prove that a
  deployment will succeed.

**Collections.** `ansible:install` installs exactly the collections that
`<ansible_dir>/requirements.yml` pins, into `<ansible_dir>/collections`. `ansible.cfg`
needs `collections_path = ./collections` under `[defaults]`.

- Pin an exact version of each collection, such as `version: "1.2.3"`, and of each
  dependency.
- The task skips the download when the installed set matches. The `ansible-collections`
  hook fails when it does not.
- It tries Galaxy twice. Then it clones each collection from
  `github.com/ansible-collections`, at the tag that equals the pin. A collection that
  GitHub does not host there still fails in a Galaxy outage.
- A failed download keeps the old set, because the task installs into a staging
  directory first.
- It removes a collection that is no longer pinned, and every installed one when
  `requirements.yml` is gone. A collection with no `MANIFEST.json`, such as one in git,
  stays.

**Playbooks.** `mise run ansible:playbook <playbook>` runs `ansible-playbook` in
`<ansible_dir>`, with any extra flags. It checks the installed collections first. With
`<ansible_dir>/fnox.toml`, it runs in `fnox exec`, as
[Operator credentials](#operator-credentials) describes. A project deploy task calls it,
such as `mise run ansible:playbook playbooks/site.yml --limit web`.

**Local runs.** The private CLI Python puts a `python3.14` mise shim on `PATH` that
refuses to run when the project pins another Python. Ansible's interpreter discovery
picks it for local runs, such as `ansible localhost -c local` in CI. Point local tasks
at Ansible's own Python on the command line, or on `localhost` in inventory. Quote the
value: it holds spaces.

```console
$ ansible localhost -c local \
    -e 'ansible_python_interpreter={{ ansible_playbook_python }}' -m ping
```

```yaml
all:
  hosts:
    localhost:
      ansible_connection: local
      ansible_python_interpreter: "{{ ansible_playbook_python }}"
```

### Operator credentials

The `secrets_provider` answer sets where the operator credentials for OpenTofu and
Ansible live:

| Answer        | Store                                         | Loaded by                     |
| ------------- | --------------------------------------------- | ----------------------------- |
| `proton-pass` | The Proton Pass vault `secrets_vault`         | `fnox exec`, from `fnox.toml` |
| `age`         | Ciphertext in `fnox.toml`, for the age key    | `fnox exec`, from `fnox.toml` |
| `none`        | A gitignored `.env` in the OpenTofu directory | `_.file` in its `mise.toml`   |

With fnox, `<opentofu_dir>/fnox.toml` lists every value that the tasks need, with a
description. `fnox list` shows them. No `.env.example` exists. The file sets:

- `if_missing = "error"`: a missing value stops the task and names it.
- `env = "exec"`: `fnox activate` never exports the values into a shell.
- `redact_exec = true`: piped output shows `[REDACTED]` for each value, so an agent that
  reads a plan does not see it. A terminal shows the output unchanged. A value that is
  not a secret, such as a URL or an account ID, sets `sensitive = false`. A plan diff on
  it then shows the change.
- `[daemon]`: a per-user daemon caches the values for one idle hour. Run
  `fnox daemon clear` after you rotate a value.

When `<opentofu_dir>/fnox.toml` exists, the tasks wrap only the commands that need
credentials in `fnox exec --`, never a whole script. mise `[env]` never loads them. A
command whose output is saved or compared passes `--no-redact`, because a mask would
change it. `tofu` runs with `-input=false`, so a variable without a value fails with its
name and does not wait on a prompt.

With `proton-pass` and the Ansible option, `<ansible_dir>/fnox.toml` lists the secrets
that the inventory reads, with the same settings. `ansible:playbook` runs in `fnox exec`
when that file exists. The inventory reads each value as
`lookup('ansible.builtin.env', '<NAME>', default=undef())`. Without `default=undef()`,
an unset name deploys an empty string. The `ansible-secrets` hook checks the inventory
that `ansible.cfg` names. It rejects any other `env` lookup, and a name with no
`fnox.toml` entry. Without `<ansible_dir>/fnox.toml`, it checks nothing.

#### Proton Pass

Proton Pass holds one vault per project, and one custom item per service. A field name
is the variable name without `TF_VAR_` and without the service prefix:
`TF_VAR_cloudflare_api_token` is the `api_token` field of the `Cloudflare` item. Secrets
use hidden fields. Other values, such as an account ID, use text fields. OpenTofu's own
values, such as the state passphrase, go in the `OpenTofu` item. OpenTofu and Ansible
share an item when both read a value. Log in once per machine with `pass-cli login`.

Write a Proton Pass value with `mise run secrets:set <NAME> <Item/field>`. It reads the
value from stdin, or from a hidden prompt in a terminal. pass-cli writes the field, and
a new name gets its `fnox.toml` entry, which needs `--description`. `--text` stores a
value that is not a secret in a text field, with `sensitive = false`. With both options,
`--for opentofu` or `--for ansible` picks the file for a new name. A new item reads the
value from stdin. pass-cli has no stdin form to change an existing item, so the value is
on its command line for a moment.

Never run `fnox set` with `proton-pass`. It reports success, but stores the value in
`fnox.toml` in plaintext, and `fnox set --dry-run` prints it.

#### age

The `age` answer needs the OpenTofu option. With it, `fnox set <NAME>` encrypts a value
into `fnox.toml` for the `secrets_age_recipient` key. Decryption reads the identity in
`~/.config/fnox/age.txt`. To give another operator access, add their public key to
`recipients`, then run `fnox reencrypt`.

#### Installing and switching

mise installs fnox and, for Proton Pass, `pass-cli`. `required-tools` requires fnox
1.50.0 or later, because 1.48.0 fails to launch on macOS 15. Commit the `mise.lock`
entries that `mise run setup` writes for both.

The tasks have one body for every answer, so a project can switch later. The update
brings the tools, rules and worktree hook:

```console
$ mise run template:update -d secrets_provider=proton-pass -d secrets_vault=<vault>
```

`<opentofu_dir>/mise.toml` and both `fnox.toml` files are project-owned, so create, edit
or delete them by hand.

### Changelog and releases

The `changelog` option adds git-cliff, `cliff.toml`, `CHANGELOG.md`, `release` and
`release:preview`.

`release X.Y.Z` runs from a clean `main` that matches `origin/main`. It needs `gh` with
a login and a passing CI run on that commit. It asks before it pushes. `--no-push` skips
the login, the CI check, the push and the GitHub Release, and keeps the commit and tag
local. The seeded `ci.yml` skips a push that changes only `CHANGELOG.md`, such as the
release commit: its parent already passed CI.

A project adds release steps with two optional tasks in `mise.toml`. Each task declares
its argument, and reads it from the matching `usage_` variable:

- `release:bump` (`arg "<version>"`, `$usage_version`) runs before the changelog, with
  the version without the `v`. It edits the version files. The release commit takes
  every tracked file that it changed. An untracked file stops the release.
- `release:publish` (`arg "<tag>"`, `$usage_tag`) runs after the push, with the tag,
  such as `v1.2.0`. It replaces the GitHub Release that `release` creates by default.
  Define it when a tag workflow deploys and publishes, and point it at that run.

**Entries.** Each section lists the commits since the previous tag. The first one reads
"Initial release." An entry links its pull request when the subject ends in `(#N)`, as a
GitHub squash merge writes it. Otherwise it links the commit. `cliff.toml` holds the
repository URL from the `github_owner` and `project_name` answers.

**Areas.** `areas` in `cliff.toml` lists the scopes that users see, such as `map` or
`spots`, in display order. Each changelog group then lists its entries by area, and the
rest under Other. An entry such as `ci:CI` sets the heading. A plain entry capitalizes
its scope. An empty list, the default, checks nothing. With areas:

- The `changelog-scope` commit hook and the PR title job reject a `feat`, `fix`, `perf`
  or breaking commit without an area scope or a tooling scope. The tooling scopes are
  the ones that the `commit_parsers` skip. A breaking commit has a `!` or a
  `BREAKING CHANGE:` footer, of any type.
- `template-append` in `.config/wt.toml` must name each area, or Worktrunk's LLM guesses
  the scope. The `commit-prompt-areas` hk step prints the line to add.

**Header.** Keep the `cliff.toml` header as dprint wraps it. `--prepend` keeps one
header only when the file starts with the exact header text. git-cliff pipes its output
through dprint, so the changelog keeps the 88-column limit.

## Git hooks

hk runs the git hooks (`pre-commit`, `pre-push`, `commit-msg`). The shared steps are in
`.config/hk/base.pkl` (every project) and `.config/hk/cubert.pkl` (the steps for the
enabled features). `hk.pkl` amends `cubert.pkl`, so project changes go there.

### Changing the steps

- Change a shared step:
  `steps { ["typos"] { exclude = super.exclude + List("gen/**") } }`. `super` keeps the
  shared excludes.
- Turn a shared step off: `skip_steps = List("file-length")`.
- Add a step: `steps { ["name"] = new Step { ... } }`. A new step with the name of a
  shared step replaces that step whole, with no warning. Pick a name of your own.
- Import the hk builtins under a name of your own:
  `import "package://.../Builtins.pkl" as hkb`. hk's evaluator cannot resolve a second
  import named `Builtins`, and `base.pkl` already has one. Use the hk version that
  `base.pkl` imports. Any other one fails with
  `` Expected value of type `Step | Group` ``, so bump yours after an update that raises
  the `hk` minimum.
- Run a command before a shared step with a step of your own and `depends`. Expo route
  types, for example, must exist before `tsc`:

  ```pkl
  steps {
    ["expo-types"] = new Step {
      glob = List(
        "apps/frontend/**/*.ts", "apps/frontend/**/*.tsx",
        "apps/frontend/**/*.mts", "apps/frontend/**/*.cts",
        "apps/frontend/**/tsconfig*.json"
      )
      check = "cd apps/frontend && bun x expo customize tsconfig.json >/dev/null"
    }
    ["tsc"] { depends = "expo-types" }
  }
  ```

  `mise run format` skips both, because neither has a `fix` command. hk still runs a
  step whose dependency was skipped. A step that writes files for a fixer, such as
  `biome`, needs `fix = check`, so format runs it first:

  ```pkl
  steps {
    ["api-types"] = new Step {
      glob = List("apps/backend/openapi.json")
      check = "cd apps/frontend && bun x openapi-typescript ../backend/openapi.json -o src/api/types.ts"
      fix = check
    }
    ["biome"] { depends = "api-types" }
  }
  ```
- Give each linter one owner in `mise run check`. When a `check:<area>` task runs a
  linter, such as an app's `check:backend` running ruff, or a step calls that task, keep
  the step out of the `check` hook. `check:repo` then skips it, and the git hooks still
  run it on changed files:

  ```pkl
  hooks {
    ["check"] {
      steps {
        ["vector"] = (module.steps["vector"]) { condition = "false" }
      }
    }
  }
  ```

To check a change, ask hk for its plan on a file. `pkl eval` can differ from hk's
evaluator, so it does not prove the change:

- `hk run <hook> --plan --json <file>` lists each step as `included` or `skipped`.
- `hk run <hook> --why <step> <file>` prints why hk includes or skips one step.

### Prose rules

The prose rules are American English, no em dashes, no emojis and no smart quotes. What
they check depends on the file:

| File               | Checked                                               |
| ------------------ | ----------------------------------------------------- |
| Markdown and text  | The whole file                                        |
| Code and config    | Comment lines only. A string can name an external API |
| Data, such as JSON | Nothing                                               |

To keep one line as written, end it with a `spellchecker:disable-line` comment, such as
`<!-- spellchecker:disable-line -->` in Markdown. `typos` and the American English and
em dash rules then skip it. Use it for a value that an external API defines, such as a
color name in British English.

#### Checking strings that users read

Some strings in code and config files reach users, such as notification text in YAML or
dashboard labels in Jinja templates. To check whole files of a type, add its glob to
`no-em-dashes` and `no-british-english`. The `no-em-dashes` fixer then rewrites strings
in those files too:

```pkl
local userText = List("*.yaml", "*.j2")

steps {
  ["no-em-dashes"] { glob = super.glob + userText }
  ["no-british-english"] { glob = super.glob + userText }
}
```

Each of these steps has a `-comments` twin that checks comment lines. In
`mise run check`, the twin skips the added globs, so an error prints once. To skip a
whole file of such a type, exclude it from the twin too, or list it in `hk-frozen.pkl`.
hk refuses to load a config that leaves the file's comments unchecked, and names the
fix.

### Skipping paths

The prose rules, `typos`, `lychee`, `no-dividers` and `dprint` skip the paths that
`.config/hk/frozen.pkl` lists:

- archived OpenSpec changes and `openspec/schemas/`
- each `fixtures`, `testdata`, `__snapshots__`, `generated` and `vendor` directory

To skip more paths in all of those steps, list them in a root `hk-frozen.pkl`:

```pkl
paths = List("docs/legacy/**", "tests/recorded/**")
```

hk picks up a new or edited file without a change to `hk.pkl`. `mise run format` keeps
the files as written, and lychee skips them in `mise run audit` too. A direct
`dprint fmt`, such as an editor's, skips the shared paths but does not read
`hk-frozen.pkl`. Add your paths to `dprint.json` as well.

To skip a path in one step, extend that step's `exclude`, as
[Changing the steps](#changing-the-steps) shows. To skip paths in only some of those
steps, loop over the shared steps in `hk.pkl`, and add a test of `name` to `when`. Loop
over `shared.steps`, not `super.steps`: hk's evaluator skips a loop over `super.steps`
with no error.

```pkl
import ".config/hk/cubert.pkl" as shared
import ".config/hk/frozen.pkl"

local frozenPaths = List("docs/legacy/**", "tests/recorded/**")

steps {
  for (name, step in shared.steps) {
    when (step.exclude is List && frozen.paths.every((p) -> (step.exclude as List).contains(p))) {
      [name] { exclude = super.exclude + frozenPaths }
    }
  }
}
```

Pkl rejects a second entry for one step in a `steps` block. To also check
[strings that users read](#checking-strings-that-users-read), define `userText` next to
`frozenPaths` and set the glob inside the loop:

```pkl
[name] {
  exclude = super.exclude + frozenPaths
  when (name == "no-em-dashes" || name == "no-british-english") {
    glob = super.glob + userText
  }
}
```

### Notes on single steps

- **`typos`** checks spelling in text files. It has no fixer, so a false positive is
  never rewritten. Add words in a root `typos.toml`, which layers on
  `.config/typos.toml`.
- **`lychee`** runs with `--offline`, so it checks relative links in Markdown only.
  Exclude paths or URLs in a root `lychee.toml`, which layers on `.config/lychee.toml`.
- **`hadolint`** (Docker option) ignores DL3008 and DL3018, because the base image tag
  pins the distro packages. Add rules to a root `.hadolint.yaml`, under `ignored`, and
  hadolint adds them to the shared ones. Do not copy the step's `check` command into
  `hk.pkl`: the copy misses each later change to the shared ignores.
- **`openspec`** runs `openspec validate --all --strict`. With `spec-driven`, an
  `[INFO]` or `[WARNING]` line fails it too, such as a requirement over 500 characters.
  `changes-only` changes always print an `[INFO]` line, so only the exit code counts
  there.
- **`betterleaks`** scans for tokens, passwords and keys. Handle a false positive in one
  of these ways:
  - One line: add a `betterleaks:allow` comment to it.
  - One value in every file: put the SHA-256 digest of the exact secret in a root
    `.betterleaksignore`.
  - A path or a pattern: add a filter to a root `.betterleaks.toml`, above the first
    table. A filter skips each finding for which it is true. Fake test passwords trip
    the generic rules, so a filter can skip only those rules in test paths. Specific
    rules, such as private keys, still scan them:

  ```toml
  # Fake credentials in tests.
  filter = '''
  finding.rule_id in ["generic-api-key", "generic-credential-uri", "generic-password"]
  && matchesAny(attributes["path"], [`(^|/)tests/`, `\.test\.tsx?$`])
  '''

  [extend]
  useDefault = true
  ```

  betterleaks 2 rejects the `[[allowlists]]` of version 1 and ignores its fingerprints.
  Rewrite each allowlist as a filter, and each fingerprint as a digest. Do not pass `-v`
  to it: version 2 then sends each found credential to its provider.

`check:repo` also fails when a local `core.hooksPath` is set. Git then ignores the
global config-based hooks that `hk install --global` writes, with no error.

## CI

The template owns the shared jobs, and the project owns every trigger. Triggers decide
how many CI minutes a project spends, so each project sets its own.

| Workflow           | Owner    | Does                                                         |
| ------------------ | -------- | ------------------------------------------------------------ |
| `cubert-check.yml` | Template | The `Check` job, `mise run ci:check`. Runs only when called  |
| `cubert-audit.yml` | Template | The `Audit` job, `mise run audit`. Runs only when called     |
| `ci.yml`           | Project  | Calls `cubert-check.yml` on pushes to main and pull requests |
| `audit.yml`        | Project  | Calls `cubert-audit.yml` on the same events and weekly       |
| `pr-title.yml`     | Template | Checks the pull request title                                |

- Add project jobs to `ci.yml` or to another workflow. Path filters, draft rules,
  concurrency and a `workflow_call` trigger for a deploy gate go there too.
- The weekly schedule is in `audit.yml`, so it does not start the CI jobs.
- A caller sets `permissions`. A called workflow can only narrow them.
- The `Check` job caches mise's tools, the OpenTofu providers and the Ansible
  collections from `requirements.yml`. It installs and saves the collections before the
  checks, so a failed check keeps the download. GitHub evicts a cache that no run read
  for 7 days.

### The check job

`mise run ci:check` runs `install`, `check`, then `test`, in CI and locally. Settings in
`mise.toml` change what it runs:

| When                                                                    | Set                                                                 |
| ----------------------------------------------------------------------- | ------------------------------------------------------------------- |
| Other jobs run some `check:<area>` or `test:<area>` tasks               | `CI_CHECK_SKIP = "check:visualizer test:e2e"` under `[env]`         |
| Other jobs install the app dependencies                                 | `[tasks."ci:check"] env = { CI_CHECK_SKIP_INSTALL = "1" }`          |
| A step in the `check` hook then lacks those dependencies, such as `tsc` | `env = { CI_CHECK_SKIP_INSTALL = "1", HK_SKIP_STEPS = "tsc,mypy" }` |
| The project replaces the job                                            | `[tasks."ci:check"] run = "mise run check:repo"`                    |

- Set `HK_SKIP_STEPS` on the task, not in `[env]`, so the git hooks keep those steps. A
  linter that a `check:<area>` task runs needs no entry, because it stays out of the
  `check` hook, as [Changing the steps](#changing-the-steps) says.
- An override whose checks need project dependencies runs `UV_LOCKED=1 mise run install`
  first.
- **Stale locks:** `ci:check` runs `install` with `UV_LOCKED=1`, so a stale `uv.lock`
  fails CI. With `CI_CHECK_SKIP_INSTALL`, it runs `uv lock --check` on the root
  `uv.lock` instead. The checks and tests do not get `UV_LOCKED`, because `uv run` then
  fails on a script with no lock. Before uv 0.14.0, it only warned. Bun installs with
  `--frozen-lockfile` everywhere.
- **Ansible vault:** in CI, `ci:check` points `ANSIBLE_VAULT_PASSWORD_FILE` at a
  throwaway password file when a tracked `ansible.cfg` sets `vault_password_file`.
  Ansible then works without the real file. A check that decrypts a value still fails.

## Audits

`mise run audit` runs the checks that need the network:

| Task                 | Finds                                                                               |
| -------------------- | ----------------------------------------------------------------------------------- |
| `audit:deps`         | Known vulnerabilities in `uv.lock`, `bun.lock` and script locks, with osv-scanner   |
| `audit:actions`      | Vulnerable actions, impostor commits and wrong version comments, with zizmor online |
| `audit:actions-lock` | Locked commits that GitHub would not run, with `gh-actions-lock --verify`           |
| `audit:links`        | Broken links, URLs included, with lychee                                            |

Hooks and `mise run check` skip them, so they stay fast and work offline. A new advisory
then fails the audit and never an unrelated commit. CI runs the audit from `audit.yml`,
on each push and pull request and once a week. Run it locally before a release or after
a dependency change.

- `audit:deps` scans nested lockfiles too, and the ones in `.mise/locks/`, which the
  Python tools use. So every project gets osv-scanner.
- When app tasks audit their own locks with another scanner, list those locks in
  `AUDIT_DEPS_EXCLUDE` under `[env]` in `mise.toml`, such as
  `AUDIT_DEPS_EXCLUDE = "apps/*/uv.lock apps/*/bun.lock"`. One advisory then needs one
  ignore list. `*` also matches `/`.
- lychee retries a timeout or a server error four times, with waits that grow from 5
  seconds, so a brief outage does not fail the audit.

## Formatting

| Files                       | Formatter                                          |
| --------------------------- | -------------------------------------------------- |
| Markdown, TOML, JSON, YAML  | dprint. In YAML, yamllint requires double quotes   |
| JavaScript, TypeScript, CSS | Biome, with the `typescript` option. It also lints |
| Python                      | ruff, with the `python` option. It also lints      |
| Dockerfile                  | dprint, with the `docker` option                   |
| Shell                       | shfmt                                              |
| OpenTofu                    | `tofu fmt`, with the `opentofu` option             |

The hk builtins check trailing whitespace, final newlines and line endings in every
file.

`mise run format` runs the fixers. It skips each step with no `fix` command, such as
`tsc` and `shellcheck`, which `mise run check` still runs. hk runs `tsc` once per
nearest `tsconfig.json`, so a monorepo needs no setup.

Every file type has the same maximum line length: 88 columns, the Black and ruff
default. Set a new formatter to 88 too. `.editorconfig` sets it for editors. yamllint
fails a longer YAML line, except in workflows and actions, where an action pin keeps its
version comment on the same line.

A commit that only reformats code goes in `.git-blame-ignore-revs`. GitHub reads that
file, and `mise run setup` sets `blame.ignoreRevsFile` for local blame.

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
3. Copies the gitignored files listed in `.worktreeinclude` (default `.env`).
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

## Upgrades

`mise run upgrade` bumps the tools in `mise.toml`, then, with the Docker option, the
Dockerfile `ARG <TOOL>_VERSION` defaults that copy them. Last, it copies the `python`
pin to each `.python-version`. Update other copies by hand, such as `requires-python` in
`pyproject.toml`.

Most tools move to their newest release. These do not:

| Tool                                                                              | Stays                                                                   |
| --------------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| One in `UPGRADE_EXCLUDE`                                                          | At its version                                                          |
| One in `UPGRADE_KEEP_LINE`, such as `node@24`                                     | On that line, and takes its patches                                     |
| One that a Dockerfile `ARG` or a `.python-version` copies, and neither list names | On its current line, so the image and the application take only patches |
| One that `.config/mise/required-tools` adds from a channel, such as `node@lts`    | On that channel. A pin newer than the channel stays                     |

Set both lists under `[env]` in `mise.toml`, with spaces between the names:

```toml
[env]
# It must match a server's release.
UPGRADE_EXCLUDE = "caddy"
UPGRADE_KEEP_LINE = "node@24 python@3.14 dprint@0.64"
```

- Pick the line that the tool keeps compatible. For Node it is the major, for Python and
  a 0.x tool it is the minor.
- `UPGRADE_KEEP_LINE` overrides a tool's channel. A tool cannot be in both lists.
- `mise run upgrade <tool>` moves one tool to its newest release, also a listed or a
  channel tool. To move a tool in `UPGRADE_KEEP_LINE`, you can also raise its line there
  and run `mise run upgrade`. A pin past its line fails the task until you raise the
  line.

mise skips releases younger than 7 days (`minimum_release_age`), which matches the
Dependabot cooldown. Installs from `mise.lock` and exact pins are not filtered.
`typescript:install` passes the same limit to `bun install`, as
`--minimum-release-age=604800`. Bun reads `bunfig.toml` only from the working directory,
so a flag covers every directory. Add a `bunfig.toml` with
`[install] minimumReleaseAge = 604800` to a directory where you also run `bun add` or
`bun update`.

### Dependabot

- Dependabot bumps GitHub Actions and the package ecosystems monthly. It has no
  ecosystem for `mise.toml`. It skips the template-owned workflows and actions, which
  cubert bumps.
- `dependabot.yml` is merged. Put a project key, such as an `ignore` rule, in the shared
  entry, below its `Project keys` marker. Dependabot rejects a second entry for the same
  ecosystem and directory. Add a new ecosystem at the end of the file.
- The dprint plugin versions belong to the template. cubert bumps them.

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

### Required tools

An update cannot add a tool to the project-owned `mise.toml`. Instead,
`.config/mise/required-tools` lists the tools that the shared steps and tasks call, and
`mise run setup` adds each missing one, pinned. The `required-tools` hk step fails until
it does. A line can hold more than a name:

| Line                                                 | Setup                                                                                                                                                          |
| ---------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `dprint`                                             | Adds a missing tool at its newest allowed release                                                                                                              |
| `hk>=2.18.0`                                         | Raises an older pin to the minimum, because an older hk cannot load the shared config. Adds a missing tool at the minimum when no newer release is allowed yet |
| `node@lts`, `jq@1`, `python@3.14`                    | Adds a missing tool from that channel, major or line. `mise run upgrade` keeps it there                                                                        |
| `yamllint[python=3.14]`                              | Also repairs the tool's private runtime, without changing its version                                                                                          |
| `github:github/gh-actions-lock[bin=gh-actions-lock]` | Puts other options into the entry that it adds                                                                                                                 |

A pin above the minimum stays as it is, and so do a tool's other inline options.

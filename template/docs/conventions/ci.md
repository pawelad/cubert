# CI, audits and releases

Part of [conventions.md](../conventions.md). This file belongs to the template: change
it in cubert, not here.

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
- A workflow that calls `ci.yml` needs a `concurrency` group with another name. In a
  called workflow, `github.workflow` is the caller's name, so an equal group cancels the
  caller.
- The weekly schedule is in `audit.yml`, so it does not start the CI jobs.
- A caller sets `permissions`. A called workflow can only narrow them.
- The `Check` job caches mise's tools, the OpenTofu providers and the Ansible
  collections from `requirements.yml`. It installs and saves the collections before the
  checks, so a failed check keeps the download. GitHub evicts a cache that no run read
  for 7 days.

### Merging a pull request

Squash each pull request. `pr-title.yml` checks the title, and the changelog links the
`(#N)` that GitHub adds to it. By default, GitHub takes the subject of a pull request
with one commit from that commit, which `pr-title.yml` does not check. Allow only squash
merges, always with the title:

```console
$ gh repo edit --enable-merge-commit=false --enable-rebase-merge=false \
    --enable-squash-merge --squash-merge-commit-message pr-title-commits
```

If OpenTofu manages the repository, set the same on its `github_repository`, or the next
apply reverts the command:

```hcl
allow_squash_merge          = true
allow_merge_commit          = false
allow_rebase_merge          = false
squash_merge_commit_title   = "PR_TITLE"
squash_merge_commit_message = "COMMIT_MESSAGES"
```

A branch whose commit hashes must survive is the exception, such as one that adds its
own commit to `.git-blame-ignore-revs`. Merge it with `git merge --ff-only <branch>`.

### The check job

`mise run ci:check` runs `install`, `check`, then `test`, in CI and locally. Settings in
`mise.toml` change what it runs:

| When                                                                    | Set                                                                 |
| ----------------------------------------------------------------------- | ------------------------------------------------------------------- |
| Other jobs run some `check:<area>` or `test:<area>` tasks               | `CI_CHECK_SKIP = "check:visualizer test:e2e"` under `[env]`         |
| Other jobs install the app dependencies                                 | `env = { CI_CHECK_SKIP_INSTALL = "1" }` under `[tasks."ci:check"]`  |
| A step in the `check` hook then lacks those dependencies, such as `tsc` | `env = { CI_CHECK_SKIP_INSTALL = "1", HK_SKIP_STEPS = "tsc,mypy" }` |
| The project replaces the job                                            | `run = "mise run check:repo"` under `[tasks."ci:check"]`            |

- Set `HK_SKIP_STEPS` on the task, not in `[env]`, so the git hooks keep those steps. A
  linter that a `check:<area>` task runs needs no entry, because it stays out of the
  `check` hook, as [Changing the steps](./hooks.md#changing-the-steps) says.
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

## GitHub Actions

- A workflow names each action by its full tag, such as
  `uses: "actions/checkout@v7.0.1"`. A tag can move, so `.github/workflows/actions.lock`
  holds the commit that GitHub runs. Commit it. Copier never writes it, because its
  entries depend on the project's own workflows.
- `gh-actions-lock` writes the lockfile. It rewrites a SHA pin in a workflow to its tag,
  and a short tag, such as `v4`, to the full one. `mise run setup` runs it when the
  lockfile is missing or stale. Run it yourself after you change an action ref by hand,
  a template update changes one, or Dependabot bumps a composite action of your own.
  Then review the diff. For an action in a workflow, Dependabot updates the tag and the
  lockfile together.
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
  `correctness` profile. When both report one line, one `# zizmor: ignore[<rule>]`
  comment silences both.

## Dependabot

- Dependabot bumps GitHub Actions and the package ecosystems monthly. It has no
  ecosystem for `mise.toml`. It skips the template-owned workflows and actions, which
  cubert bumps.
- `dependabot.yml` is merged. Put a project key, such as an `ignore` rule, in the shared
  entry, below its `Project keys` marker. Dependabot rejects a second entry for the same
  ecosystem and directory. Add a new ecosystem at the end of the file.

## Audits

`mise run audit` runs the checks that need the network:

| Task                 | Finds                                                                                   |
| -------------------- | --------------------------------------------------------------------------------------- |
| `audit:deps`         | Known vulnerabilities in `uv.lock`, `bun.lock`, script and tool locks, with osv-scanner |
| `audit:actions`      | Vulnerable actions, impostor commits and wrong version comments, with zizmor online     |
| `audit:actions-lock` | Locked commits that GitHub would not run, with `gh-actions-lock --verify`               |
| `audit:links`        | Broken links, URLs included, with lychee                                                |

Hooks and `mise run check` skip them, so they stay fast and work offline. A new advisory
then fails the audit and never an unrelated commit. CI runs the audit from `audit.yml`,
on each push and pull request and once a week. Run it locally before a release or after
a dependency change.

- `audit:deps` scans nested lockfiles too, and the ones in `.mise/locks/`, which the
  Python and `npm:` tools use. So every project gets osv-scanner.
- An advisory in an `npm:` tool's lock often needs only newer dependencies:
  `mise lock --bump npm:<tool>` resolves them again and keeps the tool's version.
  `.config/osv-scanner.toml` ignores one that has no fix yet, until a set date. It
  belongs to the template and applies only to these locks.
- When app tasks audit their own locks with another scanner, list those locks in
  `AUDIT_DEPS_EXCLUDE` under `[env]` in `mise.toml`, such as
  `AUDIT_DEPS_EXCLUDE = "apps/*/uv.lock apps/*/bun.lock"`. One advisory then needs one
  ignore list. `*` also matches `/`.
- lychee retries a timeout or a server error four times, with waits that grow from 5
  seconds, so a brief outage does not fail the audit.

## Changelog and releases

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

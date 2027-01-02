# Tools and upgrades

Part of [conventions.md](../conventions.md). This file belongs to the template: change
it in cubert, not here.

mise is the source of truth for tool versions, on every machine and in CI. CI installs
tools with `mise install`, not with setup actions. `min_version` in
`.config/mise/config.toml` pins mise itself: CI installs exactly that release, and an
older local mise stops.

To add a tool, add `<tool> = "latest"` to `[tools]` in `mise.toml` and run
`mise run setup`, which pins it. `mise use --pin <tool>` can pick an installed release
that `minimum_release_age` (7 days) hides, then fail to lock it.

## Where a Python tool goes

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

## Pins and lockfiles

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

## Python versions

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

## GitHub API limits

mise calls the GitHub API to resolve and lock tools, and GitHub limits calls without a
token. With `gh` logged in, run this once per machine. mise ignores the setting in a
project's config:

```console
$ mise settings set github.credential_command "gh auth token"
```

`audit:actions`, `audit:actions-lock`, `audit:links` and gh-actions-lock in `setup` use
the `gh` token too.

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

[Dependabot](./ci.md#dependabot) bumps GitHub Actions and the package ecosystems. The
dprint plugin versions belong to the template, and cubert bumps them.

## Required tools

A [template update](../conventions.md#template-updates) cannot add a tool to the
project-owned `mise.toml`. Instead, `.config/mise/required-tools` lists the tools that
the shared steps and tasks call, and `mise run setup` adds each missing one, pinned. The
`required-tools` hk step fails until it does. A line can hold more than a name:

| Line                                                 | Setup                                                                                                                                                          |
| ---------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `dprint`                                             | Adds a missing tool at its newest allowed release                                                                                                              |
| `hk>=2.18.0`                                         | Raises an older pin to the minimum, because an older hk cannot load the shared config. Adds a missing tool at the minimum when no newer release is allowed yet |
| `node@lts`, `jq@1`, `python@3.14`                    | Adds a missing tool from that channel, major or line. `mise run upgrade` keeps it there                                                                        |
| `yamllint[python=3.14]`                              | Also repairs the tool's private runtime, without changing its version                                                                                          |
| `github:github/gh-actions-lock[bin=gh-actions-lock]` | Puts other options into the entry that it adds                                                                                                                 |

A pin above the minimum stays as it is, and so do a tool's other inline options.

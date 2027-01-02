# Git hooks and formatting

Part of [conventions.md](../conventions.md). This file belongs to the template: change
it in cubert, not here.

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
| Commit messages    | American English and em dashes                        |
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
- **`lychee`** runs with `--offline`, so it checks relative links in Markdown only, with
  their `#heading` anchors. Each run checks every tracked Markdown file, because a
  renamed heading breaks links in files that did not change. A commit with no added or
  changed Markdown file does not start the step, so there only `mise run check` finds a
  broken link. Exclude paths or URLs in a root `lychee.toml`, which layers on
  `.config/lychee.toml`.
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

# Infrastructure

Part of [conventions.md](../conventions.md). This file belongs to the template: change
it in cubert, not here.

## OpenTofu tasks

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

## OpenTofu state backup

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
4. Dispatches the workflow with `gh` when the ETag changed, also after a failed apply:
   OpenTofu saves what it created before the error. A failed dispatch only warns. The
   weekly run copies the state too.

**Restore.** Each snapshot and each B2 version is the raw encrypted object, so
`tofu state push` cannot read it. Upload the file to R2 with an S3 client instead, as
`terraform.tfstate` in the state bucket. Stop every other apply first. Then run
`mise run opentofu:plan` and review the drift before you apply. The state passphrase
must be the one that encrypted the file.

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

## Ansible tasks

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

## Operator credentials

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
that `ansible.cfg` names, and the `group_vars` and `host_vars` next to an inventory
file. It rejects any other `env` lookup, and a name with no `fnox.toml` entry. Without
`<ansible_dir>/fnox.toml`, it checks nothing.

### Proton Pass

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

An item title cannot hold a slash or start with `id:`, because fnox reads those as
another vault or an item ID. fnox also trims the value that it reads. An SSH private key
needs its final newline, so the playbook adds it: `content: "{{ ssh_key }}\n"`.

Never run `fnox set` with `proton-pass`. It reports success, but stores the value in
`fnox.toml` in plaintext, and `fnox set --dry-run` prints it.

### age

The `age` answer needs the OpenTofu option. With it, `fnox set <NAME>` encrypts a value
into `fnox.toml` for the `secrets_age_recipient` key. Decryption reads the identity in
`~/.config/fnox/age.txt`. To give another operator access, add their public key to
`recipients`, then run `fnox reencrypt`.

### Installing and switching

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

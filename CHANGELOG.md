# Changelog

All notable changes to this project are documented here.
[git-cliff](https://git-cliff.org) generates them from the Conventional Commits history.
Do not edit past entries by hand.

## [0.11.1] - 2027-01-02

### Features

#### Agent rules

- Squash pull requests
  ([bdfb19e](https://github.com/pawelad/cubert/commit/bdfb19ee5f0ce359669feda0d8e7cd0e11436a1c))

## [0.11.0] - 2027-01-02

### Breaking Changes

#### Template

- Split conventions.md into a hub and a file per topic
  ([6274018](https://github.com/pawelad/cubert/commit/6274018e7888f83cdc858ce8fb26ce33e24b104f))

### Features

#### Checks

- Fail on a Markdown link to a heading that does not exist
  ([cc274bb](https://github.com/pawelad/cubert/commit/cc274bb8b939cd7b9bf97842846572b6cb1ea744))

#### Agent rules

- Review a release in one agy run, and resume a failed one
  ([3be33d7](https://github.com/pawelad/cubert/commit/3be33d77ec2f0930ab8b3969b9df0b063ad3ffd0))

### Bug Fixes

#### Checks

- Find links that a renamed heading breaks in other files
  ([cfb729e](https://github.com/pawelad/cubert/commit/cfb729ed3e539212858e312971308f755dea262a))
- Cover file tasks, more dividers and more British spellings
  ([a2fd3fa](https://github.com/pawelad/cubert/commit/a2fd3fae6cff5ec71e035cde3dce2e6611a55f02))
- Accept a pin that equals the locked version
  ([6d2114a](https://github.com/pawelad/cubert/commit/6d2114a509b893b2bbcd655efeed18cbc3faf306))
- Count no `#` lines inside a Python string as a comment
  ([33cc091](https://github.com/pawelad/cubert/commit/33cc091be3c10da35871cb194ff4c880de30624f))
- Find localhost in every form of a healthcheck
  ([dc96dbd](https://github.com/pawelad/cubert/commit/dc96dbdc2ec000d2f12b0f0c2c9b546128e7c8a4))
- Check files in a path with a non-ASCII name
  ([f5a35c8](https://github.com/pawelad/cubert/commit/f5a35c8adce9826cb70b64d7d2efe95d7815b71c))

#### CI

- Keep a push from canceling a manual or scheduled run
  ([789925d](https://github.com/pawelad/cubert/commit/789925d4439cb74bd0b915386922f93cc776dcf4))
- Keep the caches of ARM and x64 runners apart
  ([0df2287](https://github.com/pawelad/cubert/commit/0df2287fcebd1dc2103eb681e1da16cd6350bfd1))
- Reject an em dash in a PR title, and name the revert form
  ([164f84b](https://github.com/pawelad/cubert/commit/164f84bdc55ef0cbc1101b6d286568dd626898e1))
- Drop a Dependabot cooldown that GitHub ignores
  ([fc2c851](https://github.com/pawelad/cubert/commit/fc2c85176410aea476ac90e494c0ceb0f55fa1b1))

#### Tasks

- Fail test:python when uv fails
  ([043c354](https://github.com/pawelad/cubert/commit/043c3544fb0f957855f5aeb0154de7a6053cf2c4))
- Keep odd paths from stopping check:repo, hooks:install and clean
  ([9949aea](https://github.com/pawelad/cubert/commit/9949aea0abd885437a6f3fb59104ce45352ae7c6))
- Read .worktreelinks paths as .worktreeinclude does
  ([93fb7e5](https://github.com/pawelad/cubert/commit/93fb7e5d19f1728d91a23ff6422e17873caac752))
- Write a missing bun.lock, and fail on it in CI
  ([6979268](https://github.com/pawelad/cubert/commit/6979268f4c0f1994db39cb9ad81f3618832861d9))
- Stop secrets:set before it writes where fnox will not read
  ([4af17a4](https://github.com/pawelad/cubert/commit/4af17a45b84d912443f7daa5a46c94eb10ee0772))
- Copy only the root .env into a new worktree
  ([faa3335](https://github.com/pawelad/cubert/commit/faa3335c691c79862034a0c5c403650f383f32fd))

#### Release

- Name the way out when a release stops halfway
  ([62f592e](https://github.com/pawelad/cubert/commit/62f592e16b4811b43671dba5995a8e991abafd3a))

#### Audit

- Scan the locks of npm tools
  ([0d0beac](https://github.com/pawelad/cubert/commit/0d0beac229e248600b108676a5a86e01e22f74cd))
- Run every CI audit after one of them fails
  ([3445cc3](https://github.com/pawelad/cubert/commit/3445cc3e028663427bceace96e1436a6adf876f1))

#### OpenTofu

- Ignore every saved plan that the task help suggests
  ([7471c38](https://github.com/pawelad/cubert/commit/7471c38bed8f4bb08ae0d8fdf08ed05f0a67fa15))
- Back up the state after an apply that fails halfway
  ([58843a4](https://github.com/pawelad/cubert/commit/58843a48a41a8cd03716e659dddbb17203cbf58d))

#### Ansible

- Check the variables next to an inventory file for env lookups
  ([e45a6f4](https://github.com/pawelad/cubert/commit/e45a6f46ee2f25a4cb768128134672c9bc940f95))
- Let yamllint skip a file that ansible-vault encrypted
  ([59555c8](https://github.com/pawelad/cubert/commit/59555c8833529179c18a05b60243e355f913657d))

#### OpenSpec

- Have tasks.md read the proposal in changes-only
  ([2b393e5](https://github.com/pawelad/cubert/commit/2b393e5ea68b351d1029f7d43708b3a4081e8cce))

#### Template

- Reject answers that render a broken project
  ([f79b4c2](https://github.com/pawelad/cubert/commit/f79b4c2ffc93b395445c36c9c30e9f293bfd8850))
- Wrap a long description in AGENTS.md
  ([6268439](https://github.com/pawelad/cubert/commit/6268439ea9a431ec23d501743b4c478e479b8f3a))

#### Agent rules

- Name specs only in projects that have them
  ([214d2b8](https://github.com/pawelad/cubert/commit/214d2b8e9e143dcdc9db3f42a1be8edfb599c0dd))

## [0.10.1] - 2027-01-01

### Features

#### Agent rules

- Review with a plain agy command instead of mise run review:agy
  ([8969711](https://github.com/pawelad/cubert/commit/8969711c3d88cf35198a1576e472aa8e35c2f1f2))

### Bug Fixes

#### Template

- Start new projects on fnox 1.59.0, because mise rejects the signature of 1.60.0
  ([f5be60f](https://github.com/pawelad/cubert/commit/f5be60fc6936a2f4ca010cef791d1d4172cb1749))

## [0.10.0] - 2027-01-01

### Breaking Changes

#### Tasks

- Fail test:typescript when a named test file would not run
  ([c9c8c64](https://github.com/pawelad/cubert/commit/c9c8c64564b23b3c72d40f03fe5e6b16600f5e7d))

#### Template

- Offer age only with OpenTofu, because Ansible never reads it
  ([eaaa650](https://github.com/pawelad/cubert/commit/eaaa65027dc426776e18292e3f685ff719f3548f))

### Features

#### Agent rules

- Review with mise run review:agy, which fails on an empty review
  ([068e840](https://github.com/pawelad/cubert/commit/068e8409c5880d9bf72f8e28de20f2d21e9e05c7))

### Bug Fixes

#### Tasks

- Check the fnox.toml edit before secrets:set writes to Proton Pass
  ([9dabf25](https://github.com/pawelad/cubert/commit/9dabf2522e6f424bb1917db23e8bb9bb72112402))

#### Template

- Start a new project on the hk release that its config needs
  ([b1e392b](https://github.com/pawelad/cubert/commit/b1e392b9f809cc89ce568059b3de587f26abb059))
- Ask an Ansible-only project where its secrets live
  ([87769aa](https://github.com/pawelad/cubert/commit/87769aa644ecb4f1c65216fb6da65bc3df5427da))

## [0.9.0] - 2027-01-01

### Features

#### Checks

- Keep .python-version equal to the python pin in mise.toml
  ([a9876bc](https://github.com/pawelad/cubert/commit/a9876bc8d0af11bf4b89e84c410e5ec00085478e))

## [0.8.0] - 2027-01-01

### Breaking Changes

#### Checks

- Scan for secrets with betterleaks 2, which rejected the step's --verbose flag
  ([bdac69f](https://github.com/pawelad/cubert/commit/bdac69f0c1facd97d6f27923b1423a63532605bb))
- Run the shared hooks on hk 2.18, which accepts step groups and betterleaks 2
  ([0c3bf4f](https://github.com/pawelad/cubert/commit/0c3bf4f5b04f62ed924a55a4736a8742bef7a25a))
- Lint workflows with arbitre, the new name of jactionlint
  ([8a9d7e5](https://github.com/pawelad/cubert/commit/8a9d7e585f20b11b7652b17edc509198392d0b1c))
- Format with the current dprint plugins, which install from npm
  ([66170a7](https://github.com/pawelad/cubert/commit/66170a7de1201e125360694700ecea9b8c9177b8))

### Features

#### OpenSpec

- Keep the agent skills in each clone with OpenSpec 2
  ([c0a1ef1](https://github.com/pawelad/cubert/commit/c0a1ef1f1cf143071a9a8a64cdbcc1f48c3e8a9c))

#### Agent rules

- Limit the size of an agy review so that it fits the quota
  ([e997995](https://github.com/pawelad/cubert/commit/e9979955ba71926ede6a7b13fad931d7ea344f85))

### Bug Fixes

#### CI

- Keep the Ansible collections cache when a check fails
  ([9dc439a](https://github.com/pawelad/cubert/commit/9dc439a8a74f0b7de2bc4d7be0f0193c29f7c9ab))

#### Tasks

- Let mise run upgrade move to a tool release that drops Intel Macs
  ([ee59f9d](https://github.com/pawelad/cubert/commit/ee59f9d4a4b8676ddd326a0877c86a4ceab89621))

#### Ansible

- Install the pinned collections from GitHub when Galaxy is down
  ([6fd2dc7](https://github.com/pawelad/cubert/commit/6fd2dc7b34013316c8f30386a75de423f1e5207b))

## [0.7.0] - 2026-12-22

### Features

#### Tasks

- Write Proton Pass secrets with mise run secrets:set
  ([cd3def7](https://github.com/pawelad/cubert/commit/cd3def759d6507e4842449c307dfe74577c3a347))

#### Ansible

- Run playbooks with Proton Pass secrets through fnox
  ([e9020af](https://github.com/pawelad/cubert/commit/e9020af791c67e2bbe3cbfb26e81484317a25c70))

#### Agent rules

- Name secrets:set in the credential rule and allow one approval per batch
  ([453bd40](https://github.com/pawelad/cubert/commit/453bd40230414051be228a91dcb881adfb8fc1df))
- Keep agy reviews from reading files outside the repository
  ([e3c89c1](https://github.com/pawelad/cubert/commit/e3c89c14898f81ea5c13da19dc8723221c2812d7))
- Say what cubert is in each project's AGENTS.md
  ([26962bd](https://github.com/pawelad/cubert/commit/26962bdfe7c90fbb8e292864d3d06d918e099089))

### Bug Fixes

#### Checks

- Stop ansible-lint printing a cryptography DSA warning on a clean run
  ([c4921b0](https://github.com/pawelad/cubert/commit/c4921b05d75b5835973955716e892ce2ea8b3d88))

#### CI

- Stop project Dependabot bumping template-owned workflows and actions
  ([82f71ca](https://github.com/pawelad/cubert/commit/82f71ca92d0eb72e476d3d967f5d7134085f1af2))
- Write a throwaway vault password only when ansible.cfg reads one
  ([44c3291](https://github.com/pawelad/cubert/commit/44c32919f6d1547e11ca73d08c430ae8ee696bf5))

#### Tasks

- Make mise run setup relock a stale actions.lock after a template update
  ([7ce7912](https://github.com/pawelad/cubert/commit/7ce79128d2cb981b9efc7502ed8f0078a4ccfe98))
- Make opentofu:lock work on a configuration with module calls
  ([9008b54](https://github.com/pawelad/cubert/commit/9008b54ca0a8dd37eb294aa2e1effce20cf6b146))
- Keep checks passing with shellcheck 0.12
  ([2b2732a](https://github.com/pawelad/cubert/commit/2b2732aa8a91ba96950e330d9510bf397b8ef62e))
- Make mise run setup work after the jactionlint rename
  ([a462878](https://github.com/pawelad/cubert/commit/a462878eb1e24c87b859d95b2096ce1547010adb))

#### Agent rules

- Stop denied tools ending headless agy reviews
  ([2b7e3ba](https://github.com/pawelad/cubert/commit/2b7e3ba50a69faa730a9357d7ec8170ebcf4d4ac))

## [0.6.1] - 2026-12-01

### Bug Fixes

#### Checks

- Stop actions-lock printing its coverage line on a clean run
  ([dace45f](https://github.com/pawelad/cubert/commit/dace45f3516393736f3fd149ac52aaaf2236977c))
- Stop lychee printing its emoji summary on a clean run
  ([7e5fcc0](https://github.com/pawelad/cubert/commit/7e5fcc0125d287809d10c59a25117f56221e698c))
- Stop ansible-lint printing an offline warning and a summary on a clean run
  ([55db531](https://github.com/pawelad/cubert/commit/55db531265a9de87105b98c6aa47b25c8f7166e4))
- Print a shared hk step's output only when it fails
  ([18b5fee](https://github.com/pawelad/cubert/commit/18b5fee61a814f04d3a07bd5f9040077897f9f73))
- Stop dprint printing a Compiling line per plugin on a cold cache
  ([5ddee67](https://github.com/pawelad/cubert/commit/5ddee671450b95dacee8fd78e79093c119968bc0))

#### Tasks

- Name the fix when mise run setup fails
  ([49f616a](https://github.com/pawelad/cubert/commit/49f616ad340c750156b550e9d2719d935128f5d7))
- Drop Copier's wrong "Make sure Git >= 2.24" warning from template:update
  ([ffccc6c](https://github.com/pawelad/cubert/commit/ffccc6cbc17bd22d48e319c0def27088170c791f))
- Keep each Dockerfile ARG tool on its line in mise run upgrade
  ([9d979b7](https://github.com/pawelad/cubert/commit/9d979b74dfa81f9a75e25192bd7b4049dbca4edd))
- Make mise run setup name UPGRADE_KEEP_LINE when mise.toml still sets
  UPGRADE_KEEP_MAJOR
  ([349c899](https://github.com/pawelad/cubert/commit/349c899075455097fe95dedeb214e44faeac2d89))

## [0.6.0] - 2026-11-30

### Breaking Changes

#### Tasks

- Keep a tool on any release line with UPGRADE_KEEP_LINE in mise run upgrade
  ([38cac66](https://github.com/pawelad/cubert/commit/38cac66de34e5d44d1c62f173261be03a8496310))

### Bug Fixes

#### Checks

- Print nothing from betterleaks on a clean run, and keep its findings
  ([d89f2f1](https://github.com/pawelad/cubert/commit/d89f2f13a52a84356137b34340d991710c310716))
- Stop the ansible-lint "broken local setup" warning, and lint with the project's
  ansible-core
  ([b192231](https://github.com/pawelad/cubert/commit/b1922313cf7572eca95e08ddfb301229e23e79fe))
- Keep mise.toml formatted when setup pins ansible-lint's ansible-core
  ([aca7c2c](https://github.com/pawelad/cubert/commit/aca7c2c17f88598eb211a40ed662037315bd64ce))

#### Template

- Delete a feature's check script on update when the feature is off
  ([a1d5701](https://github.com/pawelad/cubert/commit/a1d57017cc571c077c5a10773331a60cd59adc2d))
- Ship the ansible-lint Jinja rule only with the ansible option
  ([4aafe98](https://github.com/pawelad/cubert/commit/4aafe9822014899cb5c1a18aab74d8ef18f780e4))

## [0.5.4] - 2026-11-30

### Features

#### Tasks

- Keep a tool on its major and take its patches with UPGRADE_KEEP_MAJOR in mise run
  upgrade
  ([3e917dd](https://github.com/pawelad/cubert/commit/3e917dde86651ec0213a1a889514a9b7f5eb12ce))

### Bug Fixes

#### Checks

- Print nothing from check:opentofu on a clean run, and keep tofu's warnings and errors
  ([1a46e48](https://github.com/pawelad/cubert/commit/1a46e48d69dbf8b202ccfaf3f0cf572511ca5bec))

#### Template

- Ship check_mypy.py, check_docker_pins.py and check_collections.py only with their
  feature
  ([300a56b](https://github.com/pawelad/cubert/commit/300a56bb6e74d1982e7abc9431d0955f17728e5b))

## [0.5.3] - 2026-11-29

### Features

#### Checks

- Fail when the worktrunk commit prompt misses a changelog area
  ([bc657a1](https://github.com/pawelad/cubert/commit/bc657a1a4abb8a7271141388c53a73c041710867))

#### OpenTofu

- Name the check:opentofu data dir in OPENTOFU_VALIDATE_DATA_DIR
  ([c63a6d6](https://github.com/pawelad/cubert/commit/c63a6d6c884c51ff7706f2a88b4468cfd966a137))

### Bug Fixes

#### Checks

- Print nothing from the mypy step on a clean run, and keep its full output on a failure
  ([5f15dfd](https://github.com/pawelad/cubert/commit/5f15dfd2a1196d12c3640e2160fd5847a43d5cf4))
- Print nothing from the zizmor step on a clean run, and keep its findings and other
  warnings
  ([f943a32](https://github.com/pawelad/cubert/commit/f943a32b62f5656250027ee75d80be5930e7d3c9))
- Keep mise run format from rewriting JSON, YAML and Markdown under a frozen path
  ([c45c4e8](https://github.com/pawelad/cubert/commit/c45c4e84a611db1abb7aa65ec90a2ea8e0ac9e45))

#### Tasks

- Keep node on its LTS line in mise run upgrade
  ([8a0d52b](https://github.com/pawelad/cubert/commit/8a0d52badbd0d6cb481b8e90eba4cee53dd690d3))

## [0.5.2] - 2026-11-29

### Bug Fixes

#### Checks

- Skip a line in the British English and em dash rules only when
  spellchecker:disable-line ends it in a comment, as typos does
  ([8638490](https://github.com/pawelad/cubert/commit/8638490644ae4d281ff69a36fbde6c92526d1191))

#### Tasks

- Pass a test file or tool name with a space, bracket or parenthesis to test:typescript,
  test:python and upgrade
  ([eba6ea9](https://github.com/pawelad/cubert/commit/eba6ea9eeda3ce0929cefb057f5287a04171ec69))

## [0.5.1] - 2026-11-29

### Bug Fixes

#### Checks

- Skip the hk-frozen.pkl paths in mise run audit, so the link audit no longer checks
  frozen text
  ([ecbbedf](https://github.com/pawelad/cubert/commit/ecbbedf9fdb74f5042f5781b122dd25f0da1f76d))
- Accept a widened prose step that excludes a file no -comments twin checks, such as a
  .json file
  ([6254d5d](https://github.com/pawelad/cubert/commit/6254d5dd4b86879da86e39c7c6c9b3abb1ce97e1))
- Skip the paths that a root lychee.toml exclude_path matches in the lychee hk step, as
  mise run audit does
  ([d581d58](https://github.com/pawelad/cubert/commit/d581d586f698c406bfd15a5e7b03235c89f21ad4))
- Honor a spellchecker:disable-line marker in a Markdown, Jinja, CSS or SQL comment,
  such as <!-- spellchecker:disable-line -->
  ([f9a5d57](https://github.com/pawelad/cubert/commit/f9a5d572735a482766c247b25e12ee3f91569b92))
- Fail the task-names step when two files in one directory share a task name, such as
  deploy.sh and deploy.py
  ([3ec7b20](https://github.com/pawelad/cubert/commit/3ec7b20bc6951f97ffd6dd8153c524f62bea4ced))

## [0.5.0] - 2026-11-28

### Breaking Changes

#### Checks

- Stop with an error when a widened prose step excludes a file whose comments would then
  go unchecked
  ([aaea7e8](https://github.com/pawelad/cubert/commit/aaea7e85119a8ba4ec316ac9cbf74f0d08113afb))

### Features

#### Checks

- Read a project's frozen paths from a root hk-frozen.pkl, so every frozen step skips
  them
  ([9dc1e5f](https://github.com/pawelad/cubert/commit/9dc1e5f767c0159db7eaf5c5c96d416fa242629a))

#### Agent rules

- Fold a fix from mise run format into the commit it fixes, not a commit of its own
  ([1df7dbc](https://github.com/pawelad/cubert/commit/1df7dbc1fbafa5cc8c8076af5f62091c5d56974c))
- Mark finished work as "Done", so a do/skip call names only open work
  ([8d15468](https://github.com/pawelad/cubert/commit/8d15468618f447cee498c71d4328c9b5ba5764ca))
- Post unwrapped text to GitHub, so issue and PR bodies render without ragged line
  breaks
  ([ae7aea5](https://github.com/pawelad/cubert/commit/ae7aea5d1dafd7ef8b09b7191c6f8ca159bed6d9))

### Bug Fixes

#### Agent rules

- Review only the current branch's commits, not every commit missing from origin/main
  ([9890f6e](https://github.com/pawelad/cubert/commit/9890f6e00b670d81ce3bc983227715515d7c380b))

## [0.4.1] - 2026-11-27

### Bug Fixes

#### Checks

- Match the frozen-path loop by the shared list, so a renamed path no longer drops a
  project's excludes
  ([e1b5fbe](https://github.com/pawelad/cubert/commit/e1b5fbeae23ef9fe51d6139cbdbb7bf1611bd4bb))
- Print each comment error once when a project widens a prose glob
  ([6011402](https://github.com/pawelad/cubert/commit/6011402323b912334de08f48dd26f5d615702eda))

## [0.4.0] - 2026-11-26

### Breaking Changes

#### Template

- Update .config/biome.json and .config/dprint.json, which template:update skipped as
  project-owned
  ([ec93303](https://github.com/pawelad/cubert/commit/ec9330339aab9388acda5d31711350d114a73f6f))

### Features

#### Checks

- Fail when a project file task has the same name as a shared task, which mise skips
  with no warning
  ([faf80e2](https://github.com/pawelad/cubert/commit/faf80e27f00548ed2df1441d9ff0d3964ee00850))

#### Tasks

- Keep the tools in UPGRADE_EXCLUDE at their versions in mise run upgrade
  ([5ca9ddd](https://github.com/pawelad/cubert/commit/5ca9ddd3338f20175d9cb5d7e936363b27675ce4))
- Skip every hk step with no fix command in mise run format, not only tsc
  ([b667eb6](https://github.com/pawelad/cubert/commit/b667eb67ba8887170a3d0d254f0ba8bacfc99c59))

### Bug Fixes

#### Checks

- Run each comment-only prose step after its full-file step, so a widened glob no longer
  rewrites one file twice in parallel
  ([af1b0a1](https://github.com/pawelad/cubert/commit/af1b0a180e9a8e4b27575d9180a2a7253a94265e))

#### Tasks

- Keep mise run upgrade to the project's tools, so it no longer bumps the global mise
  config
  ([fa21d75](https://github.com/pawelad/cubert/commit/fa21d757174a925391f51d6d01c37bdad2c2d47d))

## [0.3.0] - 2026-11-26

### Breaking Changes

#### Ansible

- Install exactly the pinned collections, and skip Galaxy when they already match
  ([98d0c67](https://github.com/pawelad/cubert/commit/98d0c6795f1187e21eccaa52e58e56c6303307e8))

### Features

#### Checks

- Skip a line that ends in spellchecker:disable-line in the British English and em dash
  rules
  ([297fa5a](https://github.com/pawelad/cubert/commit/297fa5a0fc02627bbcc6a443dda877e73b09d6c5))

### Bug Fixes

#### Checks

- Allow unpinned apk packages in Dockerfiles, as hadolint already allows apt ones
  ([de3ae8e](https://github.com/pawelad/cubert/commit/de3ae8e24a23a3fc495fe7c782342040e396359c))
- Show super.exclude in the hk.pkl example for changing a shared step
  ([2a723a5](https://github.com/pawelad/cubert/commit/2a723a5aea1bc34179b9ce7f78533a9b10860306))

#### Ansible

- Gitignore ansible-lint's .ansible cache, which hk otherwise checked as project code
  ([7cc78a9](https://github.com/pawelad/cubert/commit/7cc78a97fec2465e04b814b3b242a8c2f776b92e))
- Run ansible-lint offline, so a lint no longer downloads the collections from Galaxy
  ([91a49dd](https://github.com/pawelad/cubert/commit/91a49dd7f474e1ddbb25557416d3708c73c9cbee))

## [0.2.2] - 2026-11-26

### Features

#### Checks

- Fail when a Dockerfile ARG `<TOOL>_VERSION` default drifts from its mise.toml pin
  ([1068482](https://github.com/pawelad/cubert/commit/10684824e643b2216e4f459e962f003cab2e6fc6))

#### Agent rules

- Ask before writing an OpenSpec change proposal
  ([ac938e9](https://github.com/pawelad/cubert/commit/ac938e993e7b11ae022b92366ba930629365573f))

### Bug Fixes

#### Checks

- Check plain files that share a module name, such as copies of a shared module
  ([d913c72](https://github.com/pawelad/cubert/commit/d913c72f3020c67a86d6e1aa4bc7843a722eff02))

#### Release

- Code-quote placeholders such as `<area>` in changelog entries, which GitHub drops as
  HTML tags
  ([a3b08cd](https://github.com/pawelad/cubert/commit/a3b08cd86694af6f0fe36f0207bd4accc64a2444))

## [0.2.1] - 2026-11-25

### Bug Fixes

#### CI

- Stop uv warning that a script has no lockfile in each CI check and test
  ([bf5b54e](https://github.com/pawelad/cubert/commit/bf5b54e4feee38cb955fbc4bc713fe85f02f3d3a))

## [0.2.0] - 2026-11-25

### Features

#### Checks

- Let a project check whole files of a type for em dashes and British spelling
  ([e32a7c8](https://github.com/pawelad/cubert/commit/e32a7c8395e55593b9429bc7fff2fcd24a3a6250))
- Load a root .betterleaks.toml, so a project can allowlist a path or a pattern
  ([056425a](https://github.com/pawelad/cubert/commit/056425a6c59c75e695adfd3103396a0565d0a6fd))

#### CI

- Skip the check and test tasks in CI_CHECK_SKIP, and give Ansible a throwaway vault
  password in CI
  ([831e109](https://github.com/pawelad/cubert/commit/831e109a7438594ccc31f6cb805d7625c4924aa2))
- Mark where a project adds keys to each shared Dependabot entry
  ([3d87263](https://github.com/pawelad/cubert/commit/3d8726334496ca112e307a5386164ac98019f9f1))
- Skip install in ci:check when CI_CHECK_SKIP_INSTALL is set
  ([55c5a7f](https://github.com/pawelad/cubert/commit/55c5a7ff0af4ff1da8c1a6678ca35b87af372a92))
- Lock project workflow actions in a generated actions.lock
  ([ba7a689](https://github.com/pawelad/cubert/commit/ba7a689bcf07d7d2cfb3f0c8b9a79a6731f1c43c))

#### Tasks

- Replace a project post-checkout hook with hooks:install --replace, and keep a backup
  ([09d13db](https://github.com/pawelad/cubert/commit/09d13db94be5cafa45c00ecd6c3be15f0847beee))
- List each cubert-gap marker after template:update
  ([7d12736](https://github.com/pawelad/cubert/commit/7d12736fae3383531ad00d103872e6c57be67517))

#### Release

- Confirm the push with gum when it is installed
  ([c4f5c73](https://github.com/pawelad/cubert/commit/c4f5c73ff999d626a97c7f562020c13a308180ad))
- Let a changelog area set its heading, such as ci:CI
  ([1c0f6d3](https://github.com/pawelad/cubert/commit/1c0f6d359d09c1c28e6d2f6f1107c4f742a65d91))

#### Audit

- Skip the locks in AUDIT_DEPS_EXCLUDE, which app tasks audit with their own scanner
  ([2d013bc](https://github.com/pawelad/cubert/commit/2d013bc5b888c91e3816bcd004f1f81b123f383a))

#### OpenTofu

- Keep the R2 endpoint readable in redacted plan output
  ([19e675a](https://github.com/pawelad/cubert/commit/19e675a12574d18c3df4ced3d297a75c956b3c00))

#### OpenSpec

- Add openspec_changes_tracked, which ignores OpenSpec changes and links them into
  worktrees
  ([cfa8439](https://github.com/pawelad/cubert/commit/cfa8439d596d7d4f73bef620850162c41c22f051))

#### Template

- Mark each workaround for a cubert gap, and remove it after an update
  ([1830b62](https://github.com/pawelad/cubert/commit/1830b624e9eef42760929bb199f7810a47117c3f))

#### Agent rules

- Ask another provider's model to review the work on "final review"
  ([d1ceadb](https://github.com/pawelad/cubert/commit/d1ceadb6c863e7112cb80787191697e18dac4cf3))

### Bug Fixes

#### Checks

- Keep smart quotes in data files and strings, and fix them in prose and comments only
  ([20007b9](https://github.com/pawelad/cubert/commit/20007b9d85c4fc468464a668b4dd36f2c901eb6b))
- Make mypy check a plain file for the Python that ruff's per-file-target-version gives
  it
  ([8ccceac](https://github.com/pawelad/cubert/commit/8ccceac0d31e9088fac27ee9323a9bcdad8b6a35))
- Leave PEP 723 metadata blocks out of the comment-length prose count
  ([6428c9f](https://github.com/pawelad/cubert/commit/6428c9fbb0ba7510ee379472f9d9f0b8237a7823))
- Skip MAC addresses and PEM blocks in typos
  ([563e328](https://github.com/pawelad/cubert/commit/563e328e56fb27f248fa73a055fa49296fae195d))
- Make Biome leave Markdown and YAML to dprint, which Biome 2.6 started to format
  ([b820c3d](https://github.com/pawelad/cubert/commit/b820c3d234592973d90a32832cf8807f2daf2ed9))
- Name the pins check fix for a templated tool version, which mise.lock cannot verify
  ([38e3f3e](https://github.com/pawelad/cubert/commit/38e3f3e672c09952565c0ed40c0737620e0e3f2a))
- Skip hex IDs glued to a prefix in typos, such as Google Maps place IDs
  ([640822a](https://github.com/pawelad/cubert/commit/640822ad49139c314cf84fb070c2798c450c4053))
- Flag the British spelling of story, as in a floor of a building
  ([5b25778](https://github.com/pawelad/cubert/commit/5b2577833367fa93e9a8d6c2a0e8a313e4252e9c))

#### CI

- Install tools with mise-action v5, and give the installs a GitHub token against rate
  limits
  ([f4e100d](https://github.com/pawelad/cubert/commit/f4e100de13115d2f509ca050e79c5c9409d9a3f8))

#### Tasks

- Make setup add a missing required tool at its minimum when the newest allowed release
  is older
  ([7cef547](https://github.com/pawelad/cubert/commit/7cef5477dbce075e04078f0982ff2ffa2a067756))
- Make test run the suites when every `test:<area>` task is hidden
  ([279fff1](https://github.com/pawelad/cubert/commit/279fff167a48ccf5cc8a8497a62a1673a80e5316))
- Skip tsc in the format task only when hk.pkl defines a tsc step
  ([83aa3b9](https://github.com/pawelad/cubert/commit/83aa3b915d76ed625138237629159d95ad7c4e25))
- Make setup pin a seeded tool at its minimum when the newest allowed release is older
  ([9d9e756](https://github.com/pawelad/cubert/commit/9d9e7566c3ae9d7db035255be431d71ec9853953))
- Name setup and check in the template:update conflict message
  ([b410f98](https://github.com/pawelad/cubert/commit/b410f98bdcff81ec353b01d13949028eca209301))
- Pin a tool to its minimum when setup finds no release past the cutoff
  ([055b092](https://github.com/pawelad/cubert/commit/055b0922ab0dbc057bcf05203f420411afa3a10d))

#### Release

- Title each GitHub Release with its tag and unwrap its notes
  ([ec57464](https://github.com/pawelad/cubert/commit/ec5746431ecc8a99dce67782ee8a05e9fa63e55a))

#### Audit

- Retry a link that times out or fails with a server error, with growing waits
  ([48c6868](https://github.com/pawelad/cubert/commit/48c686836887e8f4d3ca24cb4fd9f82a0d53bb39))

#### OpenTofu

- Remove a partial state snapshot, and refuse a state with empty encrypted data
  ([bb49c62](https://github.com/pawelad/cubert/commit/bb49c62b93c24e0f021bbf4acfd753a4f5ab4cbf))
- Refuse to back up an OpenTofu state that is not encrypted
  ([ad91396](https://github.com/pawelad/cubert/commit/ad91396d093a7854b701cb8d3993392ed5d7d517))

#### Ansible

- Leave Ansible YAML to the yamllint step, which loads the project's rules
  ([deb1737](https://github.com/pawelad/cubert/commit/deb173758c8cd13192146ca54d860668d0bc6ffe))
- Stop seeding a .gitkeep in the Ansible directory, which came back after each delete
  ([c44bfe7](https://github.com/pawelad/cubert/commit/c44bfe7bc91253e0aa3bf4fbf5d73c54c053e367))

#### OpenSpec

- Wrap a long project description in openspec/config.yaml, which yamllint rejected
  ([dff9df3](https://github.com/pawelad/cubert/commit/dff9df34cd368026336169bc5be86d26be832c88))

#### Template

- Ignore OpenTofu crash logs, override files and .DS_Store in .gitignore
  ([9965949](https://github.com/pawelad/cubert/commit/99659495e25761a6d2a6bf0bfbe18a331ecf4000))
- Track .python-version even when a global gitignore hides it
  ([487eaa0](https://github.com/pawelad/cubert/commit/487eaa070cc91960433d53f8eaefb51265435c6e))
- Drop impeccable from gitignore, worktree setup and conventions
  ([d5036b7](https://github.com/pawelad/cubert/commit/d5036b71c2678db75b0974392f811c87ba0c5050))

#### Agent rules

- Unstage the paths after git commit -- `<paths>`, so a hook fix is not reverted
  ([1756b41](https://github.com/pawelad/cubert/commit/1756b41ca48e2e12f3c2c20dc3aabc65f5d711f2))
- Keep checkboxes out of OpenSpec workflow follow-up bullets
  ([019575e](https://github.com/pawelad/cubert/commit/019575ed68432f9c299671529992052f6df90f2a))
- Review the commits not yet on origin/main, so unpushed main counts
  ([234e8f8](https://github.com/pawelad/cubert/commit/234e8f82106d4673517873a9e4d1b19f7197a87d))

### Performance

#### CI

- Cache the OpenTofu providers and Ansible collections in the Check job
  ([44f85bb](https://github.com/pawelad/cubert/commit/44f85bb224b654263f627f79c3b171c9688dd475))

## [0.1.0] - 2026-11-22

Initial release.

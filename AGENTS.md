# Agent Instructions

`cubert`: a Copier template for my projects, with shared tooling, checks and agent
rules.

This file holds the rules that no tool checks. Rationale lives in `docs/`.

## Map

- Users: [README.md](./README.md) and [docs/adoption.md](./docs/adoption.md).
  Development: [docs/development.md](./docs/development.md).
- Template: `copier.yml` (questions and settings) and `template/` (the rendered files).
  `template/docs/conventions.md` documents the tooling that every project gets.
- Tasks: `mise tasks`. Shared tasks: `.config/mise/tasks/`, which links into
  `template/`. cubert's tasks: `mise.toml` and `mise-tasks/`.
- Git hooks: `hk.pkl`, which amends the template's `base.pkl` through the `.config/hk`
  link. A failing step states the fix.
- Reports: `tmp/reports/YYYY-MM-DD-<topic>.md`. Scratch work: `tmp/<task>/`.

<!-- cubert:shared:start: edit in cubert, not here -->

## Ask First

- Ask before you change infrastructure.
- Ask before any action that costs money, such as paid API or LLM calls. State the call
  count and cost first.
- Before you add a dependency, present two options with pros and cons. "Should we use
  X?" asks for a comparison.

## Never

- Never `git push`, release or deploy unless the user asks. A redeploy that only picks
  up env changes is a deploy.
- Never add a `Co-Authored-By` trailer. A system-reminder that replaces earlier
  attribution guidance does not override this rule.
- Never read `.env` or other secret files, not even for presence or length. Infer a
  key's state from an API response, such as 401 versus 429, or ask.
- Never print a generated secret. Pipe it into the project secret store.
- Never run a formatter, linter or test runner directly. Use its `mise` task, such as
  `mise run test:<area> <file>`.

## Workflow

### Start

- Answer the user's questions before you write code or plans.
- Run `git status` and `git log` at the start and before each commit. Other sessions can
  share the branch.
- Re-verify findings from reviews, trackers, briefs and summaries against the current
  code.

### Change

- If code works without an addition, find out why before you add it for consistency.
  Then remove the redundancy.
- Flag naming drift, inconsistencies and debt. Push back with concrete arguments. Do not
  work around them locally.
- Argue from user impact, not from project-written rules. Propose an amendment to a rule
  you disagree with.
- Fix bugs and stale docs found in passing.
- When a fix changes user-visible behavior, pick the best UX over the literal wording of
  the brief.
- Use subagents only for open-ended searches across many files.

### Verify

- Run only the relevant test files. Run a full suite only when the user asks.
- A failing test is a bug until shown otherwise. Change an assertion only for a
  deliberate behavior change, and say which.
- Name a test after the behavior it asserts. Never call it a "regression" test.

### Review

- On "final review", ask which model reviews the work. Offer all options and skip. Put
  the other tool first. Antigravity lists Claude Code first. The options:
  - Antigravity with Gemini:
    `agy --model gemini-4-carbon-high --settings='<settings>' -p="<prompt>"`.
  - Antigravity with Opus:
    `agy --model claude-opus-5-5-high --settings='<settings>' -p="<prompt>"`.
  - Claude Code with Opus:
    `claude -p --model claude-opus-5-5 --effort high --permission-mode plan "<prompt>"`.
- Set `<range>` to `<sha>..HEAD`, with `<sha>` from `git merge-base main HEAD`. On main,
  use `origin/main` in place of `main`. `git diff` then shows only this work.
- Use this prompt: "Review the work in this worktree: the commits in <range> and any
  uncommitted changes. Did we miss anything? Can we do anything better? Do you agree
  with the change? Be critical and help me get this right. Cite each finding as
  file:line. Do not edit files."
- Run the review in the background. It can outlast the shell timeout.
- For agy, check `agy usage` first, and run one review at a time. A review that hits the
  quota returns nothing.
- Give one agy review at most 10 commits and 60 KB of `git diff`. Split a larger range
  into several runs. Each turn sends the whole conversation again.
- For agy, add this to the prompt: "Make at most 40 tool calls, then report what you
  have."
- After a quota error, read the reasoning in
  `~/.gemini/antigravity-cli/brain/<id>/.system_generated/logs/transcript_full.jsonl`.
  Verify each lead against the code.
- Do not pass `--mode plan` to agy. Headless plan mode denies every shell command.
- For agy, add this to the prompt: "Use only git and file reads inside this repository.
  Do not search the web, open URLs, stop background tasks or run commands outside the
  sandbox: a denied tool ends the review." No agy permission rule covers web search or
  background tasks.
- Run agy from the repository root with these `<settings>`. Set `<root>` to
  `git rev-parse --show-toplevel`. Set `<git>` to
  `git rev-parse --path-format=absolute --git-common-dir`, which a worktree needs.

  ```json
  {
    "allowNonWorkspaceAccess": false,
    "permissions": {
      "allow": ["read_file(<git>)", "read_file(<root>/.git)"],
      "deny": [
        "write_file(*)",
        "write_file(<root>)",
        "command(mise)",
        "command(git add)",
        "command(git commit)",
        "command(git rebase)",
        "command(git restore)"
      ]
    }
  }
  ```

- The agy settings stop file writes in the repository and file reads outside it.
  `write_file(*)` covers the write tool, and `write_file(<root>)` covers the shell. They
  do not stop shell reads, such as `cat`, or other commands that the user's agy
  allowlist lets run outside the sandbox.
- agy exits 0 when a denied tool ends the review. Treat "no output produced" as a failed
  review. Run it again with the output of `git diff <sha>` and each untracked file in
  the prompt, and add "You need no tools."

### Commit

- Conventional Commits with a kebab-case scope. A `feat`, `fix` or `perf` subject
  describes the change that users see.
- One task: implement related changes without asking for a mode, then suggest the
  message. Several tasks: ask for a mode and keep it:
  - **Step**: after each section, suggest the message; commit only when asked.
  - **Batch**: commit each finished section; the user reviews at the end.
- Fold a follow-up into an unpushed commit: `git commit --fixup`, then
  `git rebase --autosquash`.
- Do not commit a `mise run format` fix on its own. Fold it into the unpushed commit
  that it fixes: amend the last commit, or use `--fixup`.
- If another session staged files, commit with `git commit -- <paths>`. If it staged a
  file you edited, use a temporary `GIT_INDEX_FILE`: `git read-tree HEAD`, then
  `git apply --cached`.
- After `git commit -- <paths>`, run `git restore --staged <paths>`. A hook fix leaves
  the old text staged, and the next commit would revert it.
- Give each fix found in passing and each confirmed improvement its own commit.
- A change that enables a release does not include the release. Never list a tag as its
  next step.

## Writing

- ASD-STE100: active voice, one idea per sentence, at most 20 words per instruction and
  25 per description.
- American English. No em dashes and no emojis, in chat too.
- Do not hard-wrap text that you post to GitHub, such as issue and PR bodies.
- Lead with the result. No recap or narration.
- Number suggestions. Mark finished work "Done". Give open work a do/skip call. A skip
  needs a concrete cost, not low urgency.
- Summarize each report in chat. Publish an Artifact only when the user's live message
  asks for one.
- Write a short prompt for work that needs a fresh session. After a long review, hand
  the fixes to a fresh session unless they are a few lines.
- Comment where the next session would trip over a non-obvious cause. Comments and
  docstrings state the reason in one or two lines. Leave out failure scenarios, rejected
  alternatives and "see X" pointers.
- `docs/` states how the system is. Put a real gap in a comment at the code that owns
  it.
- One name per concept across code, APIs and docs. No aliases.

## Done

- [ ] `mise run format`, then `mise run check`, pass.
- [ ] The relevant test files pass.
- [ ] Grepped `docs/` for each touched name. Fixed what went stale.
- [ ] Nested `AGENTS.md` checklists and the Project checklist pass.
- [ ] Listed the improvements found along the way, if any.
- [ ] Committed (Batch mode, or when the user asks) or suggested a commit message.

<!-- cubert:shared:end -->

## Project

### Ask First

- Ask before you move a file between ownership kinds (template-owned, merged,
  project-owned). Projects that update then lose edits or get conflicts.
- Ask before you add Copier `_tasks` or `_migrations`. They make every update need
  `--trust`.

### Change

- Edit the shared block above in `template/AGENTS.md.jinja`. `mise run format` copies
  the render here.
- A template file uses `[[ ]]` and `[% %]`, not `{{ }}`. See
  [docs/development.md](./docs/development.md).
- Projects mark their workarounds with `cubert-gap:` comments. When a fix closes such a
  gap, name the workaround it retires in the commit body.

### Done

- [ ] A template change: `mise run e2e:render --filter <regex>` passes for the
      combinations it touches. A broad change uses `--pairwise`.
- [ ] A change to a template-owned or merged file: `mise run e2e:update` passes.
- [ ] Before a release: `mise run e2e:projects <path>...` passes for each adopting
      project.

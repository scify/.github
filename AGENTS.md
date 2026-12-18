# AGENTS.md

Instructions for AI coding agents (Claude Code, Codex, Copilot, Cursor and
others). People read [README.md](README.md) first.

This repository holds the shared GitHub material of the SciFY organisation:
reusable workflows, composite actions, workflow templates, Dependabot templates
and the organisation's default community files. It is public. Agent skills live
in a different repository, `scify/scify-agent-tools`.

| Your task | Read |
| --- | --- |
| Add CI or security checks to **another** SciFY repository | [Part 1](#part-1-use-the-shared-workflows-in-another-repository) |
| Change **this** repository | [Part 2](#part-2-change-this-repository) |

## Part 1: Use the shared workflows in another repository

**Current release: `v0.3.1`.** Call every workflow with the commit SHA of the
release and the version in a comment: `@7b75965079d69c0f15249752c35a664bb5b12b5a # v0.3.1`. Get the SHA
with `git ls-remote https://github.com/scify/.github 'refs/tags/v0.3.1^{}'`.
The tags are annotated: use the SHA of the `^{}` line. Do not call a workflow
by tag or by `@main`.

| Repository type | Workflows to call | Template |
| --- | --- | --- |
| Laravel (has `artisan` and `composer.json`) | `laravel-ci.yml` and `security.yml` | `workflow-templates/laravel-ci.yml`, `workflow-templates/security.yml` |
| npm only (has `package.json`, no `composer.json`) | `node-ci.yml` and `security.yml` | `workflow-templates/node-ci.yml`, `workflow-templates/security.yml` |
| Other (PHP library, WordPress, static site) | `security.yml` only | `workflow-templates/security.yml`. A PHP library without `composer.lock` sets `composer-require-lockfile: false` |

A repository that deploys from a branch, for example `production`, also calls
`production-branch-guard.yml` from `workflow-templates/production-branch-guard.yml`.
Its required check is `guard / Production Branch Guard`.

A repository with Dependabot auto-merge calls `dependabot-auto-merge.yml` from
`workflow-templates/dependabot-auto-merge.yml`. It needs "Allow auto-merge" and
the required check `ci / CI`.

Follow the procedure in
[Adopt in an existing repository](.github/workflows/README.md#adopt-in-an-existing-repository).
The [workflow guide](.github/workflows/README.md) lists every input with its
default and example values. If you have the `scify-devops` Claude Code plugin,
the `/ci-setup` skill runs the same procedure.

Read these files from the release tag, not from `main`:

```bash
gh api 'repos/scify/.github/contents/workflow-templates/laravel-ci.yml?ref=v0.3.1' \
  -H 'Accept: application/vnd.github.raw'
gh api 'repos/scify/.github/contents/.github/workflows/README.md?ref=v0.3.1' \
  -H 'Accept: application/vnd.github.raw'
```

Rules that cause failures when you break them:

1. **Start from the template** and keep its triggers, `concurrency` and
   `permissions`. **Replace only CI and security workflows**; keep deployment,
   Dependabot auto-merge and other workflows. **Every input you set needs
   evidence**: a file and a line in the repository, for example a test suite in
   `phpunit.xml` or a script in `composer.json`. With no evidence, keep the
   default. Do not copy a recipe from the guide without that evidence. A value
   from the old workflow is evidence only if the shared workflow gives the same
   environment (for example, `pdo_mysql` from an old workflow with a MySQL
   service is not).
   **Check the test database first.** SQLite needs no input. For MySQL,
   MariaDB or PostgreSQL, set `database-image` to the version that production
   runs, with evidence (for example the old CI service or `.ddev/config.yaml`).
   The service user is `root`/`root`: `phpunit.xml` must not force
   `DB_USERNAME` or `DB_PASSWORD` (see the guide's "Environment and database").

2. **Workflows and actions by SHA.** Call a reusable workflow with
   `@7b75965079d69c0f15249752c35a664bb5b12b5a # v0.3.1`. The organisation requires every action in a step
   to be pinned by full commit SHA, also actions from `scify/.github`. Do not
   call `scify/.github/.github/actions/<name>@v0.3.1`: it fails. Use
   `security.yml` instead, which runs both actions. Copy the Dependabot
   template too: its `github-actions` version updates move the SHA to each new
   release.
3. **Run the target repository's own checks before you push.** Its formatters
   and linters also check the new workflow files. Then run
   `actionlint .github/workflows/*.yml`.
4. **The required check becomes `ci / CI`.** Tell the user to update the branch
   ruleset or branch protection. Do not change repository settings without the
   user's approval.
5. **Read the job logs.** A green job can mean that a step was skipped, for
   example "No package.json, skipping".
6. **Delete replaced files**: old CI or security workflows, and local copies of
   `scan-dev-configs` or `verify-npm-hardening`.

The npm rules that `security.yml` enforces are in the
[npm policy](.github/actions/verify-npm-hardening/README.md#policy), and the
Composer rules in the
[Composer policy](.github/actions/verify-composer-hardening/README.md#policy).
A PHP repository fails the check until its `composer.json` follows the policy.
Run `/composer-harden` from the `scify-devops` plugin first.

### Composer script names

SciFY Laravel apps and PHP packages use the same Composer script names. A
repository can add scripts, for example `dev` or `test:browser`, but keeps
these names for these jobs:

| Script | Runs |
| --- | --- |
| `setup` | The first setup. An app: `.env`, dependencies, app key, `npm ci`, build, Gitleaks and the pre-commit hook. A package: dependencies, Gitleaks and the hook |
| `analyse` | Static analysis: PHPStan, and `npm run types` when the repository has TypeScript |
| `lint:check` | Every style and lint check, without changes, then `@analyse` |
| `lint:fix` | The same tools in fix mode, then `@analyse`. Rector runs before Pint |
| `test` | The test suite, without browser tests |
| `test:coverage` | The test suite with coverage |

`lint:fix` must run every fixer whose check `lint:check` runs. Then
`lint:check` passes after `lint:fix`.

Set `coverage-file` (the Codecov upload) only in public repositories. In a
private repository, set `coverage: true` and a limit in `test-command`, for
example `vendor/bin/pest --coverage --min=80`.

In `laravel-ci.yml`, set `types-command: composer analyse`. Do not set
`lint-command: composer lint:check`: it includes `analyse`, so PHPStan runs
twice. Leave `lint-command` empty, because auto-detection runs Pint, Rector and
`npm run check`. Set it only when the repository has more linters, and then
list every lint tool without `analyse`.

## Part 2: Change this repository

### Layout

| Path | Contents |
| --- | --- |
| `.github/workflows/laravel-ci.yml`, `node-ci.yml`, `security.yml`, `production-branch-guard.yml`, `dependabot-auto-merge.yml` | Reusable workflows (`on: workflow_call`) |
| `.github/workflows/self-check.yml` | CI of this repository. Not reusable |
| `.github/workflows/README.md` | Workflow guide for callers |
| `.github/actions/scan-dev-configs/`, `verify-npm-hardening/`, `verify-composer-hardening/` | Composite actions that `security.yml` runs |
| `.github/actions/production-branch-guard/` | Composite action that `production-branch-guard.yml` runs |
| `workflow-templates/` | Starter workflows for the "New workflow" page, with `.properties.json` files |
| `templates/` | Dependabot templates that repositories copy |
| `scripts/` | Checker scripts that the self-check runs |
| `tests/fixtures/` | Sample projects for the smoke tests (see its README) |
| `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `ISSUE_TEMPLATE/`, `PULL_REQUEST_TEMPLATE.md`, `profile/` | Organisation defaults. GitHub applies them to every SciFY repository without its own copy |
| `tasks/` | Local notes. Git ignores this folder |

### Design rules

Keep these rules. Each one fixes a failure that happened.

1. **Scope.** Only content that is safe to publish. No secrets, hostnames or
   deployment workflows: deployment lives in private repositories.
2. **Pin every third-party action by full commit SHA**, with the version in a
   trailing comment: `uses: actions/checkout@<sha> # v7.0.1`.
3. **No tag-pinned own actions.** `security.yml` and `production-branch-guard.yml`
   check out this repository at `job.workflow_sha` and run the actions from
   `./.scify-github/...`. Do not change this to `scify/.github/.github/actions/<name>@<sha>`.
4. **No composite actions for setup in the CI workflows.** `laravel-ci.yml` and
   `node-ci.yml` share setup steps through YAML anchors (`&name` in the first
   job, `*name` in the others). A setup step changes in the first job only.
5. **Tolerant defaults.** An empty `*-command` input means auto-detect: a tool
   runs only when the repository has its config file.
6. **No `${{ }}` inside `run:`.** Pass inputs through `env:` and run custom
   commands with `bash -c "$VAR"`.
7. **`shell: bash` runs with `-e -o pipefail`.** `x=$(grep ...)` stops the step
   when grep finds nothing. Add `|| true` where no match is a valid result.
8. **Every input description ends with example values.** The guide documents
   every input and default. `scripts/check-workflow-docs.py` fails otherwise.
9. **Templates list every input**, commented out, with the extra indentation
   after the `#` (`#   input: value`), so Prettier in a caller repository does
   not move them.
10. **Every internal reference names the same release.** Examples and
    templates show `@<commit-sha> # vX.Y.Z`, with the SHA of the release once
    it is tagged. `scripts/check-internal-refs.py` fails otherwise.
11. **Every check needs a case that must fail.** The `security-actions` job runs
    each action on a broken fixture and expects a failure.
12. **Write documentation in ASD-STE100 Simplified Technical English**: active
    voice, short sentences, one instruction per sentence.

### Check your change locally

The `Self-check` workflow runs these on every pull request. Run them before you
push:

```bash
actionlint .github/workflows/*.yml   # needs shellcheck on PATH for the run: scripts
python3 scripts/shellcheck-actions.py
python3 scripts/check-workflow-docs.py
python3 scripts/check-internal-refs.py   # needs network: reads the release tag
```

The smoke tests (the fixtures in `tests/fixtures/`) run only on GitHub. Open a
pull request and read the logs of the jobs that your change affects.

### Release

Releases follow [Versioning](README.md#versioning) in the README:

1. Merge to `main` and wait for a green `Self-check`.
2. Tag an immutable, annotated release, for example `v0.3.1`. Do not create
   or move short tags such as `v0.3`. The old short tags `v0.1` and `v0.2`
   stay where they are until no caller uses them. The ruleset
   `protect-release-tags` allows tags only for organisation owners.
3. Publish GitHub release notes for the new tag. Name every change that a
   caller must make, because Dependabot links these notes in its pull request.
4. On `main`, point every internal reference to the new release: the version
   in each `# vX.Y.Z` comment, `?ref=` and raw URL, and the SHA from
   `git ls-remote https://github.com/scify/.github 'refs/tags/vX.Y.Z^{}'`.
   `scripts/check-internal-refs.py` checks the SHA against the tag. This
   change needs no release.

Changes to documentation, templates or fixtures only need no release. GitHub
reads templates from `main`.

### Commits and pull requests

- One logical change per commit. The subject is an imperative sentence of at
  most 72 characters.
- Do not add AI attribution lines (`Co-Authored-By`, "Generated with").
- Pull request descriptions explain what changed and why. Do not add a "Test
  plan" section.

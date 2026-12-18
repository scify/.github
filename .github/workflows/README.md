# Reusable workflows

This folder holds the reusable workflows that SciFY repositories call for CI,
security checks and branch guards. This guide explains how to call each workflow
from your application, which inputs it accepts, and how to solve common problems.

| Workflow | Use it for |
| --- | --- |
| [`laravel-ci.yml`](#laravel-ci) | CI for Laravel applications |
| [`node-ci.yml`](#node-ci) | CI for npm-only applications (Vue, React, TypeScript SPAs) |
| [`security.yml`](#security) | Secret, dev tool config, npm hardening and dependency audit checks for any repository |
| [`production-branch-guard.yml`](#production-branch-guard) | Pull requests into a deploy branch, for example `production`, only from allowed branches such as `main` |
| [`dependabot-auto-merge.yml`](#dependabot-auto-merge) | Auto-merge of Dependabot minor and patch updates after the required checks pass |

Each workflow file also starts with a comment block that shows a full example call.
`self-check.yml` is the CI of this repository. Do not call it.

**Read this first** (people and AI coding agents). To add these workflows to a
repository, follow [Adopt in an existing repository](#adopt-in-an-existing-repository).
These six rules prevent the common mistakes:

1. **Start from a template** in [`workflow-templates/`](../../workflow-templates).
   It sets the triggers, `concurrency` and `permissions`. Do not write the
   caller file from scratch.
2. **Pin the release by SHA.** Call each workflow with the commit SHA of a
   release and the exact version in a comment: `@be08dd6aeafbc55ecd46febd29075a973aa055c1 # v0.3.2`. Get
   the SHA with `git ls-remote https://github.com/scify/.github 'refs/tags/v0.3.2^{}'`.
   The tags are annotated: use the SHA of the `^{}` line. Dependabot opens a
   pull request for each new release.
3. **Replace only CI and security workflows.** Keep every other workflow, for
   example deployment, Dependabot auto-merge or release workflows.
4. **Every input you set needs evidence.** Find a file and a line in the
   repository that justify the value: the database in `phpunit.xml`, a script
   in `composer.json` or `package.json`, a step in the old workflow. With no
   evidence, leave the input commented out, so the default applies. Do not copy
   a recipe from this guide without that evidence. A value from the old
   workflow is evidence only if the shared workflow gives the same
   environment: for example, `pdo_mysql` from an old workflow with a MySQL
   service is not.
5. **Check the test database first.** Read `phpunit.xml`, then `.env.testing`
   or `.env.example`. SQLite needs no setting. For MySQL, MariaDB or
   PostgreSQL, set `database-image`. See
   [Environment and database](#environment-and-database) before you continue.
6. **Verify.** Run the repository's own checks, open a pull request, and read
   the job logs. The required check becomes `ci / CI`.

AI coding agents: [`AGENTS.md`](../../AGENTS.md) at the repository root has
more rules. SciFY developers with the `scify-devops` Claude Code plugin can run
`/ci-setup`, which follows the same procedure.

## Contents

- [How a call works](#how-a-call-works)
- [Adopt in an existing repository](#adopt-in-an-existing-repository)
- [Laravel CI](#laravel-ci)
- [Node CI](#node-ci)
- [Security](#security)
- [Production branch guard](#production-branch-guard)
- [Dependabot auto-merge](#dependabot-auto-merge)
- [Troubleshooting](#troubleshooting)

## How a call works

Your repository keeps a short workflow file. That file calls a workflow from
this folder as a job:

```yaml
# .github/workflows/ci.yml in your repository
name: CI

on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read

concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true

jobs:
  ci:                                                     # caller job id
    uses: scify/.github/.github/workflows/laravel-ci.yml@be08dd6aeafbc55ecd46febd29075a973aa055c1 # v0.3.2
    with:                                                 # inputs
      php-version: '8.4'
    secrets:                                              # secrets, only when the workflow declares them
      CODECOV_TOKEN: ${{ secrets.CODECOV_TOKEN }}
```

Rules that apply to every workflow here:

- **Workflows and actions by SHA.** Call the reusable workflows with the
  commit SHA of a release, not a tag and not `@main`:
  `@be08dd6aeafbc55ecd46febd29075a973aa055c1 # v0.3.2`. A SHA cannot move, so the caller runs exactly the
  code it pinned. Dependabot updates the SHA and the comment for each release,
  when the repository's `dependabot.yml` has version updates for
  `github-actions` (see the [Dependabot templates](../../templates)). The
  organisation also requires every action in a step (`steps: - uses:`) to be
  pinned by full commit SHA. This includes actions from `scify/.github`, so
  `scify/.github/.github/actions/<name>@v0.3.2` fails. A `v0.x` release can
  change inputs, so read the release notes in each Dependabot pull request.
- **Your file owns the triggers.** `on:`, `concurrency:` and `permissions:` go in
  your file. The shared workflow only defines the jobs.
- **Inputs have defaults.** Set only the inputs that you want to change. A
  misspelled input fails the run with "input is not defined". Run
  [`actionlint`](https://github.com/rhysd/actionlint) locally to catch it early.
- **Pass secrets explicitly.** A called workflow sees only the secrets that you
  pass under `secrets:`. You can also use `secrets: inherit`, but explicit
  mapping shows what the workflow receives.
- **Check names.** GitHub names each check `<caller job id> / <job name>`. With
  the job id `ci`, the CI workflows report `ci / Static checks`, `ci / CI` and
  so on.

### Start from a template

The workflows have starter templates: SciFY Laravel CI, SciFY Node CI and SciFY
Security. Each template lists every input with its default and example values.

1. Open your repository's **Actions** tab and click **New workflow**.
2. Under "By SciFY", pick **SciFY Laravel CI**, **SciFY Node CI** or **SciFY Security**.
3. Uncomment and change only the inputs that you need.
4. Commit the file.

You can also copy [`laravel-ci.yml`](../../workflow-templates/laravel-ci.yml),
[`node-ci.yml`](../../workflow-templates/node-ci.yml) or
[`security.yml`](../../workflow-templates/security.yml) from `workflow-templates/`
by hand. Replace `$default-branch` with `main`.

### The CI model

`laravel-ci.yml` and `node-ci.yml` work the same way:

- **Parallel jobs.** Static checks, tests and (for Node) the build run in
  parallel. Browser tests are an opt-in job.
- **Auto-detect or command.** Each `*-command` input has two modes. When it is
  empty, the workflow runs only the tools that your repository is configured
  for. When you set it, the workflow runs your command instead. The command runs
  in bash, so `&&` and quotes work.
- **Coverage.** Setting `coverage-file` turns on the Codecov upload. Your test
  command must write that file. Use Codecov only in public repositories: the
  free Codecov plan gives PR feedback to one person in private repositories,
  and every service with access to private code adds risk. In a private Laravel
  repository, set `coverage: true` and let the test command enforce a limit,
  for example `vendor/bin/pest --coverage --min=80`.
- **One required check.** The last job, `CI`, is green when no other job failed
  or was cancelled. A skipped job counts as green. In branch protection,
  require only `ci / CI`. When you add or remove jobs later, the rule stays the
  same.

## Adopt in an existing repository

Use this procedure when a repository already has its own CI or security
workflows. It applies to people and to AI coding agents.

1. **Read what the repository runs today.** Read `.github/workflows/*.yml`,
   `.github/actions/*`, the `scripts` in `composer.json` and `package.json`,
   the test suites in `phpunit.xml`, `tmpDir` in `phpstan.neon`,
   `cacheDirectory` in `rector.php`, and the files `.env.testing`, `.nvmrc`
   and `.npmrc`.
2. **Choose the workflows.** A Laravel application uses `laravel-ci.yml` and
   `security.yml`. An npm-only application uses `node-ci.yml` and
   `security.yml`.
3. **Start from the template at the release tag.** For example:

   ```bash
   gh api 'repos/scify/.github/contents/workflow-templates/laravel-ci.yml?ref=v0.3.2' \
     -H 'Accept: application/vnd.github.raw' > .github/workflows/ci.yml
   ```

   Replace `$default-branch` with the default branch, for example `main`.
4. **Map each existing command to an input.** Keep the repository's own
   commands where they exist, for example `types-command: composer analyse`. Leave
   an input commented out when its default already does the same thing. Set an
   input only with evidence (a file and a line): for example, `browser-tests`
   needs a browser test suite in `phpunit.xml`, and `php-extensions` follows
   the database that the tests use.
5. **Remove only what the shared workflows replace.** Delete the old CI and
   security workflow files and every local copy of `scan-dev-configs` or
   `verify-npm-hardening`. Keep every other workflow, for example deployment,
   Dependabot auto-merge or release workflows. A local Dependabot auto-merge
   workflow can move to the shared one later: see
   [Dependabot auto-merge](#dependabot-auto-merge).
6. **Run the repository's own checks on the new files.** Run its formatters and
   linters, for example `npm run check` or `composer lint:check`, and
   `actionlint .github/workflows/*.yml`.
   The templates run on pushes to the default branch and on pull requests.
   If the old workflow ran on every push to every branch, tell the team: a
   branch without a pull request no longer gets CI.
7. **Open a pull request.** Every `ci / ...` and `security / ...` check must
   pass. Open the job logs and confirm that the expected steps ran.
8. **Update the required check.** In the branch ruleset or branch protection,
   require `ci / CI` instead of the old check name. Do this together with the
   merge.
9. **Check the first run on the default branch** after the merge.

### Pitfalls

| Pitfall | What happens | Do this |
| --- | --- | --- |
| An action from `scify/.github` pinned by tag | The run fails: the organisation requires actions pinned by SHA | Call `security.yml`, which loads its actions by itself. For a direct use, pin the action by SHA |
| A reusable workflow called by tag or branch, for example `@v0.3.2` or `@main` | A tag or a branch can move, so the caller runs code that it did not pin | Pin the release SHA with the version in a comment: `@be08dd6aeafbc55ecd46febd29075a973aa055c1 # v0.3.2` |
| A caller file written from scratch | Missing triggers, for example no CI on pull requests | Start from the template (step 3) |
| The repository's formatter does not run before the push | CI fails, for example Prettier on the new workflow file | Run the repository's own checks first (step 6) |
| A commented-out input under `# with:` | Prettier moves the comment, and the uncommented input no longer sits under `with:` | Keep the extra indentation after the `#`, as in the templates: `#   input: value` |
| Two inputs run the same tool | Double run time, for example `lint-command: composer lint:check`, which already includes `analyse` | Give each input a command that does not overlap with the others |
| Browser tests in `test-command` | They run in `Backend tests`, which has no browser, and fail | Exclude the browser suite, for example `--exclude-testsuite=Browser` |
| The required check still has the old name | Every new pull request waits for a check that never runs; Dependabot auto-merge stops | Require `ci / CI` (step 8) |
| A green job with nothing checked | For example "No package.json, skipping" | Read the job logs (step 7) |
| The tests need MySQL, MariaDB or PostgreSQL, and `database-image` is empty | The tests fail: no database server runs | Set `database-image`. See [Environment and database](#environment-and-database) |
| `phpunit.xml` forces `DB_USERNAME` or `DB_PASSWORD` (`force="true"`) | The tests cannot sign in to the service, which uses `root`/`root` | Remove `force="true"` from these two lines. See [Environment and database](#environment-and-database) |
| `storage/framework/views` is missing in a clean checkout | Tests fail in CI only with "Please provide a valid cache path.": your local folder exists, but git does not track it | Commit the folder with a `.gitignore` that ignores everything except itself, as the other `storage/` folders do |
| Old local copies of the actions stay | They drift and keep bugs that the shared copies fixed | Delete them (step 5) |

## Laravel CI

`laravel-ci.yml` runs static checks, backend tests and optional browser tests
for a Laravel application.

### Jobs

| Job | What it does |
| --- | --- |
| `Static checks` | Code style, lint and static analysis. See [auto-detection](#laravel-auto-detection). |
| `Backend tests` | Starts the database service when `database-image` is set. Builds the frontend assets (optional), runs `test-command`, then `npm run test` if `package.json` defines it. Uploads coverage when `coverage-file` is set. |
| `Browser tests` | Starts the database service when `database-image` is set. Builds the assets, installs Playwright Chromium (with its apt packages only when `playwright-system-deps` is `true`), runs `browser-test-command`. Runs only with `browser-tests: true`. |
| `CI` | Aggregate check. |

Every job starts with the same setup steps. They install PHP and Composer
dependencies, optionally Node.js and npm dependencies, and prepare `.env` and
`APP_KEY`. Every command runs inside `working-directory`.

### Inputs

| Input | Default | Example values |
| --- | --- | --- |
| `working-directory` | `.` | `backend`, `apps/api` (the folder with `composer.json`) |
| `php-version` | `'8.4'` | `'8.3'` |
| `php-extensions` | `mbstring, dom, fileinfo, intl, pdo_sqlite, sqlite3, gd, zip, bcmath` | `mbstring, intl, pdo_mysql, redis` |
| `env-file` | `''` (`.env.testing` if present, else `.env.example`) | `.env.testing`, `.env.ci` (relative to `working-directory`) |
| `database-image` | `''` (no service; SQLite needs none) | `mariadb:11.8`, `mysql:8.4`, `postgres:17` |
| `database-name` | `testing` | `app_test` (used only with `database-image`) |
| `frontend` | `true` | `false` for a repository without `package.json` |
| `build-frontend-for-tests` | `true` | `false` when tests do not need the Vite manifest |
| `node-version-file` | `.nvmrc` (relative to the repository root) | `backend/.nvmrc`, `package.json` |
| `lint-command` | `''` (auto-detect) | `vendor/bin/pint --test && vendor/bin/rector --dry-run && npm run check` |
| `types-command` | `''` (auto-detect) | `composer analyse` |
| `analysis-cache-paths` | `/tmp/phpstan` and `/tmp/rector_cached_files` | `.phpstan-cache` and `/tmp/rector` (one path per line; absolute, or relative to the repository root) |
| `test-command` | `php artisan test` | `php artisan test --parallel`, `vendor/bin/pest --exclude-testsuite=Browser` |
| `coverage` | `false` (no coverage driver, unless `coverage-file` is set) | `true` (PCOV without a Codecov upload, for `vendor/bin/pest --coverage --min=80`) |
| `coverage-file` | `''` (no coverage) | `coverage/clover.xml` (relative to `working-directory`; public repositories only, see [The CI model](#the-ci-model)) |
| `browser-tests` | `false` | `true` |
| `browser-test-command` | `vendor/bin/pest --testsuite=Browser` | `php artisan dusk` |
| `playwright-system-deps` | `false` (the runner's libraries are enough) | `true` when Chromium does not start for a missing library |

| Secret | Required | Purpose |
| --- | --- | --- |
| `CODECOV_TOKEN` | Only with `coverage-file` | Codecov upload token |

### Laravel auto-detection

When `lint-command` is empty, the `Static checks` job runs:

- `vendor/bin/pint --test` when `pint.json` exists
- `vendor/bin/rector --dry-run` when `rector.php` exists
- `npm run check`, or else `npm run lint`, when `frontend` is true and the script exists

When `types-command` is empty, it runs:

- `vendor/bin/phpstan analyse` when `phpstan.neon` or `phpstan.neon.dist` exists
- `npm run types`, or else `npm run type-check`, when `frontend` is true and the script exists

The job caches the PHPStan, Rector and Pint results, so later runs analyse only
the changed files. If `phpstan.neon` sets `tmpDir` or `rector.php` sets
`cacheDirectory`, set `analysis-cache-paths` to the same paths.

The automatic Pint step writes its cache to the runner's temporary folder. If
`lint-command` runs Pint, give Pint a cache file and add that file to
`analysis-cache-paths`. For example, set `"cache-file": ".pint.cache"` in
`pint.json`, and add `.pint.cache` to `analysis-cache-paths` and `.gitignore`.

### Environment and database

The `.env` file comes from `env-file`. An existing `.env` is kept. The action
then runs `php artisan key:generate`.

The database comes from your `phpunit.xml` and `.env` file.

**SQLite.** The Laravel default, SQLite in memory, needs nothing else. An SQLite
file also works. Leave `database-image` empty: `php-extensions` already has
`pdo_sqlite` and `sqlite3`.

**MySQL, MariaDB or PostgreSQL.** Set `database-image` to the server that
production uses, for example `mariadb:11.8`, `mysql:8.4` or `postgres:17`. The
`Backend tests` and `Browser tests` jobs then:

- start that image as a service on `127.0.0.1:3306` (MySQL, MariaDB) or
  `127.0.0.1:5432` (PostgreSQL), and wait until it is healthy,
- create the database `database-name` (default `testing`) and the user `root`
  with the password `root`,
- add `pdo_mysql` or `pdo_pgsql` to the PHP extensions,
- export `DB_HOST=127.0.0.1`, `DB_PORT`, `DB_DATABASE`, `DB_USERNAME=root`
  and `DB_PASSWORD=root` for every later step.

Laravel reads these variables before `.env`. Your `phpunit.xml` or `env-file`
still chooses `DB_CONNECTION` (`mysql`, `mariadb` or `pgsql`). A `<server>` line
or a `<env force="true">` line in `phpunit.xml` overrides the exported values.
So a forced `DB_DATABASE` must match `database-name`, and `DB_USERNAME` and
`DB_PASSWORD` must not be forced. The `Static checks` job has no database.

```yaml
jobs:
  ci:
    uses: scify/.github/.github/workflows/laravel-ci.yml@be08dd6aeafbc55ecd46febd29075a973aa055c1 # v0.3.2
    with:
      database-image: mariadb:11.8      # the version that production runs
      test-command: vendor/bin/phpunit
```

```yaml
jobs:
  ci:
    uses: scify/.github/.github/workflows/laravel-ci.yml@be08dd6aeafbc55ecd46febd29075a973aa055c1 # v0.3.2
    with:
      database-image: postgres:17       # the version that production runs
      database-name: test               # phpunit.xml forces DB_DATABASE=test
```

Every job also runs `php artisan key:generate`, which boots the application. If
the application reads the database while it boots (for example `Schema::hasTable()`
in a service provider), every job fails without a database. Commit a
`.env.testing` that uses SQLite, so that the boot works.

### Laravel recipes

Minimal call, for a standard Laravel application with Pint, PHPStan and Vite:

```yaml
jobs:
  ci:
    uses: scify/.github/.github/workflows/laravel-ci.yml@be08dd6aeafbc55ecd46febd29075a973aa055c1 # v0.3.2
```

API without a frontend:

```yaml
jobs:
  ci:
    uses: scify/.github/.github/workflows/laravel-ci.yml@be08dd6aeafbc55ecd46febd29075a973aa055c1 # v0.3.2
    with:
      frontend: false
```

Composer scripts for the checks, Pest with a coverage limit, and browser tests.
Use this recipe only when the repository has each of these: the Composer
scripts and a Pest browser suite (`pestphp/pest-plugin-browser` and a
`Browser` test suite). Leave `lint-command` empty: auto-detection runs Pint,
Rector and `npm run check`. Do not use `composer lint:check` there: it includes
`analyse`, so PHPStan runs twice:

```yaml
jobs:
  ci:
    uses: scify/.github/.github/workflows/laravel-ci.yml@be08dd6aeafbc55ecd46febd29075a973aa055c1 # v0.3.2
    with:
      types-command: composer analyse
      analysis-cache-paths: |
        .phpstan-cache
        /tmp/rector
      test-command: vendor/bin/pest --exclude-testsuite=Browser --parallel --coverage --min=80
      coverage: true
      browser-tests: true
```

Exclude the browser suite from `test-command` when you turn on `browser-tests`.
Otherwise the browser tests also run in the `Backend tests` job, which has no
browser.

## Node CI

`node-ci.yml` runs static checks, unit tests, the build and optional Playwright
tests for an npm-only application.

### Jobs

| Job | What it does |
| --- | --- |
| `Static checks` | Runs `lint-command` and `types-command`, or the npm scripts. See [auto-detection](#node-auto-detection). |
| `Unit tests` | Runs `test-command`, or `npm run test` if it exists. Uploads coverage when `coverage-file` is set. |
| `Build` | Runs `build-command`. |
| `Browser tests` | Installs the Playwright browsers, runs `build-command`, then `browser-test-command`. Runs only with `browser-tests: true`. |
| `CI` | Aggregate check. |

Every job installs Node.js and runs `npm ci`. Every command runs inside
`working-directory`.

### Inputs

| Input | Default | Example values |
| --- | --- | --- |
| `node-version-file` | `.nvmrc` (relative to the repository root) | `frontend/.nvmrc`, `package.json` |
| `node-version` | `''` | `'22'`, `'lts/*'`. Takes precedence over `node-version-file` |
| `working-directory` | `.` | `frontend`, `apps/web` |
| `lint-command` | `''` (auto-detect) | `npm run lint -- --max-warnings=0` |
| `types-command` | `''` (auto-detect) | `npx tsc --noEmit`, `npx vue-tsc --noEmit` |
| `test-command` | `''` (auto-detect) | `npx vitest run --coverage --coverage.reporter=lcov` |
| `coverage-file` | `''` (no coverage) | `coverage/lcov.info`, relative to `working-directory` (public repositories only, see [The CI model](#the-ci-model)) |
| `build-command` | `npm run build` | `npm run build -- --mode staging` |
| `browser-tests` | `false` | `true` |
| `browser-test-command` | `npx playwright test` | `npm run test:e2e` |
| `playwright-browsers` | `chromium` | `chromium firefox webkit` (space-separated) |

| Secret | Required | Purpose |
| --- | --- | --- |
| `CODECOV_TOKEN` | Only with `coverage-file` | Codecov upload token |

### Node auto-detection

When an input is empty, the job runs the first npm script that `package.json` defines:

| Input | Scripts, in order |
| --- | --- |
| `lint-command` | `check`, `lint` |
| `types-command` | `types`, `type-check` |
| `test-command` | `test` |

When no script matches, the step prints a message and passes.

### Node recipes

Minimal call, for an application with `lint`, `type-check`, `test` and `build` scripts:

```yaml
jobs:
  ci:
    uses: scify/.github/.github/workflows/node-ci.yml@be08dd6aeafbc55ecd46febd29075a973aa055c1 # v0.3.2
```

Application in a subfolder, with Vitest coverage and Playwright on two browsers:

```yaml
jobs:
  ci:
    uses: scify/.github/.github/workflows/node-ci.yml@be08dd6aeafbc55ecd46febd29075a973aa055c1 # v0.3.2
    secrets:
      CODECOV_TOKEN: ${{ secrets.CODECOV_TOKEN }}
    with:
      working-directory: frontend
      node-version-file: frontend/.nvmrc
      test-command: npx vitest run --coverage --coverage.reporter=lcov
      coverage-file: coverage/lcov.info
      browser-tests: true
      playwright-browsers: chromium firefox
```

If your Playwright configuration starts a preview server, `build-command` has
already built the application when the browser tests start.

## Security

`security.yml` runs five checks in one job, `Security`, so the pull request
shows one check: `security / Security`. GitHub bills each job by the started
minute, and each check takes seconds. One job costs 1 minute a run, where a job
per check would cost 5. Every check runs even when an earlier check fails, and the job
fails if any check failed. The name of each step starts with its check, for
example `Secrets: run Gitleaks`. The last step, `Summary`, writes the result of
each check to the run summary: open the run to see which check failed. Each check runs only when the
repository has the matching files. So the same call works for Laravel,
npm-only and PHP-only repositories.

| Check (step name prefix) | What it checks |
| --- | --- |
| `Secrets` | Committed `.env` files anywhere in the repository, and Gitleaks. On a pull request, Gitleaks scans only the pull request's commits. On push and schedule, it scans the full git history. Examples, `.env.testing`, `.env.ci` and templates (`.dist`, `.sample`, `.template`, `.tpl`, `.j2`, `.jinja`, `.jinja2`) are allowed |
| `Dev tool configs` | Script files and suspicious commands in `.vscode`, `.claude`, `.cursor`, `.idea` and `.ddev`. See [`scan-dev-configs`](../actions/scan-dev-configs/README.md) |
| `npm supply chain hardening` | `.npmrc` settings and lockfile. See [`verify-npm-hardening`](../actions/verify-npm-hardening/README.md) |
| `Composer supply chain hardening` | `composer.json` settings (Composer 2.11 constraint, cooldown, plugins, TLS, abandoned packages), `composer.lock`, and bypass flags or `composer update` in the files of `working-directory`. See [`verify-composer-hardening`](../actions/verify-composer-hardening/README.md) |
| `Dependency audit` | `composer audit --locked` (`config.policy.abandoned.audit` in `composer.json` decides about abandoned packages) and `npm audit` against the lock files. No install is needed. `npm audit` runs on the Node.js version from `.nvmrc`, so `engines` and `devEngines` in `package.json` apply |

| Input | Default | Example values |
| --- | --- | --- |
| `working-directory` | `.` | `frontend`, `apps/web`. The npm hardening and audit checks run there |
| `php-version` | `'8.4'` | `'8.3'` |
| `gitleaks-full-history` | `false` (pull requests scan their own commits) | `true` (every run scans the full history) |
| `npm-min-release-age` | `'7'` | `'14'` (days; 7 or more) |
| `npm-audit-level` | `high` | `low`, `moderate`, `critical` |
| `npm-audit-omit-dev` | `false` (audit all dependencies) | `true` (audit only the production dependencies, `npm audit --omit=dev`) |
| `node-version-file` | `''` (the `.nvmrc` in `working-directory` when it exists, else the Node.js of the runner) | `.nvmrc`, `frontend/.nvmrc`, `package.json` |
| `strict-dev-configs` | `false` (warn only) | `true` (fail on suspicious commands) |
| `composer-library` | `false` | `true` for a PHP library. It has no `composer.lock` and tests with `composer update`, so the Composer hardening check skips rules 3 (cooldown), 7 (lock file) and 8 (`composer update`). The dependency audit has nothing to read and is skipped |
| `allowed-dev-scripts` | `''` (no scripts allowed) | `.claude/hooks/*.sh` (one glob per line; `*` also matches `/`) |

Run it on pull requests and once a week. The weekly run finds new advisories
for dependencies that did not change.

The weekly run also scans the full git history with Gitleaks, so it finds a
secret that reached `main` without a pull request.

In a public repository, GitHub disables scheduled workflows after 60 days
without repository activity, and it sends only an email. After a quiet period,
check the **Actions** tab and enable the workflow again:

```yaml
# .github/workflows/security.yml in your repository
name: Security

on:
  pull_request:
  schedule:
    - cron: '0 11 * * 1'

permissions:
  contents: read

jobs:
  security:
    uses: scify/.github/.github/workflows/security.yml@be08dd6aeafbc55ecd46febd29075a973aa055c1 # v0.3.2
```

When a dev tool has an advisory without a fixed release, for example `braces`
through `stylelint`, audit only the production dependencies. The dev tools do
not reach the production assets. Use this only when no fix exists, and check
the dev dependencies again when a fix appears:

```yaml
jobs:
  security:
    uses: scify/.github/.github/workflows/security.yml@be08dd6aeafbc55ecd46febd29075a973aa055c1 # v0.3.2
    with:
      npm-audit-omit-dev: true
```

When your repository keeps hook scripts in `.claude/hooks/`, review them and allow them:

```yaml
jobs:
  security:
    uses: scify/.github/.github/workflows/security.yml@be08dd6aeafbc55ecd46febd29075a973aa055c1 # v0.3.2
    with:
      allowed-dev-scripts: |
        .claude/hooks/*.sh
```

## Production branch guard

`production-branch-guard.yml` protects a branch that deploys, for example
`production`. It fails a pull request into that branch unless the pull request
comes from an allowed branch of the same repository. A pull request from a fork
always fails, also when its branch is named `main`.

| Job | What it checks |
| --- | --- |
| `Production Branch Guard` | The source branch of the pull request matches one of the `allowed-branches` globs, and the source repository is the repository of the pull request |

| Input | Default | Example values |
| --- | --- | --- |
| `allowed-branches` | `main` | `main` and `hotfix/*`, one glob per line. `*` also matches `/`. Each line is one glob; `\|` is not an "or" |

The guard is useful only with a branch ruleset. In the ruleset of the protected
branch:

1. Require a pull request before merging.
2. Require the status checks `ci / CI` and `guard / Production Branch Guard`.
3. Block force pushes and deletion.

Without the ruleset, a person can push to the branch directly, and the guard
never runs.

The caller uses `pull_request_target`, not `pull_request`. GitHub runs the
caller file from the default branch, so a pull request cannot change the check
that it must pass. The guard checks out only `scify/.github` and compares
names. Do not add a checkout of the pull request code to the caller.

```yaml
# .github/workflows/production-branch-guard.yml in your repository
name: Production Branch Guard

on:
  pull_request_target:
    branches: [production]
    # edited: a pull request whose base changes to production.
    types: [opened, synchronize, reopened, edited]

permissions:
  contents: read

jobs:
  guard:
    uses: scify/.github/.github/workflows/production-branch-guard.yml@be08dd6aeafbc55ecd46febd29075a973aa055c1 # v0.3.2
```

To allow hotfix branches as well as `main`:

```yaml
jobs:
  guard:
    uses: scify/.github/.github/workflows/production-branch-guard.yml@be08dd6aeafbc55ecd46febd29075a973aa055c1 # v0.3.2
    with:
      allowed-branches: |
        main
        hotfix/*
```

A hotfix branch can bring code that `main` does not have. After the merge,
merge the protected branch back into `main`.

## Dependabot auto-merge

`dependabot-auto-merge.yml` turns on GitHub auto-merge for Dependabot pull
requests with a semver-minor or semver-patch update. GitHub merges the pull
request when the required checks pass. A major update, or an update of unknown
type, waits for a person.

| Job | What it does |
| --- | --- |
| `Dependabot Auto-Merge` | Runs only for a pull request that `dependabot[bot]` opens from a branch of the same repository. It reads the update type, approves the pull request if `approve` is set, and turns on auto-merge |

| Input | Default | Example values |
| --- | --- | --- |
| `approve` | `false` | `true` when the ruleset of the default branch requires an approving review |

Before you add the caller, set up the repository:

1. Turn on **Allow auto-merge** (Settings → General).
2. In the ruleset of the default branch, require the status check `ci / CI`.

Without a required check, auto-merge merges the pull request at once, before CI
runs.

The caller uses `pull_request`, not `pull_request_target`. Since 2 December
2026, GitHub blocks `pull_request_target` in public repositories by default.
Dependabot opens its pull requests from branches of the same repository, so the
`permissions` of the caller give the token write access. The workflow needs no
other secret.

```yaml
# .github/workflows/dependabot-auto-merge.yml in your repository
name: Dependabot Auto-Merge

on:
  pull_request:

permissions:
  contents: write
  pull-requests: write

jobs:
  auto-merge:
    uses: scify/.github/.github/workflows/dependabot-auto-merge.yml@be08dd6aeafbc55ecd46febd29075a973aa055c1 # v0.3.2
```

When you replace a local auto-merge workflow, delete the old file in the same
pull request. Two auto-merge workflows approve and merge the same pull request
twice.

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `input "..." is not defined in ... reusable workflow` | The input name is misspelled, or your tag is older than the input. Check the inputs table and your `@v0.x` tag. |
| A required check shows "Expected — Waiting for status to be reported" | Branch protection requires a check name that no longer exists, for example `ci / Node checks`. Require `ci / CI` instead. |
| `guard / Production Branch Guard` never runs on a pull request into `production` | The caller is not on the default branch yet. `pull_request_target` runs the caller file from the default branch. Merge the caller to `main` first. |
| `php artisan test ... --coverage --min=80` passes, but the log shows no coverage table | `artisan test` ignores its own options after an option that it does not know, for example `--testsuite=Unit`. Put `--coverage` and `--min` first: `php artisan test --coverage --min=80 --testsuite=Unit`. `vendor/bin/pest` reads them in any position. |
| `The source branch ... is not allowed` | The pull request comes from a branch that `allowed-branches` does not list. Open the pull request from `main`, or add a glob for the branch, for example `hotfix/*`. |
| `Codecov` fails on your own pull requests | The `CODECOV_TOKEN` secret is missing or not passed under `secrets:`. Pull requests from forks get no secrets, so there the upload failure does not fail the job. |
| `Environment file '...' not found` (Laravel) | Your repository has no `.env.testing` and no `.env.example`, or `env-file` points to a missing file. |
| Browser tests also run in `Backend tests` (Laravel) | Exclude the browser suite in `test-command`, for example `vendor/bin/pest --exclude-testsuite=Browser`. |
| `Environment files are committed to the repository` | A real env file, such as `.env` or `.env.production`, is committed. Remove it and rotate its secrets. A template must end in `.example`, `.dist`, `.sample`, `.template`, `.tpl`, `.j2`, `.jinja` or `.jinja2`. |
| `Found 1 abandoned package` fails the `Dependency audit: composer audit` step | A package is abandoned. Replace it with the package that the audit suggests. The Composer hardening check requires `config.policy.abandoned.audit: fail`, so the audit cannot only report it. |
| `Supply chain hardening check failed` in the `Composer supply chain hardening` step | `composer.json` misses a setting of the Composer policy. Run `/composer-harden` from the `scify-devops` plugin, or see [`verify-composer-hardening`](../actions/verify-composer-hardening/README.md). |
| `leaks found` in the `Secrets: run Gitleaks` step | Gitleaks found a secret. Rotate it first: removing it from the code does not remove it from the git history. If the finding is a false positive, add its fingerprint (printed in the log, for example `abc123:config/app.php:generic-api-key:12`) as one line to `.gitleaksignore` in the repository root. |
| The weekly security run stopped | GitHub disables scheduled workflows in a public repository after 60 days without activity. Open the workflow in the **Actions** tab and click **Enable workflow**. |
| `Script files found in dev tool directories` | A script file is in `.vscode`, `.claude`, `.cursor`, `.idea` or `.ddev`. Remove it, or review it and add it to `allowed-dev-scripts`. |
| PHPStan or Rector re-analyse every file on each run | `analysis-cache-paths` does not match `tmpDir` in `phpstan.neon` or `cacheDirectory` in `rector.php`. |
| Pint checks every file on each run, with a custom `lint-command` | Pint has no cache file, or `analysis-cache-paths` does not include it. See [Laravel auto-detection](#laravel-auto-detection). |

To test an unreleased change in this repository, point your caller at the
branch: `uses: scify/.github/.github/workflows/laravel-ci.yml@my-branch`.

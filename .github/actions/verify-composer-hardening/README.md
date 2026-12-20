# verify-composer-hardening

Composite GitHub Action that verifies the Composer supply chain settings of a PHP repository before `composer install` runs.

## Policy

The numbers are the rule numbers of the `composer-harden` skill in the `scify-devops` Claude Code plugin. The skill applies the same rules to a repository, and also checks what CI cannot see. The action enforces every rule marked "fails".

| # | Rule | CI result | Why |
| --- | --- | --- | --- |
| 1 | Composer 2.11.0 or later on developer machines | not checked | CI cannot see developer machines. Rule 2 makes older Composer refuse to run |
| 2 | `composer.json` requires `"composer"` with a lower bound of 2.11.0 or more, in `require-dev` or `require` | fails | Composer 2.10 and older ignore the cooldown without a warning |
| 3 | `config.policy.cooldown.period` is 7 days or more (`"7 days"`, `"1 week"` or an integer in seconds); the `min-age` input can raise the minimum | fails, except for a library | Quarantines new releases. A compromised release is usually removed within days |
| 4 | `config.policy` is not `false`, `config.policy.cooldown.block` is not `false`, and no file sets `COMPOSER_POLICY=0`, `COMPOSER_POLICY_COOLDOWN_PERIOD=0`, `COMPOSER_POLICY_COOLDOWN_BLOCK=0`, `COMPOSER_NO_BLOCKING=1`, `COMPOSER_NO_SECURITY_BLOCKING=1`, `--no-cooldown`, `--no-blocking` or `--no-security-blocking` | fails | Each one turns off the cooldown or the advisory blocking |
| 5 | `config.allow-plugins` is not `true` and has no `"*": true` entry | fails | A plugin runs code during every Composer command |
| 6 | `config.secure-http` is not `false` and `config.disable-tls` is not `true` | fails | Downloads without TLS can be changed on the way |
| 7 | `composer.lock` is committed | fails, except for a library | `composer install` and `composer audit --locked` need it |
| 8 | No `composer update` in `.github/workflows`, other CI files, Dockerfiles or `deploy*` files and folders | fails, except for a library | `composer update` ignores the lock file and installs versions nobody reviewed |
| 9 | No `--ignore-platform-reqs` outside production builds | not checked | Needs a person to tell a production build from a development build |
| 10 | No repositories besides Packagist | warns | The cooldown does not apply to `vcs`, `path` and `artifact` repositories |
| 11 | No `dev-*` or `@dev` constraints | warns | Dev versions have no release date, so the cooldown does not apply |
| 12 | Dependabot or Renovate cooldown | not checked | Checked by the skill |
| 13 | `composer audit` reports no advisories | not checked here | The `Dependency audit` check of `security.yml` runs it |
| 14 | `config.policy.abandoned.audit` is `"fail"` (the deprecated `config.audit.abandoned` counts only when `config.policy.abandoned` is missing, as in Composer), and no file sets `COMPOSER_AUDIT_ABANDONED` or `--abandoned` to another value | fails | Without it, `composer audit` passes with abandoned packages |
| 15 | `minimum-stability` is `"stable"`, set explicitly | fails | When the advisory block rejects the locked version and the cooldown rejects the fixed release, a lower stability lets `composer update` choose a dev or pre-release version, even with `prefer-stable: true` |

**Libraries.** A PHP library sets the input `library: 'true'` (in `security.yml`: `composer-library: true`). A library commits no `composer.lock`, and its CI runs `composer update` to test the lowest and the newest versions it allows. So rules 7 and 8 do not apply. Rule 3 does not apply either: with no lock file, every CI run resolves fresh, and a cooldown blocks CI whenever a security fix is newer than the period. Composer reads `config.policy` only from the root package, so the apps that install the library keep their own cooldown.

The file searches (rules 4, 8 and 14) read the tracked files in `working-directory`, without `vendor/`, `node_modules/` and Markdown files. Files outside `working-directory`, for example a Dockerfile at the repository root when `working-directory` is `backend`, are not searched.

## Setup

Run `/composer-harden` in the repository. It applies the rules above. To apply them by hand, with Composer 2.11 or later:

```bash
composer require --dev "composer:^2.11" --no-update --no-plugins --no-scripts
composer config policy.cooldown.period "7 days"
composer config policy.abandoned.audit fail
composer config --unset audit.abandoned
composer config minimum-stability stable
composer update --lock --no-plugins --no-scripts --no-interaction
```

Before you set `minimum-stability`, check that no locked package is a dev or pre-release version. This command must print nothing:

```bash
jq -r '.packages[], .["packages-dev"][] | select(.version | test("dev|alpha|beta|rc"; "i")) | .name' composer.lock
```

Commit `composer.json` and `composer.lock`.

To take a security fix that is newer than the cooldown, run `composer update --no-cooldown <vendor/package>` once, on your machine. Never commit the flag in a script: the action rejects it.

## Usage

In a SciFY repository, call the reusable `security.yml`. It runs this action when `working-directory` has a `composer.json`.

To run the action in another workflow, pin it by full commit SHA. The organisation requires it:

```yaml
steps:
  - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
    with:
      persist-credentials: false
  - uses: scify/.github/.github/actions/verify-composer-hardening@be08dd6aeafbc55ecd46febd29075a973aa055c1 # v0.3.2
    with:
      working-directory: .   # the folder with composer.json
      min-age: '7'           # days, 7 or more
  - run: composer install
```

The action needs `git` and `jq`. GitHub-hosted Ubuntu runners have both.

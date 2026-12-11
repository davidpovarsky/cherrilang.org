# Cherri fork documentation

The [V2 guide](https://davidpovarsky.github.io/cherrilang.org/) documents the [maintained compiler fork](https://github.com/davidpovarsky/cherri). The site includes a local Shortcut Preview. Historical development receipts remain in Git under `docs/ai-team` and are excluded from the Pages build.

## Verify a local build

Start in a clean checkout with Ruby 3.3, Bundler, Python 3.12 and Git. Use a temporary directory outside the checkout so generated output stays separate from the source. The lockfile pins Bundler 2.5.11. The second check exercises rejection cases against the local build.

```sh
set -eu
out="$(mktemp -d)"
export JEKYLL_ENV=production
export BUNDLE_PATH="$out/gems" BUNDLE_FROZEN=true PYTHONDONTWRITEBYTECODE=1
bundle install
bundle exec jekyll build --disable-disk-cache --baseurl /cherrilang.org --destination "$out/site"
python3 scripts/verify_site_artifacts.py --site "$out/site" --evidence-out "$out/site.json"
python3 scripts/test_site_artifacts.py --site "$out/site" --evidence-out "$out/controls.json"
printf 'Local site and verification receipts are in %s\n' "$out"
```

## Upstream project

[![Deploy Jekyll site to Pages](https://github.com/electrikmilk/cherrilang.org/actions/workflows/pages.yml/badge.svg)](https://github.com/electrikmilk/cherrilang.org/actions/workflows/pages.yml)

The [upstream repository](https://github.com/electrikmilk/cherrilang.org) determines the content of [cherrilang.org](https://cherrilang.org), a documentation site for the [Cherri Shortcuts programming language](https://github.com/electrikmilk/cherri). It teaches syntax and usage of the language, and how to contribute to the compiler.

### Uses [Shortcut Preview](https://github.com/electrikmilk/preview-shortcut)
(hosted on the Cherri playground site)

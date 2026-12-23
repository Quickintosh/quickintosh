# Contributing to Quickintosh

English · [Português](docs/contributing/pt.md) · [Español](docs/contributing/es.md)

A reproducible bug report, a clearer installation step or a translated menu can be a good first contribution.

## Report a bug or suggest a feature

Search [existing issues](https://github.com/Quickintosh/quickintosh/issues) first. If you can reproduce a reported problem, add your findings there.

- [Report a bug](https://github.com/Quickintosh/quickintosh/issues/new?title=%5BBug%5D%20) with the smallest set of steps that triggers it. Include what you expected, what happened, your distribution, installation method and Quickintosh version or commit. For display problems, add the GPU, driver, screen scale and number of monitors.
- [Suggest a feature](https://github.com/Quickintosh/quickintosh/issues/new?title=%5BFeature%5D%20) by describing what you want to do, where you get stuck and how the change would help. Include an example or a sketch if useful.

Issues are public. Read each log excerpt before posting. Replace names, home paths, hostnames, IP addresses and private URLs with placeholders. Remove tokens, cookies, keys, account details and private messages. Crop screenshots to hide notifications. Never upload a complete profile or environment dump.

## Make and test a change

Fork the repository, clone your fork and start a focused branch from an up-to-date `main`. For example, run `git switch -c fix/menu-label`. The shell is in [shell/src](shell/src), QuickGaming in [modules/quickintosh/gaming](modules/quickintosh/gaming), and native components and system integration in [modules/quickintosh](modules/quickintosh). [modules/packages](modules/packages) builds them. See the [architecture](docs/ARCHITECTURE.md).

Reproduce the problem first. Add a regression test when possible, apply the fix and repeat the same steps. Run the checks that match your change from the repository root.

| Area | Check |
| --- | --- |
| Arch installer | `python3 tests/test_arch_installer.py` |
| Updates | `python3 tests/test_system_updates.py` |
| App Store | `python3 tests/test_app_store.py` |
| Shell translations | `python3 tests/test_shell_localization.py` |
| Contributor gallery (Pillow) | `python3 tests/test_contributors.py` |
| Arch bundle with Nix | `nix build .#arch` |

With the bundle built, `tests/run.py --bundle result --output /tmp/quickintosh-tests` runs every test away from your desktop; add part of a name to run only some. See [CI checks](.github/workflows/tests.yml) for the tests that need no build. Use an isolated session and a temporary home for desktop tests. Keep the bundled Hyprland and plugin together. Follow the [Arch](docs/ARCH.md) or [NixOS](docs/REPRODUCING.md) instructions for your system. A build alone cannot verify graphics or login on real hardware.

## Translate or improve the docs

For shell text, edit the catalogs in [shell/src/assets/i18n](shell/src/assets/i18n). Every key needs an entry in `en.json`, `pt_BR.json` and `es.json`. Keep context prefixes like `clipboard::`, placeholders like `%1` and escapes like `\n`. Check the label in context in all three languages.

For a tour correction, update [English](docs/presentation/en.md), [Portuguese](docs/presentation/pt.md), [Spanish](docs/presentation/es.md) and the [README](README.md). Edit shared navigation and credits in [build_readme.py](tools/presentation/build_readme.py). Run `python3 tools/presentation/build_readme.py`, inspect the diff and check links and images in the Markdown preview. Keep manual edits outside the contributor markers.

## Open a pull request

Commit only relevant files, push your branch to your fork and [open a pull request](https://github.com/Quickintosh/quickintosh/compare) against `main`. Link the issue, explain the change and list commands, results and anything you could not test. For visual changes, include before and after screenshots in light and dark mode.

## How recognition works

[GitHub Actions](.github/workflows/update-contributors.yml) refreshes the gallery daily using public GitHub IDs, usernames and avatars. Commit authors recognized by GitHub and authors of pull requests merged into `main` appear under **Code & documentation**, including translations. Other public issue authors appear under **Ideas & feedback**. Each person appears once, alphabetically, with code taking precedence. Bots, issues labeled `spam` or `invalid`, stars and forks do not count. If your profile is missing after an update, check that GitHub links the commit to your account and share the public commit or issue link.

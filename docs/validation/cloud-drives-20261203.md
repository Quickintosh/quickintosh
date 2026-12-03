# File Servers / cloud drives review — 2026-12-03

## Scope and references

Native cloud-drive integration for Quickintosh Settings, using rclone **v1.75.0**.
The repository was cloned to a local reference checkout; reviewed tag commit:
`9ee9d0a0cafd5e5fe3b271d2280b090ab6e64048`.
Reviewed configuration continuation, OAuth, iCloud authentication and VFS/cache
behavior rather than implementing a second provider protocol stack.

Design reference: [Apple's Internet Accounts settings, macOS Tahoe 26](https://support.apple.com/en-gb/guide/mac-help/mh35565/26/mac/26).
Its official screenshot illustrates the grouped account list, provider icon,
name/status hierarchy, disclosure navigation and Add Account flow. The comparison
below uses that screenshot with attribution; Quickintosh's screenshots come from
actual compiled QML in a private compositor, not a drawn mockup. The cloud-files
feature is a Linux adaptation, not a claim that Apple's Internet Accounts screen
provides the same cloud-mount semantics or is pixel-identical to this page.

![Apple Tahoe reference and actual Quickintosh interface](cloud-drives/tahoe-comparison.png)

The page uses shared Settings cards, Tahoe buttons/fields/combos and the existing
accent/theme/localization services. Geometry checked: 24 px content insets,
22 px dialog padding, 18 px dialog corners, 66 px account rows, 32–40 px existing
provider-folder assets, 13 px primary text, 11–12 px secondary text and 20 px dialog
titles. Modal content scrolls; its footer stays outside the scroller. Dialog height
adapts to its stage instead of leaving a large empty form. Animations respect
Reduce Motion. Account names and upstream instructions use plain text.

![Dark and light themes / English and Portuguese](cloud-drives/themes.png)
![Provider picker and browser authorization](cloud-drives/connection-flow.png)
![Account details and safe disconnect confirmation](cloud-drives/management.png)

## Validation performed

All GUI work used a separate HOME, runtime directory, D-Bus and headless
compositor. No personal Google/Apple account was used. No production shell,
workspace, focus, cloud account or user drive was changed.

| Check | Result / extent |
| --- | --- |
| Cloud regression suite | 28 passing tests: provider validation, IDs, permissions, secret redaction, metadata options, OAuth method choice, localized labels, bookmarks, pending cache/queue protection, busy mounts, reauthorization, safe option changes and crash cleanup. |
| Existing Settings backend | 16 passing tests. |
| Existing Settings interactions | 8 passing tests. |
| Arch installer | 10 passing temporary-home tests, including command installation/restore. |
| Real WebDAV/FUSE | Local authenticated server; actual mount/read/write/upload; blocked disconnect with queued writes; changed server credentials while writes queued; login renewal preserving queued data and drive ID; read-only/cache options; registry reload in a new process; stop/restore/remount; killed mount process recovery; disconnect leaves remote files intact. |
| Browser authorization | Google Drive, OneDrive, Dropbox and Box reach their local OAuth listener and cleanly cancel. Google own-client path also reaches authorization. No external account approval claimed. |
| Worker death | SIGKILL of the authorization worker stops its guarded rclone process and deletes the temporary authorization directory/socket. |
| Actual GUI | Mouse/keyboard provider selection, hover, masked password, two simultaneous WebDAV accounts, connection completion, row details, rename, retained credentials on reauthentication, disconnect confirmation/cancel/removal. |
| Other GUI states | Provider search/Other Services, invalid address, advanced options, genuine refused-server error, Back/Cancel/Escape, forms for OneDrive/Dropbox/Box/pCloud/Nextcloud/S3/B2/SFTP/SMB, compact-window provider/S3 layouts. |
| Localization/themes | English, pt_BR, Spanish and French provider/account screens, light and dark; translated static labels and boolean choices. Upstream provider instructions/brand names may retain the provider's language. |
| iCloud verification layout | Masked credential form and explicitly simulated OTP layout; continuation/redaction tested independently. Actual Apple account login/ADP approval requires a test account and was not performed. |
| Packaging | Pinned Nix shell package built; the existing Hyprland derivation is asserted unchanged. FUSE enabled in the NixOS module; fuse3 included in Arch prerequisites. Nix syntax, Python syntax and tracked-source inventory passed. |

Persistence is implemented using enabled per-drive user services (or XDG autostart
plus blocking supervisors without systemd). Real registry restore/remount and
process-crash recovery were tested; a host reboot and every provider's external
account policy were not tested. Native-glass rendering depends on the installed
Quickintosh compositor/plugin; the private Settings captures exercise the real
compiled interface and its supported surface fallback.

## Corrections found during review

- Read-only copied sources initially prevented the build integrator writing its
  backend placeholders; integration now detaches the copied files before patching.
- Fixed the cloud error signal hook to preserve existing Settings page epochs.
- Suppressed secret defaults in fields and continuation replies; saved credentials
  show a placeholder without being returned to the interface.
- Added explicit Google shared-client retirement/own-client guidance.
- Removed stale authorization replay when unrelated Settings data updates.
- Reduced oversized dialogs, added a scrolling details editor and full-row hover.
- Corrected missing Finder/provider labels and localized yes/no choices.
- Renaming now leaves an active mount uninterrupted.
- Credential renewal can retain queued uploads, avoiding a disconnected-auth
  deadlock; changing to read-only still refuses pending writes.
- The disconnect guard checks dirty cache metadata as well as queue counters,
  closing the short interval before rclone updates its upload count.
- Abrupt mount exit now normally unmounts the stale FUSE endpoint before retry;
  it never uses lazy/forced unmount or deletes unuploaded cache data.
- A pipe/pidfd lifetime guard cleans abandoned authorization processes without a
  periodic polling daemon.

## Reproducing captures

Preserved tools:

- [`cloud-settings-fixture.py`](../../tools/reviews/cloud-settings-fixture.py):
  adds review-only QtTest/IPC hooks to compiled Settings in a disposable directory.
- [`cloud-settings-capture.py`](../../tools/reviews/cloud-settings-capture.py):
  actual mouse/keyboard interactions, local WebDAV server, assertions and PNGs.
- [`cloud-settings-compare.py`](../../tools/reviews/cloud-settings-compare.py):
  composes existing screenshots; does not simulate the interface.

Create a **private headless compositor** first (separate HOME/runtime/D-Bus),
with output `QACLOUD`, 1280×900, and its Qt-compatible environment stored privately
as `$QUICKINTOSH_PRIVATE_REVIEW/qt-env.json`. The fixture refuses a host HOME or
host Hyprland instance. Use the exact compositor/Qt ABI of the package under test.
The fixture directory `review/` must not already exist; the cloud registry must
be empty. These tests must not be pointed at the live user's desktop.

```sh
export QUICKINTOSH_PRIVATE_REVIEW=/tmp/private-cloud-review
export QUICKINTOSH_REVIEW_SOURCE=/path/to/compiled/quickintosh-source
export QUICKINTOSH_TEST_QS=/path/to/matching/bin/qs
export QUICKINTOSH_TEST_RCLONE=/path/to/bin/rclone
export QUICKINTOSH_REVIEW_OUTPUT=/path/to/captures
python3 tools/reviews/cloud-settings-fixture.py
python3 tools/reviews/cloud-settings-capture.py
# Put Apple's official reference screenshot at:
# $QUICKINTOSH_REVIEW_OUTPUT/references/apple-internet-accounts-1.png
python3 tools/reviews/cloud-settings-compare.py "$QUICKINTOSH_REVIEW_OUTPUT" docs/validation/cloud-drives
```

The capture script cleans its test accounts and local server, preserving seeded
remote files. Stop only the private Settings/compositor/D-Bus processes afterwards
and remove the private environment snapshots. Keep screenshots and test logs.

See [usage and architecture](../CLOUD-DRIVES.md) for account requirements, cache
semantics, credential storage and service behavior.

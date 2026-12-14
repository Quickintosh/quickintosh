# Portable distribution engineering

This directory is under development. The production bootstrap, Sigstore publication and eight-distribution graphical approval are outstanding. See [current results and recovery commands](../docs/PORTABLE.md).

## Build and inspect

Use Linux x86_64, Go from go.mod, Python 3.11+, Nix with flakes. Run these commands from this directory in a checkout that includes the portable sources in the Git index.

```bash
go mod verify
go vet ./...
go test ./...
python3 -B -m unittest discover -p 'test_*.py'
work=$(mktemp -d)
nix build ../#portable --no-write-lock-file --out-link "$work/bundle"
bundle=$(realpath "$work/bundle")
python3 -B portable.py "$work/runtime" "$bundle" --output "$work/components"
git log -1 --format=%B > "$work/notes"
python3 -B pack.py "$work/components" "$work/release" "$bundle" \
  "$(date -u +%Y.%m.%d).1" 1 "$(git rev-parse HEAD)" "$work/notes" > "$work/payload"
QI_TEST_CANDIDATE="$work" go test -count=1 -timeout 45m -run TestPackedCandidate -v .
```

To reuse locally built archives, pass `--reuse /path/to/previous/components` to portable.py. Only use a trusted build directory on the same filesystem. Each candidate tree is still computed from the build and each archive is checked against its recorded SHA-256 before reuse.

The packer rewrites absolute symlinks, ELF interpreters and embedded paths without changing offsets. It maps the ten-byte prefix `/nix/store` to `/opt/qi-rt`, a root-owned link to `/opt/quickintosh/runtime`. Component names preserve build identities. A component includes normalized modes, symlink targets and content digests. Its deterministic archive has a separate SHA-256. The signed index maps each archive to a byte range in an asset of at most 1800 MiB.

Run `QI_TEST_CANDIDATE="$work" go test -count=1 -run TestCandidateRanges -v .` to check contiguous range selection and pack lengths without extraction. The candidate test uses an ephemeral signing key, a loopback HTTP server, a temporary store and two installation passes. It verifies the trees and checks that the second pass downloads no components. It never registers the desktop on the build host.

## Virtual machines

For cloud images install QEMU, qemu-img, e2fsprogs, util-linux, mtools, dosfstools, btrfs-progs and 7z. The test uses KVM when available and TCG otherwise. The serial log must include successful completion and exit code zero. An emergency shell or a boot timeout fails the test.

```bash
./vm/cloud-suite.sh "$work/runtime" "$work/serial"
```

Use `./vm/settings-preview.sh "$bundle" "$work/preview"` to load Software Update and Integrations in a private headless Sway instance with a temporary home and a separate D-Bus session. This checks the generated, localized catalog. The service and authorization flow require an installed guest.

The Arch path reads the kernel and initramfs from partition three with btrfs restore. Arch under TCG uses a Nehalem CPU model and disables service watchdogs inside the disposable guest for slow namespace initialization. This diagnostic configuration cannot establish normal boot performance. The Ubuntu TCG path extracts its own kernel and initrd and extends the systemd device timeout. Arch, Debian and Ubuntu use disposable overlays and a read-only ext4 payload. No host home, system bus or display is passed through. Debian transaction and desktop tests use a restricted QEMU user network. A guest-only forward serves Debian archive indexes and packages from deb.debian.org over HTTPS. APT verifies the signed indexes using the guest keyring. Other tests run offline. The five live ISO targets use their own kernel and initrd through vm/iso.py. They require 7z. Live boot does not establish persistent installation. A successful loader test does not certify graphics, PAM, integrations, updates or recovery.

### Installer transaction matrix

Run one disposable target from the universal directory with the following command.

```bash
./vm/transaction-suite.sh debian "$work/images" "$work/debian-transactions.log"
```

The standalone matrix builds two tiny signed releases, serves them over guest loopback and runs the recommended installer on Debian. Other guests skip package installation. Outside NixOS the script also checks guest PAM and preservation of two private profiles. The guest checks registration, refusal on an 8 MiB download filesystem, an HTTP outage, a corrupted transfer, resuming after 32 bytes, upgrade, damage detection, repair, rollback and removal. Only a Go build overlay in the fixture replaces the release URLs. The test private key is ephemeral. The VM has a dedicated SMBIOS serial and the script refuses to operate without it. Never run the guest script on the host.

Use `vm/fixture.py OUTPUT --candidate BUILD_DIRECTORY` on the same filesystem as the candidate to include real packed components alongside the two probes. This changes the probe between releases and leaves the candidate desktop unchanged. Testing a real Settings upgrade requires two distinct desktop builds and a graphical session.

### Graphical TTY test

```bash
./vm/desktop.sh debian "$work/images" "$work" "$work/tty.log"
```

Set `QI_VM_SAVE_DIR` to a new absolute directory to retain the private disk overlay, payload and seed for diagnostics. Keep it local. The default timeout per desktop boot is six hours and can be overridden with `QI_VM_TIMEOUT` in seconds. The test needs the entire desktop candidate. QEMU starts three times using one disposable disk overlay. The first boot installs the signed test candidate from loopback. A fresh NoCloud instance id on each boot re-runs the guest checks. The test requires distinct boot IDs, a user session on tty1, one compositor, rejection of a duplicate launcher, working shell and Dock IPC, loaded plugins, a screenshot and an unchanged user configuration sentinel. Only Debian runs package setup. This test does not certify display manager login, PAM or Software Update.

Use `--candidate PREVIOUS --upgrade NEXT` with vm/fixture.py to put two distinct desktop candidates in the same offline feed. Both output pack directories must share the fixture filesystem. The version selector lives in the VM at /run/qi-feed. The fixture never contacts GitHub.

### Live changes

Settings starts the privileged update helper through Polkit. The helper verifies and stages components and keeps the machine transaction locked. The unprivileged session checks the lock screen, tests the candidate and responds over the existing pipe. The helper commits the active version only on a positive response. A rejected configuration restores the earlier session files. A compositor or plugin change retains the login generation until the next login. The command-line update has no active shell probe.

## Signing and publication controls

`build-release.sh BUNDLE NOTES OUTPUT` reads an Ed25519 seed in base64 from stdin. Supply the matching public key in `QI_PUBLIC_KEY`, a monotonically increasing `QI_SEQUENCE` and a full `QI_COMMIT`. Set `QI_REVIEWS` to a JSON file keyed by tree digest. Each reviewed record needs the exact component name in `component`, a license identifier, evidence reference, reviewer and explicit `redistribution` approval. Run `python3 audit.py "$work/runtime" "$work/components/components.json"` to identify outstanding reviews. The script produces a local candidate and bootstrap. It performs no upload. Keep private keys outside the repository and shell arguments. The unsigned development binary rejects manifests.

The current workflow has read-only repository access. It verifies source and builds the portable candidate on main. It uploads serial logs and the license inventory. Public distribution still requires a component license audit including fonts, emoji, proprietary binaries and media, a tested signing identity, immutable GitHub Releases, full graphical results and migration evidence. The website must receive the exact generated bootstrap from the approved release.

### Mesa rendering

Set `QI_VM_VIRGL=1` for a cloud guest with VirtIO GL. The host runs QEMU in a separate Xvfb server with a private cookie, no TCP listener, llvmpipe and an isolated home. This mode requires Xvfb, xauth and a QEMU build with SDL and VirGL. The guest uses its Mesa VirGL driver. The default uses an emulated display with software rendering inside the VM.

The third boot samples 30 seconds of guest CPU and memory usage. Where the virtual GPU exposes no busy counter, the VirGL launcher measures the mean CPU utilization of QEMU's llvmpipe worker threads over the guest idle interval. The log identifies this software rendering metric separately. It cannot estimate physical GPU usage.

After a failed first Debian login, `./vm/retry-desktop.sh SAVED_DISK_DIRECTORY NEW_OUTPUT_DIRECTORY` creates a new copy-on-write disk over the stopped VM. Keep the backing disk and its read-only payload together. The diagnostic run uses an isolated local feed and a new cloud-init ID. Its logs are ineligible for promotion.

### Debian Settings test

Run `./vm/desktop.sh debian IMAGES PREVIOUS SERIAL_LOG NEXT` with two different packed desktop directories. The VM installs the older desktop, advances the local feed, watches for the desktop notification request, opens Software Update and uses AT-SPI to press Check Now and Update Now. A disposable guest administrator authenticates in the Polkit agent. The guest checks that the same native Wayland Kitty window, PID and process start time survive the update. Two subsequent boots verify the running bundle against the installed version. On boot four the guest replaces its compositor configuration and corrupts the installed manifest. It must detect damage, repair from the signed backup, verify the original bytes and launch the repaired desktop. Boot five rolls back and launches the previous version. Boot six checks that uninstall removes the managed files and preserves the original user configuration. The runner checks the ordered markers on each guest serial port separately. The test fails if the controls or authorization dialog cannot be reached. A D-Bus notification request alone does not establish visible delivery or successful navigation from the notification.

### Recovery of an interrupted build

Repeat the original portable.py command with `--resume`, the same stage, output directory and input closure. Each finished archive has a checkpoint in the components directory. A resumed build verifies the relocated tree and archive against that checkpoint and quarantines incomplete trees alongside the stage. Use only local build directories under your control. Changing the set of Nix inputs requires a new stage.

For local VM testing, `python3 -B vm/pair.py BASE OLD_BUNDLE NEW_BUNDLE OUTPUT` assembles OUTPUT/1 and OUTPUT/2. BASE is a trusted packed candidate from the same Nix store and relocation code. The builder verifies each shared range, excludes stale members, compacts offsets and hard-links the resulting packs. These local test fixtures use an ephemeral feed and are unsuitable for publication. A release must be repacked using pack.py.

### Promotion safeguards

The local release gate expects a log for each pinned guest, the unsigned candidate payload, the reviewed inventory and the source commit. It rejects incomplete, mismatched and diagnostic runs. A successful CLI transaction, a Settings preview or a TTY-only log cannot unlock promotion. Keep these logs as outputs of trusted VM jobs. Never accept a manually edited report as proof of a run.

The promotion code in promote.py is dormant. It requires the main push workflow, approved results, a matching installer build and signing key, a repository with immutable releases enabled, and site credentials scoped to the Pages repository. It rechecks the current main commit, run number, installed binary digest, bootstrap, pack ranges and the uploaded draft. It signs and verifies SHA256SUMS with Sigstore, then checks that the published release is immutable and latest before changing install.sh on the site. The read-only workflow does not yet invoke this code. No signing or site credentials belong in the build cache.

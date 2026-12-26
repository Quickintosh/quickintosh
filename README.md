<p align="center"><a href="https://quickintosh.github.io/en.html"><img src="website/assets/leaf.webp?v=4c693ca31b94" width="132" alt="Quickintosh"></a></p>
<h1 align="center">Quickintosh</h1>
<p align="center"><strong>The BEST Linux desktop inspired by macOS.</strong></p>
<p align="center">
  <a href="https://quickintosh.github.io/en.html" title="Watch the desktop tour"><kbd>&ensp;<strong>Website</strong>&ensp;</kbd></a>
  <a href="#distributions"><kbd>&ensp;<strong>Supported distributions</strong>&ensp;</kbd></a>
</p>
<p align="center">
  <a href="https://github.com/Quickintosh/quickintosh/releases" title="Releases"><img src="docs/presentation/badges/releases.png" height="20" alt="Releases"></a>
  <a href="LICENSE" title="License GPL-3.0"><picture><source media="(max-width: 400px)" srcset="docs/presentation/badges/gpl.png"><img src="docs/presentation/badges/license.png" height="20" alt="License GPL-3.0"></picture></a>
  <a href="#credits-and-licenses" title="Credits"><img src="docs/presentation/badges/credits.png" height="20" alt="Credits"></a>
  <a href="https://github.com/Quickintosh/quickintosh/issues/new" title="Report a bug"><img src="docs/presentation/badges/bug-en.png" height="20" alt="Report a bug"></a>
</p>
<p align="center">
  <a href="docs/presentation/pt.md" title="Português"><img src="docs/presentation/icons/pt.png" width="36" alt="Português"></a>
  <a href="docs/presentation/en.md" title="English"><img src="docs/presentation/icons/en.png" width="36" alt="English"></a>
  <a href="docs/presentation/es.md" title="Español"><img src="docs/presentation/icons/es.png" width="36" alt="Español"></a>
</p>

[![Quickintosh](website/assets/desktop-dark.webp?v=00312fa94b32)](https://quickintosh.github.io/en.html)

Check a download, change tracks or open your files from the Dynamic Island. Liquid Glass picks up the colors of your wallpaper across the desktop.

Search for **QuickGaming** or hold the Guide button on a supported controller to [open the library, set up a controller and play](docs/controllers/README.md). Super + Alt + G toggles desktop game performance independently.

## <img src="shell/src/assets/icons/settings-png/dark/island.png" width="36" align="absmiddle" alt=""> Dynamic Island

Music, calendar and weather share one place. Open a panel, switch tasks or choose your widgets.

[![Dynamic Island](website/assets/widget-editor.gif?v=6495039caffd)](https://quickintosh.github.io/en.html#widgets)

### <img id="discord-calls" src="docs/presentation/icons/discord.png" width="36" align="absmiddle" alt=""> Discord calls

See participant avatars and channel details, mute your microphone, deafen or leave a call from the Dynamic Island. The one-command installer automatically installs a local companion in supported, user-writable Discord Stable, PTB and Canary installations. You don't need to install Vencord. A session watcher checks for updates and restores the companion when compatible.

If Discord was already running, quit and reopen it after your call. Without the companion, audio detection can indicate a call but cannot show participants or control the call. See the [Discord setup and troubleshooting guide](docs/DISCORD.md) for NixOS and other configurations.

### <img id="spotify-queue" src="docs/presentation/icons/spotify.png" width="36" align="absmiddle" alt=""> Spotify queue

Open **Playing Next** to see queued tracks and upcoming songs from the current playlist. Drag tracks to reorder them when the Spotify client supports it.

Automatic setup is available only for the [Spotify Flatpak](https://flathub.org/apps/com.spotify.Client) and uses a bundled Spicetify extension in a private copy of the app. Open Spotify once to create its preferences. If this is your first launch, quit Spotify and restart Quickintosh so it can finish setup. Then open Spotify through the configured launcher in the applications menu. Running `flatpak run com.spotify.Client` directly bypasses the queue integration.

## <img src="shell/src/assets/icons/settings-png/activity.png" width="36" align="absmiddle" alt=""> Where does your time go?

Switch between daily, weekly and monthly app usage. Open Settings to choose which controls stay in the menu bar.

<table><tr><td width="50%"><a href="https://quickintosh.github.io/en.html#workspace"><img src="website/assets/usage.gif?v=50056a8c30f2" alt="App activity" width="100%"></a><br><strong>App activity</strong></td><td width="50%"><a href="https://quickintosh.github.io/en.html#workspace"><img src="website/assets/preferences.gif?v=4b4b54d632ff" alt="Settings" width="100%"></a><br><strong>Settings</strong></td></tr></table>

## <img src="shell/src/assets/icons/finder.png" width="36" align="absmiddle" alt=""> Your files, local and remote

Keep files in the tray while you switch apps. Connect Google Drive, Dropbox or iCloud Drive from File Servers.

<table><tr><td width="50%"><a href="https://quickintosh.github.io/en.html#files"><img src="website/assets/file-tray.webp?v=5eccafc84041" alt="File tray" width="100%"></a><br><strong>File tray</strong></td><td width="50%"><a href="https://quickintosh.github.io/en.html#files"><img src="website/assets/drives.webp?v=f5dc88e324b6" alt="Cloud drives" width="100%"></a><br><strong>Cloud drives</strong></td></tr></table>

[Cloud drives](docs/CLOUD-DRIVES.md) · [Quick Look](https://quickintosh.github.io/en.html#files) · [Liquid Glass](https://quickintosh.github.io/en.html#glass) · [Spotlight](https://quickintosh.github.io/en.html#desktop)

## <img src="shell/src/assets/icons/settings-png/lock.png" width="36" align="absmiddle" alt=""> Even a pause deserves care.

[![Even a pause deserves care.](website/assets/lock-screen.webp?v=2e1324e09781)](https://quickintosh.github.io/en.html#lock)

## <img src="shell/src/assets/icons/app-store.png" width="36" align="absmiddle" alt=""> App Store

Find, install and update apps from [Flathub](https://flathub.org) without a terminal or an administrator password. Based on [Bazaar](https://gitlab.gnome.org/World/bazaar). [Details](docs/APP-STORE.md)

## <img id="installation--source" src="shell/src/assets/icons/settings-png/updates.png" width="36" align="absmiddle" alt=""> Installation & source

<a id="distributions"></a>

| Distributions detected by the installer | System packages |
| --- | --- |
| Arch Linux, CachyOS, EndeavourOS, Manjaro, Omarchy | `pacman` (full system upgrade) · [Arch installation guide](docs/ARCH.md) |
| Fedora | `dnf` |
| Debian, Ubuntu, Linux Mint, Pop!_OS, Zorin OS, elementary OS | `apt` |
| NixOS | `nixos-rebuild` · [Rebuild on NixOS](docs/REPRODUCING.md) |

The installer also checks `ID_LIKE` in `/etc/os-release` for other derivatives. Automated release tests cover installation and removal on Arch Linux, Fedora, Ubuntu and Linux Mint in virtual machines.

Run this command as your regular user, without `sudo`.

```bash
curl -fsSL https://quickintosh.github.io/install.sh | bash
```

Choose **1** to install Nix and the setup window (about 300 MB) or press **0** or **Enter** to cancel. The setup window shows every option before anything else changes: add Quickintosh next to your current desktop, make it the main one or replace the other desktops, and whether to add Ardia with macOS window buttons, Spotify and Discord. Cancelling there removes Nix again. On NixOS the terminal asks instead.

This installer uses Nix and requires x86_64, systemd and sudo. The first install downloads prebuilt binaries (several GB) from the Quickintosh cache instead of compiling. It only builds locally if the cache is unavailable. The session includes MacTahoe GTK themes, Finder with customized Nautilus, KDE Connect and the Dynamic Island integrations. On NixOS the installer asks before preparing the next boot. Every change is recorded, so you can undo the install exactly:

```bash
curl -fsSL https://quickintosh.github.io/install.sh | bash -s -- --uninstall
```

[Requirements, per-system notes and recovery · PT / EN / ES](docs/ONE-COMMAND.md) · [Releases](https://github.com/Quickintosh/quickintosh/releases)

Current official demos are silent recordings of a real graphical session at native 1920×1080, 60 FPS, captured with GPU Screen Recorder without audio or cursor. Demonstration files and system events include fictional music metadata, Discord call events and Spotify queue metadata; no external calls are made for these demonstrations. Earlier demos used “Snowfall” by Scott Buckley; that historical music credit remains applicable to those recordings. See [Media](docs/presentation/MEDIA.md) for recording context and attribution.

[Media](docs/presentation/MEDIA.md) · [Validation](docs/presentation/VALIDATION.md) · [Capture sources](docs/presentation/PRODUCTION.md) · [Keyboard shortcuts](docs/presentation/SHORTCUTS.md)

<!-- CONTRIBUTORS:START -->

## <img id="contributors" src="shell/src/assets/icons/settings-png/users.png" width="36" align="absmiddle" alt=""> Contributors

**5 participants** · Thank you to everyone who helps build Quickintosh. Join us by testing a fix, translating a menu or sharing an idea.

<p>
  <a href="CONTRIBUTING.md"><kbd>&ensp;<strong>Contribution&nbsp;guide</strong>&ensp;</kbd></a>
  <a href="https://github.com/Quickintosh/quickintosh/issues/new?title=%5BBug%5D%20"><kbd>&ensp;<strong>Report&nbsp;a&nbsp;bug</strong>&ensp;</kbd></a>
  <a href="https://github.com/Quickintosh/quickintosh/issues/new?title=%5BFeature%5D%20"><kbd>&ensp;<strong>Suggest&nbsp;a&nbsp;feature</strong>&ensp;</kbd></a>
</p>

### Code & documentation

<p>
  <a href="https://github.com/7291"><kbd><img src="docs/presentation/avatars/50723167.png" width="48" height="48" align="absmiddle" alt="Avatar">&nbsp;<strong>@7291</strong>&ensp;</kbd></a>
  <a href="https://github.com/cazzubat"><kbd><img src="docs/presentation/avatars/66221633.png" width="48" height="48" align="absmiddle" alt="Avatar">&nbsp;<strong>@cazzubat</strong>&ensp;</kbd></a>
</p>

### Ideas & feedback

<p>
  <a href="https://github.com/ohtrava"><kbd><img src="docs/presentation/avatars/49361875.png" width="48" height="48" align="absmiddle" alt="Avatar">&nbsp;<strong>@ohtrava</strong>&ensp;</kbd></a>
  <a href="https://github.com/qpanx"><kbd><img src="docs/presentation/avatars/98268557.png" width="48" height="48" align="absmiddle" alt="Avatar">&nbsp;<strong>@qpanx</strong>&ensp;</kbd></a>
  <a href="https://github.com/shreyasspoojary531-ux"><kbd><img src="docs/presentation/avatars/225688314.png" width="48" height="48" align="absmiddle" alt="Avatar">&nbsp;<strong>@shreyasspoojary531-ux</strong>&ensp;</kbd></a>
</p>

<!-- CONTRIBUTORS:END -->

## <img id="credits-and-licenses" src="shell/src/assets/icons/settings-png/about.png" width="36" align="absmiddle" alt=""> Credits and licenses

### Design inspiration

Apple’s macOS Tahoe inspired the layout of Quickintosh, from the translucent menu bar to the way the Dock responds to the pointer. Liquid Glass and Dynamic Island informed how we present controls and live activity on Linux.

### Legal notice

Quickintosh is an independent Linux project. Apple Inc. does not develop, sponsor or endorse it. Apple and macOS are [trademarks of Apple Inc.](https://www.apple.com/legal/intellectual-property/trademark/appletmlist.html). The [Quickintosh license](LICENSE) does not grant rights to Apple’s fonts, icons or other artwork.

[Third-party licenses](THIRD_PARTY.md)

<p align="center"><a href="https://quickintosh.github.io/en.html"><img src="website/assets/leaf.webp" width="132" alt="Quickintosh"></a></p>
<h1 align="center">Quickintosh</h1>
<p align="center"><strong>The BEST Linux desktop inspired by macOS.</strong></p>
<p align="center"><a href="https://quickintosh.github.io/en.html">Watch the desktop tour ↗</a> · <a href="docs/REPRODUCING.md">NixOS</a> · <a href="docs/ARCH.md">Arch Linux</a> · <a href="https://github.com/Quickintosh/quickintosh/releases">Releases</a></p>
<p align="center"><a href="docs/presentation/pt.md">Português</a> · <a href="docs/presentation/en.md">English</a> · <a href="docs/presentation/es.md">Español</a></p>

[![Quickintosh](website/assets/desktop-dark.webp)](https://quickintosh.github.io/en.html)

Check a download, change tracks or open your files from the Dynamic Island. Liquid Glass picks up the colors of your wallpaper across the desktop.

## <img src="upstream/quickintosh/assets/icons/settings/widgets.svg" width="26" alt=""> Dynamic Island

Music, calendar and weather share one place. Open a panel, switch tasks or choose your widgets.

[![Dynamic Island](website/assets/widget-editor.gif)](https://quickintosh.github.io/en.html#widgets)

### Discord calls

See participant avatars and channel details, mute your microphone, deafen or leave a call from the Dynamic Island. On Arch Linux, Quickintosh automatically installs a local companion in supported, user-writable Discord Stable, PTB and Canary installations. You don't need to install Vencord. A background service checks for updates and restores the companion when compatible.

If Discord was already running, quit and reopen it after your call. Without the companion, audio detection can indicate a call but cannot show participants or control the call. See the [Discord setup and troubleshooting guide](docs/DISCORD.md) for NixOS and other configurations.

### Spotify queue

Open **Playing Next** to see queued tracks and upcoming songs from the current playlist. Drag tracks to reorder them when the Spotify client supports it.

Automatic setup requires the [Spotify Flatpak](https://flathub.org/apps/com.spotify.Client) and uses a bundled Spicetify extension in a private copy of the app. Open Spotify once to create its preferences. If this is your first launch, quit Spotify and restart Quickintosh so it can finish setup. Then open Spotify from the applications menu. Running `flatpak run com.spotify.Client` directly bypasses the queue integration.

## <img src="upstream/quickintosh/assets/icons/settings/appearance.svg" width="26" alt=""> Where does your time go?

Switch between daily, weekly and monthly app usage. Open Settings to choose which controls stay in the menu bar.

<table><tr><td width="50%"><a href="https://quickintosh.github.io/en.html#workspace"><img src="website/assets/usage.gif" alt="App activity" width="100%"></a><br><strong>App activity</strong></td><td width="50%"><a href="https://quickintosh.github.io/en.html#workspace"><img src="website/assets/preferences.gif" alt="Settings" width="100%"></a><br><strong>Settings</strong></td></tr></table>

## <img src="upstream/quickintosh/assets/icons/settings/dock.svg" width="26" alt=""> Your files, local and remote

Keep files in the tray while you switch apps. Connect Google Drive, Dropbox or iCloud Drive from File Servers.

<table><tr><td width="50%"><a href="https://quickintosh.github.io/en.html#files"><img src="website/assets/file-tray.webp" alt="File tray" width="100%"></a><br><strong>File tray</strong></td><td width="50%"><a href="https://quickintosh.github.io/en.html#files"><img src="website/assets/drives.webp" alt="Cloud drives" width="100%"></a><br><strong>Cloud drives</strong></td></tr></table>

[Cloud drives](docs/CLOUD-DRIVES.md) · [Quick Look](https://quickintosh.github.io/en.html#files) · [Liquid Glass](https://quickintosh.github.io/en.html#glass) · [Spotlight](https://quickintosh.github.io/en.html#desktop)

## <img src="upstream/quickintosh/assets/icons/settings/lockscreen.svg" width="26" alt=""> Even a pause deserves care.

[![Even a pause deserves care.](website/assets/lock-screen.webp)](https://quickintosh.github.io/en.html#lock)

## Installation & source

The universal installer is still in development. Explore the current installation methods and published releases.

- [NixOS](docs/REPRODUCING.md)
- [Arch Linux](docs/ARCH.md)
- [Releases](https://github.com/Quickintosh/quickintosh/releases)

Real recordings. Demonstration files and system events. Music: Snowfall, Scott Buckley.

[Media](docs/presentation/MEDIA.md) · [Validation](docs/presentation/VALIDATION.md) · [Capture sources](docs/presentation/PRODUCTION.md) · [Keyboard shortcuts](docs/presentation/SHORTCUTS.md)

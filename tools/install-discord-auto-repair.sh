#!/usr/bin/env bash
set -euo pipefail
source_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
repair_dir="$HOME/.local/share/quickintosh/discord-repair"
mkdir -p "$repair_dir" "$HOME/.local/bin" "$HOME/.config/systemd/user"
for name in guard.py install-clients.py main-hook.cjs electron-menu.cjs discord-bridge.js; do
  install -m 600 "$source_root/modules/quickintosh/voice/$name" "$repair_dir/$name"
done
cat > "$HOME/.local/bin/quickintosh-discord-install" <<'LAUNCHER'
#!/usr/bin/env bash
export PATH="$HOME/.nix-profile/bin:/run/current-system/sw/bin:$PATH"
exec python3 "$HOME/.local/share/quickintosh/discord-repair/install-clients.py" "$@"
LAUNCHER
chmod +x "$HOME/.local/bin/quickintosh-discord-install"
cp "$source_root"/modules/quickintosh/voice/systemd/* "$HOME/.config/systemd/user/"
cat > "$HOME/.local/bin/quickintosh-discord-watch" <<'WATCHER'
#!/usr/bin/env bash
export PATH="$HOME/.nix-profile/bin:/run/current-system/sw/bin:$PATH"
export QI_DISCORD_WATCH_OWNER=1
exec python3 "$HOME/.local/share/quickintosh/discord-repair/guard.py"
WATCHER
chmod +x "$HOME/.local/bin/quickintosh-discord-watch"
systemctl --user disable --now quickintosh-discord-repair.timer 2>/dev/null || true
systemctl --user daemon-reload
systemctl --user enable --now quickintosh-discord-watch.service
systemctl --user start quickintosh-discord-repair.service

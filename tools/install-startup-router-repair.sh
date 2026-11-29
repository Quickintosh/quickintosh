#!/usr/bin/env bash
set -eu
repo_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
install -Dm755 "$repo_dir/tools/repair-startup-router.py" "$HOME/.local/share/quickintosh/startup/repair-startup-router.py"
mkdir -p "$HOME/.local/bin"
cat > "$HOME/.local/bin/quickintosh-startup-router" <<'LAUNCHER'
#!/usr/bin/env bash
export PATH="$HOME/.nix-profile/bin:/run/current-system/sw/bin:$PATH"
exec python3 "$HOME/.local/share/quickintosh/startup/repair-startup-router.py"
LAUNCHER
chmod 755 "$HOME/.local/bin/quickintosh-startup-router"
install -Dm644 "$repo_dir/modules/rice/systemd/quickintosh-startup-router.service" "$HOME/.config/systemd/user/quickintosh-startup-router.service"
systemctl --user daemon-reload
systemctl --user enable --now quickintosh-startup-router.service

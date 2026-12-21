# Ardia's first start saves downloads in its own profile, out of sight. Move
# that default to the desktop's Downloads folder; a folder the user picked in
# Ardia's settings stays. Ardia keeps the folder it finds from then on.
old="$ARDIA_DATA_DIR/Downloads"
chromium="$ARDIA_DATA_DIR/Chromium"
# A running Ardia writes Preferences back when it quits; try again next launch.
# Its lock names "host-pid", like Chromium's: a lock whose process is gone on
# this computer was left by a crash. Another computer's lock cannot be checked.
lock=$(readlink "$chromium/SingletonLock" 2>/dev/null || true)
if [ -n "$lock" ]; then
  if [ "${lock%-*}" != "$(uname -n)" ] || [ -e "/proc/${lock##*-}" ]; then exit 0; fi
fi
target=$(xdg-user-dir DOWNLOAD 2>/dev/null || true)
# xdg-user-dir answers $HOME when no Downloads folder is configured.
if [ -z "$target" ] || [ "${target%/}" = "${HOME%/}" ]; then target="$HOME/Downloads"; fi
for prefs in "$chromium"/*/Preferences; do
  [ -f "$prefs" ] || continue
  jq -e --arg old "$old" '.download.default_directory == $old' "$prefs" >/dev/null 2>&1 || continue
  mkdir -p "$target"
  # Preferences holds private data: the new copy is readable by the user only.
  (umask 077 && jq --arg old "$old" --arg new "$target" '
    .download.default_directory = $new
    | if .savefile.default_directory == $old then .savefile.default_directory = $new else . end
  ' "$prefs" > "$prefs.quickintosh-new") && mv -f "$prefs.quickintosh-new" "$prefs"
done

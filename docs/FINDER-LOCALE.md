# Finder language and safe native handoff

Finder uses the shell's `general.language`: `en`, `pt_BR`, `es`, or `auto`.
Native GTK/Nautilus catalogs supply the translations. Folder names and user
content are not translated. The override changes messages only; the original
locale categories and child application launch environment are preserved.

The patched Nautilus primary watches atomic config saves through GFileMonitor.
There is no permanent config polling process. When the selected language changes,
it waits for a native safe point, checkpoints its windows and tabs, then hands a
sealed in-memory descriptor to a successor. A pidfd and launch lock prevent a
second primary from entering the handoff gap. No kill signal or `--quit` command
is used to infer that file operations have finished.

The checkpoint contains tab order and active tab/window, locations, backward and
forward history, selections, zoom, sort, hidden-file preference, scroll positions,
search state, window size/maximized/fullscreen/sidebar state and Finder-owned
file clipboard data. Background tabs retain their checkpoint until their first
map, so an unallocated GTK list cannot block subsequent language changes or
silently discard its scroll/selection. Successful inspection clears an earlier
transient deferred status. Deferred inspection returns its reason separately
from the retained recovery record, so a historical checkpoint cannot be mistaken
for a fresh successful observation. An application-level active-window owner
resolves transient popup focus ambiguity; every restored window is presented,
even if an older checkpoint contains multiple active flags.

Transfers, async paste, undo, loading, rename/text input, dialogs, popovers,
active drag/drop, minimized windows and unsupported expanded trees defer the
handoff. Native completion/cancel callbacks, rather than a delay, determine when
an operation is over. An external clipboard is left alone; unsupported local
clipboard content also defers the handoff.

The compositor decides placement of newly created Wayland windows. Absolute
screen coordinates and workspace placement are not restored by this protocol.
A legacy Finder process without the native protocol is never forcibly closed;
it must exit naturally once to adopt the new integration. Subsequent launches
use the current shell language, including the already running patched primary.

Validation entry points:

- `tests/test_finder_locale.py`: locale resolution, real gettext catalogs and
  original environment restoration for application launches.
- `tests/test_finder_locale_protocol.py`: real Linux memfd/pidfd/lock handoff,
  aborts and sealed checkpoint requirements in disposable processes.
- `tests/test_finder_locale_ui.py`: actual bundled Finder in private HOME,
  session bus and headless compositor, with the test-only native probe from
  `tests/fixtures/finder-locale-probe.c`. It checks native tab/view checkpoints,
  background-tab activation, language coalescing, rename/dialog guards and a
  real copy conflict without changing either file. `--scale` selects the private
  compositor scale; it never drives the user's desktop.

# Settings interactions

Settings use shared native QML controls and the current Quickintosh theme.

- Keyboard layouts and their variants come from the installed XKB registry. The current layout is preserved if it is custom. Multi-layout strings remain intact; the variant selector is disabled rather than silently flattening them.
- Click a shortcut to record keys. Escape, focus loss and a 15-second timeout cancel capture. A Wayland shortcuts inhibitor prevents compositor shortcuts from firing while recording; app shortcuts are accepted by the recorder. The chord is committed after key release.
- Saving checks current Hyprland bindings, including undescribed bindings. Existing mouse bindings are tolerated. Modifier order and common key aliases are normalized. Restoring checks the resulting default combinations before writing anything. Failed reloads restore the prior file.
- Scheduled Focus uses hour/minute steppers and a searchable app selector with multiple selection. Free text remains appropriate for names, people and server addresses. Clock formatting offers presets plus an explicit custom format. Cursor colors use the existing color picker.
- Navigation hit regions and hover backgrounds share the same expanded inset, preserving text/chevron placement.
- Activity chart tips use an explicit themed tooltip. Appearance preview tiles use video thumbnails and avoid empty file URLs.

## Native applications

Activity Monitor exports its actual actions through `com.canonical.dbusmenu`, registers with the existing registrar, re-registers when it returns and sends layout updates on selection changes. Bus I/O runs outside Qt's GUI thread; actions return to the GUI thread with queued Qt signals. Selection-dependent actions are disabled when no process is selected. There is no background polling for menu metadata.

Settings menu actions target the Settings window's IPC endpoint. Calculator keeps its existing app IPC menus. The application-name menu is enabled for these windows, and their friendly desktop names are used instead of raw application IDs.

## Validation

The color picker uses a reusable independent `FloatingWindow`, transient to its
owning window, with native header dragging. Cancel, Escape and window close
discard edits; Done commits the valid hexadecimal value. Dark material is
`#28282b`; slider captions follow the shell locale. Highlighted `TahoeButton`
actions share a centered 1.015 hover scale over 180 ms, without changing layout
or hit bounds. Reduced motion disables this growth; ordinary and disabled
buttons do not grow. Widget Done inherits this behavior without a second scale.
`tests/test_color_picker_ui.py` validates the compiled controls on private Sway,
including real Wayland pointer dragging.

`python3 -m unittest discover -s modules/quickintosh/settings-interaction -p 'test*.py'`

The private review tools are `tools/reviews/settings-interaction-fixture.py` and `tools/reviews/settings-interaction.py`. They require a separate `/tmp` HOME, runtime, compositor and D-Bus environment. The fixture adds hooks only to a temporary copy of the compiled Settings entry point. No test hooks are installed in production. Route loading was checked for 48 pages in both themes; keyboard recording, cancellation, Focus controls and menu export/actions have separate interaction checks. Hardware-changing and destructive actions are not exercised against the real desktop.

References: [Apple shortcut conflict behavior](https://support.apple.com/en-gb/guide/mac-help/mchlp2864/mac), [Wayland shortcut inhibition](https://quickshell.org/docs/v0.3.1/types/Quickshell.Wayland/ShortcutInhibitor/).

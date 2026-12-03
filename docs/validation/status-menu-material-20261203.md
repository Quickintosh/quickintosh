# Status menu material and switching review — 2026-12-03

The shared status host had been changed after the neutral-menu adapter to use
`#34ffffff`, a translucent white fill. Its namespace also received the dock's
native glass preset. Since tray context menus and the volume panel shared that
host, both inherited the washed-out background.

The final behavior separates them:

- **System tray:** the same opaque `#29292e` dark material as global menus,
  with the shared light-theme variant, soft shadow and existing hover/fade.
- **Volume:** the plugin-compatible `quickshell:statusmenu` native-glass layer, using a
  very faint black fill (`#05000000`) instead of a white overlay. The existing
  native refraction/blur and alpha mask remain active. Reduce Transparency and
  disabling glass retain the opaque fallback.
- Material profiles, initial plugin registration, default Hyprland configuration
  and migration of recognized existing rules all preserve this separation.
  Other panels and the dock keep their current materials.
- The active status-menu coordinator closes the previous owner before opening
  a new one. Input regions exclude the 32 px menubar strip, allowing the same
  right-click to reach another tray icon. Clicking the same tray icon toggles
  its menu; the volume button also accepts right-click. Closing menus release
  input immediately while their fade completes.

## Isolated verification

The real compiled status host, volume panel and tray delegates were rendered in
an isolated HOME/runtime/D-Bus/compositor. A private PipeWire daemon supplied two
null sinks; tray entries were deterministic test data replacing only the D-Bus
model. The actual native glass plugin was loaded in this private compositor,
using the same ABI as the installed Hyprland. No live audio device or desktop
input was used for testing.

The reusable capture script is
[`tools/reviews/status-menu-material.py`](../../tools/reviews/status-menu-material.py).
It requires a private Qt environment, matching compiled source/qs binary, output
`QAMENU` at 900×650, and `QUICKINTOSH_PRIVATE_POINTER` built from the repository's
`tests/fixtures/private_pointer.c`. The pointer helper refuses non-`/tmp` runtimes.
Its native right-button events exercise cross-window hit testing, rather than
calling the menu coordinator directly.

Regression checks: 11 native-material tests, 4 migration tests, and the existing
menu adapter test. GUI checks cover hover, a tray action, repeated opening and
closing, right-click switching between two tray owners and the volume owner,
and toggling the current owner closed. The test backgrounds have strongly
contrasting colors, making accidental transparency in the tray easy to detect.

![Tray menu after correction](status-menu-material/tray.png)
![Volume panel retaining native glass](status-menu-material/volume.png)

## Follow-up: shadow interior and all top-bar panels

The opaque-menu `RectangularShadow` fills its shape before blurring. When reused
behind transparent volume glass, that filled interior remained visible as a dark
layer. It is now disabled only while native glass is active; opaque menus retain
that shadow. Native glass, the faint mask carrier and its accessibility fallback
remain unchanged. Private compositor diagnostics confirmed active layer glass
draws and blur passes after removing the filled shadow.

The compiled shell's panel coordinator now covers Control Center, Notification
Center, Apple menu, Spotlight and assistant, plus the existing status/tray owners.
Root application global menus participate; cascading submenus stay with their
parent. Input regions allow the menubar strip through, including during close,
while preserving the existing gallery input masks.

[`topbar-panel-exclusivity.py`](../../tools/reviews/topbar-panel-exclusivity.py)
extracts the coordinator verbatim from the compiled shell and renders the actual
Control/Notification Center components with the real status hosts. In a private
compositor with native glass and private audio, all 25 native-pointer combinations
among two tray menus, volume, Control Center and Notification Center passed.
The same-owner case closed the menu, and distinct owners left exactly one opened.
Each of the five shell-managed flags also closed volume and was closed again
when volume was opened. Test inputs never used the live desktop.


## Native material strength regression

The old alpha feather (0.16) assumed a much more opaque surface. With the new
5/255 carrier alpha, it attenuated the glass to only a small fraction of its
intended strength. The volume mask now uses threshold 0.004 and feather 0.004,
so the carrier gets full glass coverage. The existing plugin recognizes
`quickshell:statusmenu` to crop sampling and refraction geometry to the popup;
volume now retains that namespace and opaque tray menus use `quickshell:traymenu`.
No plugin or compositor rebuild is needed for this correction.

The optional `QUICKINTOSH_GLASS_DIAGNOSTIC=1` fixture draws fine background stripes.
These expose missing blur immediately, unlike flat color backgrounds. The review
compares high-frequency contrast inside and outside the actual native volume
panel, alongside the existing pointer-switching regression.

![Native glass contrast control and corrected compiled interface](status-menu-material/native-volume-proof.png)

In the same fine-stripe scene, the previous feather retained 95.7% of the raw
background contrast in the panel (effectively transparent). The corrected mask
reduced that high-frequency contrast to 0% in the measured clear panel area.
The outside background retained its contrast, proving a local material effect.
The control changes only the previous mask feather; the final screenshot uses
the compiled corrected interface. Native pointer switching tests still pass.
Recheck with [`check-volume-glass.py`](../../tools/reviews/check-volume-glass.py)
(Pillow); this check rejects flat backgrounds as invalid evidence.

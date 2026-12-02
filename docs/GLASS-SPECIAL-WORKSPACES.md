# Special workspace glass

The old `hyprglass-special-transition.patch` returned before drawing whenever a
special workspace offset or alpha was animating. It sampled the backdrop but
omitted the material until the last frame. Removing that gate keeps the glass
in the same native workspace presentation as the client: the existing window
geometry already includes the workspace offset and the fade alpha. The
Hyprimate glass bridge continues to own deformed window movement; it must not
be replaced by an independent stationary rectangle.

Appearance → Glass background selects the existing native X-ray snapshot for
Desktop wallpaper, or the live composited backdrop for Windows behind. This
preference is saved as `native-glass:windows:xray`, uses the validated profile
writer, and is restored at session startup. It applies to application windows,
including special workspaces. It does not change the wallpaper or client opacity.

Status control popovers (`quickshell:statusmenu`, including Sound) use a
translucent tint and the native contour material. The complete layer registry,
startup loader and generated custom profiles all register this namespace.
Ordinary application context menus retain their neutral menu material.

## Isolated regression

Use the same Hyprland ABI as the plugins, a private HOME, runtime directory and
D-Bus, then run `tests/check_glass_special_transition_ui.py --before OLD.so
--after NEW.so --qs /path/to/qs --output /path/to/review`. This opens/closes a
native special workspace three times per version and captures both directions.
The script refuses `/run/user` runtimes. Set `QI_TEST_HYPR_CONFIG` to the private compositor configuration to also capture both backdrop sources; never pass an installed user config. Review its transition frames for pane
alignment and inspect the saved metrics; windowGlassDraws alone cannot prove
the material is drawn because upstream increments it before the old early exit.

`python3 tests/test_native_glass.py` covers typed persistence, complete layer
registration, rollback and avoiding redundant configuration reloads.

## Validation on 2026-12-02

Built the patched plugin with the pinned GCC 16/Hyprland 0.57 development
environment. Native workspace roundtrips were captured on a private 1280×720
headless output, with and without the installed Hyprimate bridge. Both backdrop
sources were captured: live windows and wallpaper-only X-ray. The status menu
was rendered using its actual QML host and the native layer material. Hardware
audio devices were intentionally not connected to this private session.

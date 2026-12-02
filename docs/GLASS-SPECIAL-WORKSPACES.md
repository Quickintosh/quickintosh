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

## Filtered screen sharing, shortcuts and background controls

Protected monitor exports now own a private native blur scene and redraw/export
full damage. Reusing the unfiltered monitor's blur cache could retain a blurred
band containing pixels from the omitted scene. Genuine workspace exports keep
their scope; monitor exports preserve public special windows while filtering
`no_screen_share` surfaces. The source patch fixes new compositor builds; the
ABI-checked capture guard supplies the same routing/cache isolation to the
running pinned compositor without logging out. `hyprctl quickintosh:stream`
reports isolated export count and retained buffers, without window information.

The isolated regression `tests/check_stream_hidden_scene_ui.py` captures a blue
base window, a green public special window, a red protected window and a blurred
bottom panel. It rejects protected red pixels and missing public content, then
compares the bottom panel against an independent reference where the protected
surface has physically left the scene. On 2026-12-02 the bottom-band mean error
was 0.0, with one retained scene buffer, both with and without Hyprimate.

Named keyboard bindings publish their original chords to
`$XDG_CONFIG_HOME/hypr/quickintosh-shortcut-defaults.tsv` on configuration reload.
Settings can edit native window/workspace/app/media actions as well as shell
shortcuts. Each editable row has Reset; conflicts are rejected, and failed
reloads roll back the file. Mouse, release-only and duplicate-name bindings
remain managed rather than silently breaking paired gestures.

Keyboard Shortcuts → Screen sharing chooses Active or All special workspaces
for the existing hide/show commands. The helper reads that preference only when
invoked. Windows & Effects → Special workspaces configures the background,
dimming opacity and blur. Blur radius/passes are explicitly shared with native
window blur; this is not presented as an independent per-workspace blur kernel.

## Transparent layer regression (2026-12-02)

The visible-panel test above did not cover a mapped Dock whose client pixels
are completely transparent. In that state, the foreign-render fallback skipped
Hyprglass's mask and native layer blur covered the entire 148-pixel-wide surface
band. A private cache alone could not fix that missing mask.

Private layer captures now own separate layer states, sample the filtered scene
on each exported frame, and composite through the surface alpha/protocol mask.
They never read the live X-ray snapshot or mutate live layer samples/contours.
Empty region masks suppress native blur instead of falling back to an unmasked
rectangle. The live monitor material path remains unchanged.

`tests/check_hidden_glass_layer_capture_ui.py` uses an opaque fullscreen checker,
a protected special workspace and a transparent full-width Dock. It reproduces
the old strip at both screen edges, checks the corrected export against an
independent unfiltered reference, exercises contour/region/alpha modes, and
checks that visible glass continues updating when the fullscreen scene changes.

The final regression measured mean RGB error 43.17 in the old bottom/top strips
and 0.0 in both corrected strips. Mask fallbacks and changing-background checks
passed with Hyprimate loaded after Hyprglass. Hot replacement must unload the
animation bridge first, replace Hyprglass, then restore the bridge; the test
asserts that the native layer hook is actually active before judging pixels.

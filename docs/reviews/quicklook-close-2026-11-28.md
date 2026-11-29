# Native Quick Look motion and Downloads composition

Quick Look remains a FloatingWindow: it is a real Hyprland client, supports native
header movement, compositor resizing and fullscreen. Its window stays mapped until
its explicit exit completes, preventing the old false/true visibility transition.
Enter is 260ms, exit 230ms, scaled by ShellMotion and reduced-motion preferences.
The card expands from its center (0.82 to 1) without relaying out its contents each
frame. Interrupting departure resumes from its current progress. Media, zoom,
rotation and fullscreen geometry stay intact until unmapping; video pauses on
close and its source is released afterward. No fixed media-ready delay is added.

The live client GlassBackdrop/BoxGlass belongs to that same transformed card.
The Quick Look title rule disables the native window-glass pass, border and shadow
only for this client, avoiding a second effect at the final rectangle throughout
the expansion. Its own material provides the rounded rim. The backdrop uses the
native client's screen geometry and excludes its process to prevent self-capture.

Downloads stays on Top above ordinary apps during any Quick Look presentation.
A small GPU mask on the Downloads card cuts out only the preview's animated
rectangle. The native preview is thus visible through the overlapping part,
without moving Downloads behind other apps or replacing Quick Look with a layer
surface. Outside the overlap Downloads remains unchanged. Masking is active only
while previewing and uses the existing preview geometry/progress; no polling
process or full-screen offscreen layer is added. Stack selection synchronization
still occurs only for a stack-origin preview. Its layer/focus ownership and the
modal shield remain until departure finishes. Desktop focus return also waits
for unmapping.

Private nested-Hyprland tests cover cold/cached PNG, large JPEG, GIF, video,
reopening during exit, retained Downloads, media readiness/focus, monotonic exit
progress, visibility changes, and reduced motion. A large opaque application
fixture stays behind Downloads; native client movement and resize are requested
through compositor dispatchers and their changed position/size are asserted.
These software-rendered fixtures are not a production GPU frame-rate guarantee.
Artifacts: ~/.local/state/quickintosh/reviews/quicklook-close-20261128.

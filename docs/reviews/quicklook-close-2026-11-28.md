# Quick Look presentation lifetime and stack ordering

A requested close previously made `visible` false before starting a timer that
made it true again. This could unmap/remap the native window before its short
client fade. Downloads also changed back from Bottom to Overlay on the request,
covering the preview while it was still fading. Media/fullscreen cleanup ran at
the beginning of departure and could change the closing frame/geometry.

The native window now stays mapped until a single explicit progress animation
finishes. Enter is 260ms and exit 230ms (scaled by ShellMotion, including reduced
motion). Scale and opacity follow the same progress, and interruption retargets
from the current value. The last image/video frame, zoom, rotation and fullscreen
geometry stay intact until unmapping. Playback pauses at the close request and
releases its source after the exit. First-video-frame decoding still starts
before the window maps.

QuickLookState exposes the actual presentation lifetime independently of the
open request. The modal shield and Downloads layer/focus ownership follow that
lifetime, so Downloads remains below Quick Look throughout departure. Desktop
focus return also waits for unmapping. Hyprland's extra popin animation is disabled
only for the Quick Look title rule; other windows and material settings are kept.

Private nested-Hyprland checks exercise cold/cached PNG, large JPEG, GIF, video,
reopening during exit, retained Downloads, media readiness/focus, monotonic exit
progress and native-visible state changes. They also cover immediate closing
with reduced motion. Software-rendered fixture results are not a GPU benchmark.
Artifacts: ~/.local/state/quickintosh/reviews/quicklook-close-20261128.

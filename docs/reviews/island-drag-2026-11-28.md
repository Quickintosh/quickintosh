# Island drag/shake interaction investigation

The reported freeze occurs after releasing a dragged file over the shake basket.

## Changes

- Confirm the native drop before deferring copied URL data to the action handler.
  Opening Transform/Files and updating tray state previously happened inside the
  native drop callback, before `accept()`. No QQuickDropEvent survives the callback.
- Retain the small 260×230 basket surface after preparation rather than destroying
  its QQuickWindow at each close. Closed/preparing surfaces have an empty input
  region and zero content opacity; their glass capture and position animation stop.
- Use the existing serialized material preparation queue, respecting the prewarm
  setting. Interactive shelf materials and expanded Island/actions hold balanced
  preparation leases. Hidden panel preparation yields while these are in use.
- No material, blur, icon, layout, animation duration or video quality changes.

## Validation and limits

Private nested Hyprland, temporary config, absent session bus, software rendering;
no profiler was attached to the user's shell. QML-profiler traces identified
background preparation overlapping interaction and expensive surface setup. The
native shake detector unit passes and emits only once per drag. Profiling/debug
heartbeat timings are not production FPS measurements or a global speedup claim.

`tests/check_island_drag_performance.py` exercises repeated opening/closing,
Files/Clipboard/widget page changes, capture state, input mask and real temporary
file insertion. It requires an explicitly private compositor. It does not simulate
a complete external application native pointer drag, or sending files to a phone.

The closed basket region matched its pre-open screenshot pixel-for-pixel. Tests
confirm ready=false while closed and preparation paused while presented. Artwork
and existing durations are preserved; verification of the original intermittent
freeze on the user's real external drag remains necessary after activation.

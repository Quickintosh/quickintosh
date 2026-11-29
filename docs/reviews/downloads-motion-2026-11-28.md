# Downloads magnification and popup motion

The physical monitor reports 239.997 Hz. The active shell reports maximumFps=0,
glassFps=0 and geometryFps=0: no artificial 60 Hz cap was added or removed.

Two changes stabilize the source icon while opening Downloads:

* Freeze the magnification pointer position while a stack is pending/open or the
  context menu is open. Hover geometry can otherwise move that position as the
  Dock itself shrinks, producing feedback during the scale-down animation.
* Publish stackOpen=true before clearing stackPending when the worker replies.
  This avoids briefly re-enabling magnification between pending/open states.

Separate the constant icon centers/spans from per-frame lens-layout calculations.
The base array is now rebuilt only when entries, icon size or orientation change;
animated strength still updates the exact same zoom/offset math.

Magnification uses a 180 ms InOutCubic transition with smooth start/end velocity.
The popup keeps its 240 ms entry / 170 ms exit durations and uses InOutCubic.
Both respect the existing motion scale/reduce-motion setting. Native glass,
image resolution, shadow and scenegraph refresh policy are preserved. No snapshot
cache is introduced for the popup or animated wallpaper background.

The deployment starts from the previous fully integrated runtime surface and
applies only these edits, preserving the validated backend interpreter, native
Dock glass and prior performance transforms.

The private desktop/Dock fixture verifies backend-ready, Downloads listings and
folder previews, followed by four open/close cycles with frame samples. It checks
that popup progress advances monotonically and magnification never reverses
while the popup enters. Software nested-compositor cadence is diagnostic only;
it does not establish 240 FPS on the user's physical GPU.

# Shared sound controls

The menubar uses the same PNG speaker family as the audio popover and Control
Center, including the slash across the muted speaker. Its PNG tint follows
`TopBarStyle.colorFor(screen, "right")`, so automatic, light, dark and custom
foreground modes preserve the same silhouette and target size. No duplicate
black artwork or alternate geometry is needed.

The small menubar glyph keeps full opacity and resamples the original PNG once
to its physical pixel size, without mipmaps. Its image bounds, center and tint texture use physical pixel dimensions
at the current screen scale, avoiding extra softening from fractional geometry
and multiple texture reductions. Larger panel glyphs keep their existing sizing.

“Sound Settings…” opens the `sound` route through SettingsLauncher, reusing the
existing Settings window when present.

Sound → Menu Bar → Show Sound in Menu Bar controls the entire volume target,
including its percentage and layout space. The setting defaults to enabled and
persists in `ShellConfig.options.topbar.volumeVisible`.

The Sound page reads default output/input volume, mute state and device lists
from Quickshell's PipeWire subscription while visible. It no longer polls audio
every two seconds. Existing backend actions still validate and commit changes.
Output, input and notification sliders display their local percentage while
pressed. During editing, native/backend updates cannot move the handle; after
release the preview waits for confirmation, with a bounded fallback if an action
fails. A default-device identity change cancels an old pointer gesture's commit.
Other settings retain their existing value formatting and commit behavior.

Validation: `tests/test_sound_live_settings_ui.py` extends the private menu/audio
harness with actual PNG rendering, cold/warm SettingsLauncher navigation,
held-pointer percentage checks, delayed backend snapshots and external PipeWire
updates. It uses two private null sinks and a synthetic source; no hardware
audio devices are involved.

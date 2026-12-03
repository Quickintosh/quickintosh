# Animated lock-screen wallpapers

The existing Lock Screen wallpaper target now accepts the same video formats as
the desktop picker. Its persisted `lockscreenPath` remains independent from the
desktop selection. Settings previews use the bounded thumbnail cache.

The native lock context owns one decoder while locked. The primary lock surface
provides its video output, and other displays receive the same frames through
VideoFrameRelay. No audio output is attached. Unlocking destroys the player
Loader. Reduced-motion, disabled animated wallpapers and the configured battery
pause policy use the static poster instead. Desktop fullscreen/game detection
does not suppress a visible lock wallpaper.

A bounded, single-thread FFmpeg task creates the full-screen fallback poster
atomically. Invalid videos retain the static fallback. Video readiness does not
become an additional gate in the native lock/authentication flow. The covered
desktop wallpaper pauses while locked and resumes from its saved playback
position afterwards. The existing
clock glass continues to sample the composed lock background.

Validation:

- Three poster tests: special-character paths and dimensions, preservation of
  source/previous cached image on failure, invalid-dimension rejection.
- Private compositor fixture: advancing playback, one decoder feeding two video
  outputs, player destruction on deactivation, static selection, corrupt-video
  fallback and recovery. Desktop wallpaper selection remained unchanged.
- Actual WlSessionLock/LockScreen/LockSurface in a separate HOME, runtime and D-Bus
  environment: native lock active, capture protection active, video ready, and
  playback position advancing from 166 to 866 ms between captured frames. No QML
  type/reference errors after fixing surface registration to wait for its screen.
- Existing clock material test passed. The separate Qt Test backdrop check was
  skipped because its runner was not configured; native lock screenshots instead
  exercised the composed video background and clock together.

No host locking, password entry or PAM authentication was used as a test.

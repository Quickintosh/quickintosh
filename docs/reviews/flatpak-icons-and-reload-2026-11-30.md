# Flatpak icons and session lifecycle — 2026-11-30

The live reload shortcut still invoked a full restart. Managed startup tried
`quickintosh-desktop-profile` before starting the service; the locally updated
package did not expose that host helper, so the shell stopped and never returned.
Managed restart now uses one systemd restart transaction, and managed startup
runs before standalone profile setup. The per-user installer migrates the old
F5 binding to the project's existing in-process reload binding.

Super+backslash now toggles Quickintosh without treating the operation as a
profile exit. Its stop/start round trip is covered by an isolated test.

GeForce NOW runs in Flatpak with class GeForceNOW, application ID
com.nvidia.geforcenow, and an absolute icon path in its desktop override.
The dock previously restricted process identification to Discord/Electron,
resolved sandbox executable links against the host filesystem, and treated
absolute icon paths as theme names. All three paths are corrected. Desktop
catalog aliases include X-Flatpak, while common wrapper executables are excluded
from executable aliases so unrelated applications cannot collapse into one.

Validation: 32 router tests and 21 dock tests passed, including nonexistent host
/app executable targets, Flatpak launcher aliases, PID reuse, managed startup,
managed restart, and the toggle round trip. The running dock reports the GeForce
NOW application ID and its existing PNG as a file URL. The original GeForce NOW
window stayed mapped with PID 896516 throughout the changes. Its process was
never stopped or restarted. The global reload shortcut completed successfully,
with no error and the same live shell PID. The service reported zero restarts.

The dock is automatically hidden while the game occupies the screen; its hidden
state is not evidence that the service has stopped. No game input was sent during
validation.

# Native drag lifetime — 2026-12-03

## Incident and reproduction

The main shell aborted at 21:59:49 while a desktop file was dragged to Discord.
Its own crash handler restarted it; systemd `NRestarts=0` did not reveal the crash.
The crash report records SIGABRT, `pure virtual method called`,
`__cxa_pure_virtual`, `QObject::~QObject`, and deferred event delivery.

In a private headless Sway session with the installed Qt 6.11.2 / Quickshell
binary, a minimal `Drag.Automatic` source in a Loader reproduced that abort
when the Loader was destroyed during a native drag. Sixty ordinary external
drags without source destruction completed. This establishes the dangerous
lifetime path; the original report does not identify which desktop model event
removed the source on that particular attempt. No Discord profile was used.

## Correction

A session-lifetime Item owns the native attached Drag. Disposable desktop,
Downloads, file-tray, Quick Look and Control Gallery items only request it.
MIME values, actions, preview URL and hotspot are snapshotted at initiation.
Connections back to an origin disappear automatically when that origin dies.
Concurrent starts are rejected. Desktop/stack drag flags belong to the broker,
so destruction of a delegate cannot hide the Dock mid-drag. Requested shell
reloads wait until the drag finishes and unwind through the event queue.

No new idle timer, native window, subprocess or per-frame polling is introduced.
The existing preview images, drag thresholds, negotiated actions and UI remain.

## Validation

- Unprotected source destruction: reproduced the native SIGABRT signature.
- Protected broker: 60 external-drag attempts with disposable origins, no abort.
- `tests/test_native_drag_lifetime.py`: 24 native pointer-driven drags passed,
  including 18 accepted external deliveries, rejected/cancelled deliveries,
  destruction of origins, multi-file payload integrity, competing-request rejection
  and idle-state recovery. Runs two separate shell processes, never a user app.
- All six affected QML components compiled with `Component.Ready` using the
  installed module paths and a private Wayland compositor.
- Adapter applied successfully to the installed generated source; Python syntax
  and staged diff whitespace checks passed.

The regression test requires `QUICKINTOSH_TEST_QS`,
`QUICKINTOSH_TEST_PRIVATE_RUNTIME` (under `/tmp/`),
`QUICKINTOSH_TEST_PRIVATE_WAYLAND`, and
`QUICKINTOSH_TEST_PRIVATE_POINTER` (built from `tests/fixtures/private_pointer.c`).
Run `python3 tests/test_native_drag_lifetime.py` inside that isolated compositor.
It uses temporary HOME/config/data/cache/state and no session D-Bus connection.

These tests validate the native transfer/lifetime path, not Discord's upload
server or every destination application. No live desktop was manipulated.

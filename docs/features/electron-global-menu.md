# Electron global menus

Quickintosh accepts both native D-Bus appmenus and an event-driven Electron main
process bridge. The bridge exports the application's actual menu and executes
its MenuItem callbacks. Applications without an application menu get the standard
Electron editing, view and window roles. It does not inspect chat content,
credentials or application renderer state.

The local Unix socket is mode 0600 and binds menu ownership to the peer's kernel
PID and UID. The focused window can belong to a child process of the exporting
main process. Disabled and hidden actions cannot be invoked. Changes are pushed
when menus or window focus change and refreshed when opening a submenu; there is
no permanent polling loop.

The existing Quickintosh client companion installer installs the main-process
bridge for managed Discord stable/Canary/PTB and writable Vencord/Equicord
patchers, including Equibop and Vesktop locations. Existing addons and backups are
preserved. Restart the affected client after installation; Quickintosh never
restarts chat clients or calls automatically. Sandboxed or read-only clients need
the companion included by their packager or an already supported writable mod.

# Dock application launch consistency

The pinned Ardia identity is `ardia`, which also names its command-line API.
Its installed application entry is `ardia-browser.desktop`, whose Exec launches
`~/.local/bin/ardia-browser`. Pinned dock entries previously bypassed that
DesktopEntry and ran their identity as a shell command.

The dock now resolves both pinned and recent application launches through
Quickshell DesktopEntries, like the application launcher. Shift launch uses the
same route. Existing windows still focus/cycle; special Launchpad/Settings items
retain their handlers; explicit commands without an installed entry retain their
fallback.

Validated with the real installed catalog: ardia resolves to ardia-browser;
kitty, spotify and discord-canary resolve to their own entries. The Ardia browser
wrapper opened a real `ardia` window successfully. A minimal QML harness executing
the actual dock functions verified normal/Shift DesktopEntry execution, custom
command fallback and running-window focus. Live shell soft reload completed
without error and retained its process ID. No browser profile or CLI was modified.

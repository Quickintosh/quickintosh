# Functional menus and shell localization

The menubar now routes fallback shortcuts to the window captured when the menu
opened. The worker confirms both its address and PID before focusing it, verifies
focus again before every step, and cancels if the original client disappeared or
another window took focus. It passes argument vectors and encoded Lua strings;
menu text is never evaluated as a command. A disabled item cannot invoke an action.

Native GTK actions retain their exported D-Bus owner, object path and item ID.
The broker reports a result rather than silently discarding missing owners or
D-Bus errors. Electron exports a versioned result protocol and retains the window
associated with the exported menu. Standard roles (copy/paste, undo/redo, zoom,
fullscreen, minimize and close) work even when a custom click callback is absent.
Older already-running bridge versions remain compatible until the app restarts. Electron’s native click wrapper receives its event, captured BrowserWindow and WebContents in the documented implementation order; application callbacks keep their own MenuItem wrapper semantics.
Unsupported roles are explicitly disabled. External application menu text remains
owned by that application's language setting.

Finder Help opens GNOME's current web documentation in the selected locale,
without depending on the optional local `help:` handler. Quickintosh Help opens
the project documentation. About opens the actual About UI, not a project web
page. File-location actions use `xdg-user-dir` and preserve the user's real folder
names. Failed launches/actions report a localized desktop notification.

## Action matrix

| Context | Menu/group | Expected route |
| --- | --- | --- |
| Shell | Apple About, Settings, installer, lock | Existing named shell interfaces/signals |
| Shell | Packages, Force Quit, Sleep | Checked launch; interactive Force Quit and session sleep |
| Shell | Restart, shut down, logout | Existing confirmation dialog and session action |
| Desktop | File/Edit/View | Desktop file backend, selection, clipboard, icon sizing/visibility |
| Finder | File/Edit/View/Go/Window | Native exported action when available; otherwise captured-client shortcut |
| Finder | Home/library/Trash/network locations | Checked file-manager launch, real platform user directories |
| Finder | About, view preferences, Help | Named UI/preferences action or localized official documentation |
| Terminal | File/Edit/View | Captured-client terminal shortcuts, preserving Ctrl/Shift semantics |
| GTK/Electron apps | Exported menus and submenus | Owner-verified native action; disabled/checked states retained |

Settings Back/Forward query the owned window history when its menu opens and disable unavailable directions. The captured application is retained while the menu layer temporarily owns keyboard focus, but a different real client is never ignored.

Menu labels and shortcut columns determine dropdown width. Dropdowns stay inside
the screen and long menus scroll at large UI scales. Keyboard navigation skips
separators and disabled actions and reveals the selected row. App-header overflow
uses the actual available menubar allocation rather than guessing screen space.

## Three offline UI languages

`modules/quickintosh/localization/catalogs.json` is the consolidated presentation
catalog: English, Brazilian Portuguese and neutral Spanish. Critical short labels
and context exceptions are in `authored.tsv`. The catalogs preserve old keys for
compatibility; data/route IDs, file paths, executable commands, user text and
provider/model names are not translated. Existing French support is retained.

The final build adapter runs after feature integrations, so new tools do not miss
an earlier translation pass. Both shell implementations follow the same locale. Shared Settings models pass source labels to presentation controls exactly once; legacy translated-key aliases resolve through the canonical English key rather than reintroducing an unrelated language.
The keyed island catalog retains lists and plural objects; fallback `qsTr` labels
are bound to the same live translation API. Catalogs load locally before a language
switch, with no online translator or runtime polling. `I18n.tr(text, context)`
adds optional context without breaking existing callers; number/date helpers use
the selected UI locale. Date formatting uses the QML Date locale overload with its custom format; singular/plural collection captions select the form before substituting the count. Material “Clear” and action “Clear” use distinct contexts;
conversation clearing remains the short label “Limpar” / “Limpiar”.

The owned Inteligence frontend follows the shell language instead of login LANG.
Warm reopens relabel controls without navigating the page, clearing the draft,
resetting task forms or translating conversation contents. Owned diagnostics and
accessibility labels are localized. No account or provider credentials are copied
into the catalog or tests.

The reviewed catalogs reuse existing Quickintosh translations and conventional
short terms from the installed GNOME/KDE gettext catalogs as vocabulary. The
remaining phrases were reviewed offline in context. Technical names and brands
retain their spelling; action verbs such as Open, Delete and Go are localized.
Placeholder counts, command fragments, whitespace and newlines are validated.

## Validation

- Unit/action tests cover missing clients, reused addresses, focus changes,
  malformed shortcuts, literal argument handling, failure/timeout reporting and
  platform user directories.
- Private D-Bus tests cover native menu export, invocation after focus changes,
  result delivery, and rejected owners. Electron tests exercise actual bridge
  packets, standard roles, retained windows, disabled actions and acknowledgments.
- `tests/test_shell_locale_menus_ui.py` renders real menu components on a private
  compositor/bus/HOME. It checks all Finder and terminal menu groups in three
  locales, label/shortcut allocation, real pointer activation of localized Help,
  checked command dispatch, real virtual-keyboard events, locale switching and context-sensitive labels. The keyboard tool only connects to the private Wayland socket.
- `--all-settings` additionally visits every Settings page. `--tools` adds Calendar, Translate, Terminal, navigation, activity-icon and clipboard surfaces; `--menu-categories` selects other exported fallback models. `--strict-fit` fails on clipped presentation labels, excluding editable text that intentionally scrolls. Clipped text is
  recorded per route/locale/scale so fitting fixes can be checked against the
  actual interface, not only catalog length.
- The independent Inteligence tests verify locale selection and DOM/task relabeling
  without credentials or microphone/call interaction.

Desktop session shutdown, physical lock authentication, calls, and browser account
flows are not performed on the user's live session during these tests.

## Reviewed build results

The reviewed build completed 948 private GUI scenarios: all 49 Settings
routes and six owned island tools in en/pt-BR/es at 100/125/150/200%,
Finder/terminal menus at those scales, plus Settings/Calculator/fallback
menus at 200% and thirteen external-app fallback models at 100%. No clipped
presentation text or QML binding/type/reference errors remained in those runs.
Editable text values intentionally retain horizontal scrolling. These tests
validate routing and presentation; they do not execute account-dependent actions
in every third-party application.

The production shell was applied with the existing compositor preserved and
reported ready without new QML errors. Physical authentication, session power
operations, provider credentials and live calls were not exercised.

## Full-header width regression

A follow-up test renders MenuBar inside the topbar's implicit-width/clipped slot,
instead of testing GlobalMenuBar alone. The previous circular budget collapsed
the global menu width to zero (slot 88px), hiding both labels and overflow.
The budget now comes from TopBar's independent maximum allocation; the logo/app
widths and overflow button are reserved before choosing visible labels.
`--full-header` verifies nonzero header geometry and pointer opening/Escape closing
of the actual header menu across languages and scales.

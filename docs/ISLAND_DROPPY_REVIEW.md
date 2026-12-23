# Island / Droppy adaptation

Scope: the island and tools launched by it. Existing Discord voice integration,
privacy controls and shell functions remain. Lockscreen and global Control Center
are outside this review. The feature inventory is in
[island-droppy-feature-matrix.json](island-droppy-feature-matrix.json).

References: [feature catalog](https://getdroppy.app/features),
[glass](https://getdroppy.app/features/glass),
[file tray](https://getdroppy.app/features/file-tray),
[widgets](https://getdroppy.app/features/widgets). Dynamic material deliberately
fades from black at the top to transparent at the bottom. Black and Liquid Glass
remain separate material choices.

## Implemented foundations

- Native dashboard mask and startup registration agree on alpha coverage with a
  narrow feather, rather than deriving another broad contour from the gradient.
- Rounded-surface texture dimensions and source viewport follow the current
  geometry and device pixel ratio. Fragment RGB stays premultiplied by alpha.
- Rebuild the shader in the pinned bundle. Use GLSL profiles compatible with Qt's
  default vertex shader; a GLSL 440 fragment paired with that default vertex can
  link unsuccessfully and make the whole panel invisible on Mesa.
- Shared tool scrollbars reserve content clearance, expand 4→8px on interaction
  and hide their track when idle. The remaining text-based favorite marker was
  replaced with PNG artwork.
- Toolbar glyphs use cleaned PNG assets, including the supplied laptop bitmap.
  Existing bitmap alpha is cleaned and resized; no glyph geometry is drawn by
  code. The supplied laptop keeps its partly translucent screen (about 42% alpha),
  solid white frame and base, and a fully transparent exterior.
- File tray keeps ZIP/folder actions when a selection exists, while the empty
  toolbar follows the reference's selection/basket/trash arrangement.
- The fixed Wayland buffer includes tall receipts and the navigation footer.
  Detail heights are clamped to the display with room for the footer; a 592-pixel
  buffer otherwise cuts off larger panels even when the internal layout is valid.
- Toolbar and navigation sizes follow the reference at logical display scale.
  Reference file-tray body is approximately 1050×380; local body is 720×260.
  Their width ratio is 1.458 and height ratio 1.462. Content inset 22 corresponds
  to approximately 32 reference pixels. This is a measured layout adaptation,
  not a claim that every screenshot is pixel-identical.

## Linux adapters

`dashboard_tools.py` is a bounded JSON worker. API credentials and product keys
live in Secret Service, not the preferences file, command line or provider error
logs. API adapters perform reads only. Provider configuration is explicit; no
accounts are created and no private credentials are embedded in the build.

- Keys: save/edit/reveal/delete in the login keyring; explicit one-paste clipboard
  copy, local purchase metadata and grouped paid/retail summaries. Blank-key edits
  keep the existing secret. Reveal clears on hide/lock and after 15 seconds.
- OpenRouter: current `/key` endpoint, regular-key limits, management-key account
  credits, per-key chooser, usage bar and optional refresh while visible. API
  contract verified against https://openrouter.ai/openapi.json. The balance card
  follows the reference grouping: remaining, used/limit, usage bar, period columns,
  last refresh and credits action. Missing data is not displayed as zero.
- AI Stats: local Codex/Claude token counters, cumulative-event deduplication,
  all-time/today/week/month receipts, local word counts and event activity time,
  bounded scanning, no transcript transmission. Daily receipt selection preserves
  the available local date index. Local Silver/Gold/Platinum milestones carry observed
  achievement dates and progress. The receipt follows the reference
  typography, compact leaders, date strip and original PNG rewards barcode.
  Prompt/tool-call counts deduplicate event IDs; the model label is taken only
  from recorded model metadata. Tool arguments and message text are not returned. Git metadata counts only repositories named
  in local AI sessions, within the home directory, with a separate bounded scan.
  Optional user-entered blended token rates give an explicitly labeled estimate,
  beside the entered monthly plan price; no price table or invoice is invented.
  Refresh choices are manual or 1/6/12/24 hours while the tool is visible. An
  opt-in local-time daily card uses persisted one-shot delivery through the island
  worker, pauses while locked, and opens the actual receipt when selected.
  AI co-author trailers count assisted commits; no commit message, author email,
  repository path or source text is returned in the receipt.
- Plane: configured workspace, optional single project or up to 20 projects,
  assigned tasks newest first, status/search/pinned views, plain-text details and
  first-assignment baseline tracking. New assignments publish local shelf activity;
  a normal initial load does not generate notification noise.
- Watchlist: Yahoo stocks/indices, CoinGecko coins and optional Alpha Vantage
  quotes, optional Twelve Data fallback after a Yahoo error, real normalized chart
  series, timestamp/range labels and stale caching. The fallback is off until its
  key is explicitly saved in Secret Service; it does not reuse other credentials.
  Twelve Data quote and UTC time-series contracts were checked using only its
  public demo endpoint, never a user account.
  Provider failures back off for five minutes; concurrent refreshes share a lock.
  One-shot crossing alerts and an opt-in ticker use a singleton monitor even when
  the widget is closed, pause while locked and publish through the existing shelf
  activity owner. Symbol choices and credentials stay local.
  Provider references: https://docs.coingecko.com/reference/coins-markets and
  https://github.com/ranaroussi/yfinance/blob/main/yfinance/scrapers/history.py.
- Sales: read-only Stripe, Polar, Lemon Squeezy, Dodo, Paddle, Gumroad and Shopify adapters; dated refunds,
  known fee/tax options, UTC day-versus-yesterday charts, per-provider breakdown,
  order list, daily goal and optional public reference-rate conversion. Unsupported
  conversion pairs remain separate and are explicitly flagged. Missing refund
  timing or fee/tax fields are never fabricated.
  Opt-in background monitoring publishes new-sale activity and a daily ticker.
  Amounts and series can be hidden locally or automatically during screen sharing.
  Sources: https://github.com/stripe/openapi, https://api.polar.sh/openapi.json,
  https://docs.lemonsqueezy.com/api/orders/the-order-object, and
  https://api.frankfurter.dev/v2/openapi.json,
  https://github.com/PaddleHQ/paddle-openapi,
  https://docs.dodopayments.com/api-reference/payments/get-payments,
  https://github.com/antiwork/gumroad/blob/main/app/models/purchase.rb,
  https://shopify.dev/docs/api/admin-graphql/2026-10/objects/OrderTransaction.
  Paddle uses captured payment timestamps and approved refunds; its cursor pages
  use the documented limits and ID ordering for adjustments. Dodo refund records
  with absent amount/currency are explicitly partial. Gumroad's price and fee
  fields are canonical USD cents, independent of display currency; refunded or
  disputed rows are excluded and flagged because refund time is unavailable.
  Shopify uses a fixed read-only GraphQL query with read_orders access, a validated
  myshopify.com domain and Secret Service token. It counts successful sales,
  captures and refunds, excluding authorization/test transactions, and flags
  truncated transaction lists. Fees/tax are retained when allocation is unknown.
  No real provider-account authentication was exercised in these offline tests.

Break reminders now have an independent local scheduler, three numerical daily
rings, adjustable intervals/goals, seven-day progress and a Monday summary.
The streak requires half of each daily goal and allows one grace day per calendar
week. Calls and raw microphone/camera capture defer reminders until two minutes
after capture ends. Locked time, quiet mode and suspension gaps do not advance
reminders. An idle episode can count one eye rest and stretch, never hydration;
water requires an explicit acknowledgement. The eye reminder enforces a real
20-second countdown before Done. A one-hour pause and daily counts survive
shell restarts in a private, atomic local file. The feature stays opt-in.
`tests/test_breather.py` covers synthetic-time behavior and
`tests/test_breather_monitor_ui.py` exercises the compiled QML/worker, actual
Done click, reminder activity and detail action on a private compositor. It
simulates capture state; it does not claim physical camera/microphone coverage.

The Home catalogue now includes Break Reminders. Its compact view shares the
same scheduler and counts with the full detail view, supports the existing
reorder/resize controls, and retains layout and progress across restarts. All
four slot selectors contain unique options. The private compiled Home test
checks real catalogue clicks, drag, resize, cancel, compact pause/Done, settings,
a narrow 125 px card and a simultaneous Monday summary/eye countdown without
text crossing the tool bounds. Captures wait for layout animations to settle.
Home slots adapt to the available row width without horizontal overflow or a
horizontal scrollbar. The empty Notes text wraps within its card; removing the
old scrollbar reserve also restores clearance below media controls.

Stay Awake now uses the existing native `KeepAwake` owner instead of an
independent island timer. Presets, a custom 1–480 minute duration and indefinite
mode share the native Control Center state. Timed sessions persist their original
deadline and expire normally after a shell restart. The existing desktop Wayland
inhibitor prevents display idle, while `awake_inhibit.py` holds a logind **idle**
inhibitor descriptor without spawning a child sleeper. Explicit user sleep and
locking remain available. A system-bus failure is reported without pretending
that system inhibition succeeded. Only the main desktop instance acquires the
FD; settings/tool views synchronize the same preferences without acquiring
another hold. Ownership tokens tolerate overlapping layer lifetimes. Game mode
retains the mapped idle surface only when Stay Awake is requested, with desktop
painting and keyboard capture suppressed. The native controls keep their original
`enabled`/`toggle` API.
Tests use an isolated D-Bus logind fixture returning a real Unix FD and an actual
Wayland idle monitor, including an occluding full-screen surface, stop/release,
deadline restoration/expiry and cross-process view synchronization. No host
logind inhibitor or user idle settings are changed by those fixtures.

The Live Activities list now reserves 16 px beside the shared hover-expanding
scrollbar, resolves each PNG icon through the event policy, and opens the
corresponding stocks, sales, AI receipt or break tool. An overflowing 24-row
fixture checks rail clearance, thumb expansion and the actual open action.

The island's Activity Icon settings now has a hover-expanding scrollbar and
16 px content reserve. A real wheel/pointer review reaches Restore defaults,
expands event overrides, and reaches the end of the 1634 px form in a 476 px
viewport with 6 px clearance beside the expanded thumb.

Media artwork now follows actual decoder readiness instead of testing whether
an artwork URL is nonempty. The small/portrait player covers, queue thumbnails,
compact island and media orb retain a PNG music fallback when a file is missing
or decoding/loading fails. A private HTTP fixture holds the image request to
verify the loading state, then releases a real PNG and verifies the fallback
hides. Empty/error/ready states, the native compact/orb assets, real queue GoTo
click, floating player sizes and queue/lyrics/output navigation are exercised by
`tests/test_media_polish_ui.py` against the built source. All media are synthetic;
no real Spotify session or user audio devices are used.
The Linux queue deliberately uses the player's MPRIS TrackList capabilities:
GoTo plays a selected track immediately; AddTrack/RemoveTrack require edit
capability. The [TrackList specification](https://specifications.freedesktop.org/mpris-spec/latest/Track_List_Interface.html)
does not expose a generic MoveTrack method, so this is not presented as Droppy's
Apple Music queue reordering. The Spotify bridge likewise does not invent an
unsupported reorder operation.

These are working foundations, not yet full parity with every Droppy extension.
Remaining parity work includes expanded-state visual and interaction reviews,
sales-provider account validation, which requires configured read-only credentials. Surviving AI code attribution is unavailable from co-author trailers;
the receipt does not pretend that git authorship proves ownership of source lines. Proprietary macOS integrations
and Droppy-hosted services have explicit equivalents or limitations in the matrix.

## Validation

- Offline adapter contracts cover secret separation, license round trips, key
  preservation, URL validation, account-assigned tasks, quotes, usage, refunds,
  pagination, malformed payloads and local usage deduplication.
- Bitmap tests check registered assets, transparent optical gutters, centering and
  laptop screen coverage.
- `tests/review_island_surfaces.py` captures real QML in an explicitly private,
  matching Hyprland compositor and fails on QML errors, binding loops or shader
  pipeline/link failures. It records geometry and adapter states with synthetic
  data and a separate HOME/runtime. Never run it against the user's compositor.
- A successful bundle build alone does not prove visual or provider-account
  behavior. Provider calls require the user's configured account and have not
  been exercised against their credentials.

## Additional screenshot corrections

The final compiled bundle is exercised in the private compositor, separately
from the user's desktop:

- Real MPRIS red, blue, missing and empty artwork changes update both the floating
  player and island queue. Artwork sampling does not paint a miniature cover on
  the panel. Gradients retain at least 4.5:1 contrast for white text over a white
  underlay; artwork decoding still uses the existing PNG fallback.
- The output selector is a complete antialiased 30 px circle with radius 15 px,
  inset 18 px from the floating window. Pixel spans and input/output switching
  are checked in the rendered interface.
- Native materials are now persisted and committed by an actual compositor
  configuration reload even when preferences contain no custom overrides. A
  queued startup declaration alone previously left the legacy contour mask
  active. The baseline uses alpha coverage with a narrow feather and survives
  reload; restoring defaults keeps that baseline.
- The laptop PNG's translucent screen and solid frame are checked independently
  of its transparent exterior. Only existing bitmap alpha was cleaned.
- Finder's path field and Cancel button share one rounded focus group. A native
  completion model with one suggestion no longer inherits the scrollbar's
  minimum height. Compiled GTK tests exercise 1/4/1 row changes; an actual
  isolated Finder test accepts a suggestion and opens its folder by keyboard.

These checks cover synthetic media and temporary folders. They do not imply
validation against private provider accounts or every item still marked
`existing-review` in the feature inventory.

## Home toolbar and audio follow-up

The Home options glyph retains its 26 px hit area and position, but its background
and border are transparent in idle, hover, pressed and keyboard-focus states.
The menu still opens. Navigation uses one shared primary/secondary foreground
rule for active/inactive Home, tray, Widgets and favorite buttons; the previous
replacement template had lost the earlier color rule. Lyrics now uses a generated
white serif **L** PNG rather than the generic text **T** glyph, without changing
text-tool icons. The original generated asset is identified in bitmap provenance.

`test_audio_streams_ui.py` launches an entirely separate PipeWire graph with a null
output endpoint and silent synthetic input and a policy-only WirePlumber instance. Actual UI clicks
change native stream volume, mute and reset; input/output lists remain separate,
removed streams disappear, and re-created applications recover their volume from
WirePlumber. Its default `node.stream.restore-props` supplies persistence; the
shell does not maintain a competing per-application volume database. No physical
audio devices, host sound server or private media are used by this test.

The final compiled captures are [Lyrics L](reviews/island/lyrics-l.png),
[Home selected](reviews/island/navigation-home-tones.png) and
[Widgets selected](reviews/island/navigation-widgets-tones.png). The icon was
generated with the built-in image tool using this brief: “one white bold serif
uppercase L, matching the supplied T reference, no outline/shadow/background or
label, optically centered on a transparent square.” Deterministic processing
removed alpha noise and normalized the existing raster glyph; it did not draw
the letter. Idle/hover/press/release captures verify shared navigation colors,
activation, and decoded `icons/review/lyrics.png`; Home options additionally
checks keyboard focus and opening the menu.

## Battery material and cached devices

The optional **Use black shelf material on low battery** setting defaults on.
It uses the existing UPower laptop owner and its 15% low threshold, only while
unplugged. It temporarily overrides the shelf and floating file tray background;
it does not change the selected material or power profile. Charging, recovery
above 15%, a desktop without a laptop battery, or disabling the option restores
the selected finish. This implements the low-battery behavior described in the
[Dynamic Glass reference](https://getdroppy.app/features/glass).

The battery inventory already retained disconnected devices for 24 hours, but
the view accidentally filtered them out before applying its dimmed state. The
filter now retains valid cached rows so that state is reachable, as described
in the [Batteries reference](https://getdroppy.app/features/batteries).

The compiled private UPower test covers low charge, recovery, charging, disabling
the override and no laptop battery. It checks the actual background alpha as
well as the selected setting, and renders both connected and dimmed cached
devices. Physical battery discharge was not performed.

## System statistics selection and sources

The paired view keeps the CPU ring on the left and RAM ring on the right, as
in the reference video. Its options menu can select CPU, RAM, GPU, disk space,
battery, network or temperature independently for either side. Selecting the
other side's metric swaps the pair. **Show all statistics** exposes all seven in
a grid with a shared scrollbar and reserved content clearance. Selections persist
in the existing utility preferences.

CPU, RAM, disk, network, temperature and battery reuse the existing native
resource/UPower owners. The GPU probe reads valid DRM `gpu_busy_percent` sensors;
if absent, it can use installed `nvidia-smi` with an 800 ms deadline. Multiple
adapters report the busiest valid reading. Unsupported sensors render an em dash
and “Unavailable”, with no fabricated zero or graph. NVIDIA execution is tested
with a controlled CLI fixture, not physical NVIDIA hardware.

Network values use bytes per second and an explicitly labeled upload rate. The
network graph scales to its observed history peak; its ring expresses the same
relative scale, not a claimed percentage of link capacity. Other ring values are
percentage readings, except temperature, which shows its real Celsius value.
Extra histories sample while visible even when a value is unchanged. The view
releases its resource watcher when hidden.

Six offline tests cover GPU validation/fallback/deadline and preference storage.
The private compiled UI test clicks both metric submenus and the all-statistics
option, checks mirrored rings, verifies each metric, scrolls to the last card,
simulates GPU source loss and verifies watcher release. Closed-shelf sustained
usage alerts and a menu-bar readout remain separate pending parity work.

## Sustained resource alerts

Resource alerts are explicitly opt-in through the statistics menu. The desktop
claims the monitor once; settings and detached tools cannot start background
sampling merely by loading the singleton. Enabling the monitor holds one native
resource watcher; releasing the desktop or disabling alerts releases it.

CPU, RAM and GPU alert at 90%, disk space at 95%, and CPU temperature at 90°C,
after two continuous minutes. Each episode produces one short island activity.
Recovery five points below the threshold rearms it. Missing sensors, a sampling
gap over six seconds, clock reversal, locking, Do Not Disturb or game mode break
the continuity instead of triggering a stale warning. Normal samples never
produce periodic notifications. The existing PNG CPU glyph supplies the alert.

The deterministic clock test covers duration, deduplication, hysteresis, sensor
loss and sleep gaps. The private UI test accelerates only the clock and sample
schedule; it runs the compiled owner, backend and actual closed island activity
without opening the statistics view or loading the host CPU artificially.

## Local calendar editing

The calendar now stores local events and tasks in a transactional SQLite
calendar, alongside the existing read-only `khal` agenda when configured. Its
detail view can create/edit events, handle all-day or multiday dates, add notes,
complete/reopen tasks, assign priority, create lists and toggle list visibility.
Deletion requires a second confirmation. Revisions prevent a stale window from
overwriting or deleting an item changed elsewhere. The compact card opens the
detail view; month/day navigation selects the visible agenda.

The detail view now exposes quick task capture, accepting explicit ISO dates
and today/tomorrow in English or Portuguese, with `@list` selection. A successful
capture selects its date and clears the input; rejected captures retain the text
and show an error outside the input. The field stays disabled during submission
to prevent duplicate requests. No natural-language claim
is made for unsupported expressions. External Google/Apple accounts and remote
CalDAV synchronization have not been connected by this local editing slice.

Ten offline tests cover CRUD, restart persistence, stale revisions, date/time
validation, task completion, list visibility, Unicode and parameterized SQL.
The compiled UI test creates and edits an event through the form, completes a
task, confirms deletion and checks the actual SQLite rows. It also creates a
list, hides and restores its tasks, exercises capture/error/recovery, and clicks
month/day navigation. Calendar day highlights remain square circles inside
variable-height cells; the previous-month button rotates its existing PNG to
point left. The test checks both the geometry and PNG orientation.

The output button's old 44×40 dimensions and 16 px radius produced a flattened
rounded box inside a 40 px transport row. It now reserves a 40×40 square with a
20 px radius, keeping its PNG glyph centered within the row.

The legacy AI panel records an explicit error state and keeps its input usable
through recording, credential and command errors. The subsequently merged
`dc26fbbb`/`4649d7f0` changes remove the optional clear/history footer entirely;
those friend changes are preserved. The earlier conditional-footer experiment
is superseded. Its current regression covers normal messages, streaming error
recovery and usable typed input without restoring removed controls.

## Hover-mask follow-up inside the complete Home shelf

Testing only an isolated media card missed a real clipping condition: its final
transport row ended flush with Home's clipped content. The output button's
hover lost its final two raster rows. The media and Pomodoro layouts now keep
4 logical pixels of internal clearance below the transport row. Square icon-only
buttons use half their actual dimension as the radius, including 36 px timer
controls and 40 px queue controls. Text buttons and rectangular navigation
controls retain their existing shape.

The full Home test covers output, queue, start/pause focus and reset at Qt scales
1, 1.5 and 2, recording hover, focus and pressed states. Pixel masks check complete
vertical coverage and symmetric curvature with device-raster phase accounted
for. It also checks the actual button and clipped-parent geometry.

The legacy AI footer keeps its working clear/history actions. Their widths
follow translated text plus 28 px padding, and the Portuguese clear action is
**Limpar**, avoiding both the old mistranslation and the longer label. No claim
is made that macOS defines a universal layout for third-party AI chat footers.
The existing rounded glass style and error-state hiding remain.

## Command Center action audit

The Batteries and Quick Translate tiles declared a widget destination but the
catalog activation handler only inspected page numbers. Clicking them therefore
passed an undefined page instead of opening their detail. The handler now sends
widget destinations through the detail signal and ignores undefined page routes.

Catalog tiles also support Tab focus, Return and Space activation, with a visible
focus border. Existing PNG glyphs, labels, pointer feedback and layout remain.
The private UI test clicks all 33 non-launcher tiles and checks the exact emitted
destination. It also checks right-click favorites, favorites/search filtering,
Home assignment and actual private keyboard activation. The five external app
launchers are not executed by that test, and this destination audit does not
claim to verify every function inside the opened tools or remote accounts.


## Per-device low battery alerts

Batteries now has opt-in alerts with 5–50% threshold presets and independent
switches for each device. Laptop warnings are excluded by default because the
shell already owns native power warnings. The desktop ownership set runs a
single 30-second monitor across outputs, without requiring an open battery view.
Quiet mode, lock and game mode suspend monitoring.

An alert appears once below the chosen threshold, stays latched while the device
is low (including across worker restarts), and rearms after recovery by five
percentage points. Charging or disconnected devices do not alert. The worker
commits its episode state only after the shell acknowledges delivery, so entering
quiet mode during a query cannot silently consume a pending alert. Existing
UPower/KDE Connect data and the 24-hour dimmed cache remain in use. No Apple-only
broadcast capability or physical-device coverage is implied.

Eight offline contracts verify episode/state/preset validation. The compiled
private UPower test clicks settings, changes the threshold, toggles a device,
observes the actual battery PNG/title/value in the closed island, checks repeated
polls and recovery, pauses in quiet mode, releases ownership and verifies saved
settings plus worker delivery acknowledgements across processes. The earlier
low-battery material/cache test also passes. Screenshots were inspected for the
settings and rendered alert. Physical Bluetooth and phone hardware were not used.

## Compact calendar overview and status-area readout

The calendar month grid now uses 28 px day rows and only the five or six weeks
required by the selected month. Its overview requests its natural detail height
instead of stretching through a fixed 540 px panel. Editing still gets the full
form height; list management retains its own height. The week number follows the
selected day. Compiled event/task/list/capture/navigation checks pass, and the
rendered empty overview was inspected against the reported stretched layout.

System Stats now offers an optional **Show in menu bar** action. The compact
readout follows the selected pair of metrics, uses tabular figures and reserved
value widths, and opens the statistics page by pointer or keyboard. Its readings
share a single resource owner across outputs, consolidate sampling with alerts,
and stop when the readouts disappear. GPU polling is only requested when needed.
Missing data remains unavailable rather than being displayed as a zero.

The compiled real StatusArea test exercises the actual options menu and clicks,
checks unchanged 76 px width from 9% to 100%, unavailable GPU, two readouts with
one sampler, hidden-window release, Return activation and persisted preferences.
Existing metric selectors/history and closed-island alert regression tests pass.

## Normal streamed replies restore the AI actions

A private reproduction found that a normal streamed reply after a previous error
left `errorState` set, hiding **Limpar** even though normal text was displayed.
Nonempty stream chunks and successful final content now clear that stale state.
The extended test sends a normal message with network dispatch stubbed, reproduces
the old error-to-stream failure, then verifies recovery, the short Portuguese
label, spacing, actual clear/history actions and error-only footer hiding. This
does not require sending conversation contents to a provider.

## Function-specific catalog PNGs

The Command Center now uses distinct assets for its 38 actions. Eight generated
PNGs replace ambiguous placeholders: calculator, emoji, translation,
teleprompter, code tools, break reminders, notes vault and API cloud usage.
Existing appropriate assets replace other incorrect repetitions, including the
terminal, command key, target and AI spark. Home editing and Action Ring follow
the same role mapping. Labels, layout and activation destinations are preserved.

The compiled catalog test verifies all 38 loaded PNG source paths and distinct
assets, including the calculator rather than a grid fallback. All 33 internal
pointer destinations, favorites/search, Home assignment and native private
keyboard activation still pass. The updated catalog was visually inspected at
its real size. PNG provenance and the generation brief are stored with the assets.

## Previous/next track activation motion

The official Now Playing video was examined at its native 60 fps, including
54 consecutive frames around the next-track click. The observed symbol sends
one triangle outward while a replacement enters, then settles back to the pair
in approximately 400 ms. The recording's circular click annotation is not an
application control and is not reproduced.

`SkipGlyph` animates three raster triangle copies with directional travel,
opacity and scale. The fragment is an exact crop of the existing generated
forward PNG, not a programmed glyph. Idle rendering retains the existing
previous/next assets. Both media controls share the component, including the
floating player. `ShellMotion` preserves reduced-motion preferences; playback
availability and MPRIS actions are unchanged.

The private UI test records every rendered frame, checks finite reset and
reduced motion; the observed active interval is approximately 363 ms at the
capture cadence. Captures are composited with their alpha preserved for review.
The real private MPRIS fixture verifies one Next and one Previous call from their
actual buttons, without duplicate dispatch. The existing media, artwork, queue
and floating-player regression passes. This is a reference-informed motion
adaptation; it does not claim identical pixels between different raster glyphs.

## Home editor interaction and calendar clipping

The cancel/done circle centers were 13 px below the catalog circles. Their
38 px controls now sit 4 px below the top of the 46 px option cells, giving all
three the same center. The horizontal catalog has an explicit viewport height,
a shared transient scrollbar and wheel handling for either axis, including
pixel deltas. Top drag handles keep their pointer grab, use the cursor hotspot
and highlight eligible destinations. Save/cancel slot and weight snapshots
are preserved.

The extended compiled Home test uses a native virtual pointer confined to the
private compositor. It drags in both directions, scrolls with vertical and
horizontal wheel events, measures the circle centers, checks resize/cancel and
verifies saved slots/weights after restarting the private shell. Physical
mouse/touchpad hardware was not exercised. A frozen test clock had caused the
pause deadline to be in the past by the time this regression ran; the fixture
now starts at the actual test time.

The calendar's quick-capture field crossed its ancestor clip by 2 px. Page
loader dimensions subtracted the outer padding but omitted the panel's 1 px
border on each side. Destination-size layout now subtracts both borders;
the panel size and glass material stay intact. Before/after captures show the
rounded lower field corners rather than the previous flat cutoff. The same
calculation serves all loaded pages, so other flush-edge controls get the fix.

Compiled calendar checks cover five/six-row months at Qt scales 1, 1.5 and 2,
black/glass/dynamic materials with low-battery fallback disabled in the fixture,
and every clipping ancestor's field bounds. Existing event/task CRUD, list
visibility, quick capture, error recovery and month/day navigation pass.

## Quick Terminal and related form edges

The reported Terminal cut is the same page-border mismatch fixed above.
A dedicated actual-tool test reproduces the previous -1 px left overhang of
both Terminal fields and verifies 0 px overhang in the compiled replacement.
Developer Tools, Teleprompter and Quick Translate have the same before/after
result across three materials. A real printf command runs in the private HOME
and its output appears in the output area. Terminal before/after captures
were visually inspected; no additional styling workaround was required.

## Translation runtime, language selection and optical alignment

The shell launcher now includes the pinned Translate Shell dependency instead
of relying on a host-installed `trans`. Source language can be Automatic or
one of ten languages; target has ten explicit choices. Original text and
translation remain visible side by side in the expanded panel. Language/input
changes invalidate stale results. Clear, copy, cancel and provider errors
preserve the existing worker and stdin-only transport.

The compiled UI test opens and clicks both real language popups and runs the
actual Python worker against a local process fixture, including error/recovery,
cancellation with child cleanup and clear. A final UI request replaces only
the fixture executable with the bundled translator: public test text
“Good morning” returns “Bom dia” through the actual Google provider. No user
conversation or account data is used. This confirms the current network path,
not a guarantee of future third-party service availability.

The supplied laptop PNG has an alpha centroid 6.263 source pixels below its
canvas center because of the heavier base. A proportional vertical placement
offset balances that same PNG without changing its drawing, size or button.
The old compiled glyph fails the measured center check; the new one passes at
Qt scales 1/1.5/2, along with circular silhouette/clip checks in idle, hover,
pressed and keyboard-focus states. Fractional raster phase permits half a
logical pixel of coverage variation. The captures were visually reviewed.

## Image viewer Ctrl+wheel

Quick Look's existing cursor-anchored image zoom now explicitly accepts both
mouse and touchpad devices. The footer still uses the same zoom property;
window layout, font sizes, image controls and ordinary scrolling are unchanged.
The input/image coordinate calculation remains bounded to 25–500 percent.

A new test loads the actual compiled floating viewer, clicks its +/- controls,
checks the percentage and cursor anchor, scrolls without Ctrl and drags both
real scrollbar thumbs after image overflow. Window/font dimensions stay fixed.
A test-only Qt plugin also sends distinct Mouse and TouchPad wheel events
(including touchpad pixel deltas and Begin/Update/End phases) to the real
QQuickWindow, exercising its normal event delivery and production handlers.
It does not set the viewer zoom or call a substitute handler. Its sender refuses
non-private runtimes. Build it with `tests/build_wheel_input_helper.py` against
the viewer's matching Qt base/declarative directories; pass its output import
root using `test_quicklook_zoom_window_ui.py --qt-input`.

Physical mouse/touchpad hardware was not tested. A Wayland virtual-keyboard
modifier attempt was unreliable in the isolated compositor and is not counted
as a passing input test; the distinct-device checks above use actual Qt events.
The full viewer screenshots, zoom anchoring and scrollbar state were inspected.

## Contained Home cards and soft catalog edges

Home options now occupy a separate transparent toolbar above the widgets,
instead of overlapping Weather. The toolbar preserves its 26 px click target
and stays transparent in idle, hover, press and keyboard focus. Editing has
12 px side/bottom insets and a 28 px handle row. Weather uses the existing
outer edit/card frame instead of painting an additional cap inside it. Home
height includes the toolbar/edit insets, retaining useful widget content space.

Actual populated forecast fixtures exposed hourly temperature clipping in
short cards; responsive margins, type and spacing now fit all four hours. The
same test exposed the media seek bar's implicit minimum width pushing the
remaining-time label outside a narrow card. It can now shrink, and narrow
transport cells use 36 px while retaining the same actions and glyphs. Missing
cloud-family aliases resolve to the existing cloud PNG instead of a document
fallback. These aliases do not invent new weather-condition artwork.

The scrolling catalog uses a nine-sample shader over its 24 px side regions:
blur and alpha fade increase only toward an overflowing edge; the center is
unchanged. It is not a blur of the entire toolbar. Tests compare the rendered
parent including the final effect (grabbing the layer item itself returns the
unprocessed source in Qt), verify low outer alpha, blur spill beyond the hard
source silhouette and near-identical center pixels. PNGs are composited with
alpha preserved for visual inspection.

The final compiled test passes 16 combinations of edit/normal, framed/plain,
narrow/wide and available/unavailable forecast, plus the transparent options
states and pixel checks. Existing native-pointer reorder, wheel, resize,
save/cancel/restart checks pass, as does the real private MPRIS/media/floating/
queue/artwork regression. No user player or call is used.

## Compact rotating artwork

The small record previously rotated a stencil-clipped container, including its
circle mask. Fixed-angle captures showed angle-dependent border coverage. The
same photo now rotates under a stationary analytic `ShelfRoundedSurface`
contour. Decode dimensions follow device scale at four source pixels per
logical pixel, with a 96 px minimum; the orb also gets scale-aware decode,
smoothing and mipmaps. Artwork identity, speed (14 seconds), play/pause and
reduced-motion behavior remain unchanged.

| Before | After | Evidence |
| --- | --- | --- |
| Rotating stencil and image | Stationary alpha contour; rotating image | Five identical angle poses at three Qt scales |
| 96 px source at every scale | 96/132/176 px in this 22 px fixture | Actual loaded source dimensions |
| Maximum mean alpha variation 3.08%/2.53%/1.85% | 0.47%/0.55%/0.51% | Full RGBA pixel differences relative to angle zero |

The private MPRIS fixture supplies an owned color-pattern image. Twelve moving
captures prove actual pixel changes (a render-thread `RotationAnimator` does
not report its current angle through the QML property). Two-frame comparisons
also prove paused and reduced-motion images stay still. Before/after contact
sheets were composited on the same background and visually inspected; this
repairs texture/mask handling, not missing detail in a low-resolution upstream
album image. The actual MPRIS, floating/queue, missing/loading artwork and skip
button regression passes. No user player or media account is used.


## Notification and lyric scrolling audit

The island notification and lyric lists now use the same scrollbar as the other
tools. Their content reserves 16 px, leaving 6 px before the 10 px rail. The thumb
expands from 4 to 8 px on interaction; an empty list has no visible thumb, even
under the pointer. Long artist labels are bounded to 40% of the lyric header.

The private notification review sends twelve real freedesktop notifications to
the actual service. Qt pointer/keyboard input exercises the thumb, reply field,
actions, dismiss and Do Not Disturb. The private sender receives the real
NotificationReplied and ActionInvoked signals. No host notifications or account
are involved. Captures wait for the last rendered fade frame before checking
that the empty rail disappears.

The lyric review supplies local LRC to the original parser and uses a real
private MPRIS player. Eighty wrapped lines retain clearance; clicking the
20-second line sends SetPosition with 20000000 microseconds. Provider lookup is
isolated from this test, and physical mouse/touchpad hardware is not claimed.

The file-operation audit also runs actual local U2Netp inference on an owned
synthetic image: output alpha spans 0–255, dimensions remain 192×192 and the
original hash is unchanged. This verifies the installed model/CPU workflow;
it does not rate segmentation quality for arbitrary photographs.


## Known word timing in lyrics

The shared parser accepts Enhanced LRC word markers (`<mm:ss.xx>`) alongside
ordinary LRC line markers. Explicit word times drive the active line's white
and muted spans; the text is escaped before rich rendering. Multiple line
stamps preserve repeated lines and shift the supplied word times relative to
the first occurrence. Invalid word order falls back to whole-line highlighting.
Line-only lyrics remain line-only: no karaoke timing is guessed from word length
or a provider response that lacks word times.

Six standalone JavaScript tests cover ordinary LRC, Unicode, CRLF, repeated
stamps, explicit word spacing/punctuation, invalid order and safe markup. The
actual compiled Qt view, fed an owned timestamp fixture through the native
service, changes word colors at real private MPRIS positions 20.2 and 21.6
seconds. Both rendered states were inspected, and ordinary LRC scrolling/seek
passes separately. This verifies supplied timings; it does not promise that
LRCLIB or any particular player supplies word-level data for every song.


## Dismiss an expanded notification by swiping up

The expanded notification content now recognizes an intentional upward drag and
routes it through IslandBody's existing notification-done signal. Short,
horizontal and downward drags do not dismiss. Each gesture uses its own offset;
repeated gestures do not accumulate old displacement. Reply editing disables
the swipe recognizer so a draft is preserved.

`tests/test_notification_swipe_ui.py` uses the actual compiled IslandBody and Qt
pointer events. It verifies two consecutive dismissals, ignored directions,
protected reply text and the existing reply/send/done route. Its notification
object is an owned fixture; the separate native notification shelf test covers
actual freedesktop D-Bus reply/action signals. Physical touch hardware is not
claimed. The reply-state capture was visually inspected.


## Compact notification input

Compact notification dismissal uses the same native notification-stack owner as
the expanded card. The drag threshold accounts for the small amount of space
between the capsule and the top of the display: a 12 px upward motion from its
center is sufficient, while short, horizontal and downward drags are ignored.
Only notifications receive this behavior; media, calls and other activities keep
their existing controls.

The existing wheel handler also accepts upward mouse/touchpad scrolling for a
compact notification. A smooth gesture cannot remove another item before its
ScrollEnd, and a short debounce prevents repeated wheel events from immediately
clearing the stack. The private test exercises the actual Island owner, checks
stack advancement and final flash removal, and sends distinct Mouse/TouchPad
QWheelEvents through the matching Qt test plugin. It tests simulated device
events, not physical mouse/touchpad hardware. The compact capture was inspected.


The compact gesture test also sends four touchpad updates spaced 160 ms apart,
so one gesture lasts 480 ms and outlasts the 350 ms wheel debounce. It still
removes exactly one item. A second gesture removes the next item. This exposed
an actual recovery issue when the last item disappeared before ScrollEnd:
resetting the wheel gate now happens outside the notification-only branch,
even after the island has switched back to its resting activity. The final
compiled test covers that empty/refill/repeated-gesture sequence.


### Reviewed Linux cache and log cleanup

Storage now offers a review sheet listing eligible paths and complete sizes, with
individual selection and explicit Move to Trash confirmation. Review and apply
run in a dedicated worker, leaving the island responsive. Original documents,
configuration and application data are outside this cache/log operation. Build
outputs under the cache root are eligible; arbitrary project build directories
are not guessed. Explicit project outputs, optional scheduling and reviewed
application leftovers are implemented in the following sections.

Scans are bounded by time, entries and file count; linked/special files and
incomplete trees are excluded. Approval expires after fifteen minutes and is
consumed on apply. Every selected item is checked against its reviewed metadata
before anything moves. GIO Trash failures are reported separately from successes.

`tests/test_cleanup_ops.py` passed all seven cases, including real GIO Trash in a
temporary HOME. `tests/test_cleanup_shelf_ui.py` passed against the compiled
source with a real backend worker and pointer click on Move to Trash; the
recoverable output contents were checked and both review/result screenshots
were inspected. The private fixture adds only a popup-observation alias. No user
cache was cleaned during these tests.


### Explicit project build outputs

The cleanup sheet also accepts up to eight explicitly chosen project folders.
Recognized Cargo, Node, Python and CMake markers permit only their known generated
outputs; CMake `build` additionally requires `CMakeCache.txt`. It does not discover
projects recursively or guess that an arbitrary `dist`, `build` or source folder
can be removed. Home/private roots, redirected ancestors, linked outputs and
remote URIs are rejected. Folder selections accepted while a review is running
are queued for the following review, rather than silently discarded.

Project outputs appear before cache/log rows and require manual review each time.
They cannot join the weekly schedule. Approval rechecks markers, paths and the
entire selected inventory before the first GIO Trash operation. Sources remain
in place and successful removals are recoverable from Trash.

Fifteen backend tests and the compiled native cleanup UI passed in temporary
homes. UI coverage includes real folder-picker opening, an accepted selection
queued during a deliberately delayed real worker, manual-only project selection,
confirmation, recoverable Trash, and the existing cache schedule/application-data
regressions. The picker acceptance handler was invoked by the fixture; physical
selection in the OS dialog and seven-day endurance were not tested.

### Optional weekly cleanup

The review sheet can opt selected, already reviewed locations into a weekly
cleanup. It is disabled by default. Approval records the original location's
device and inode; a replaced or recreated directory must be reviewed again.
Only locations whose complete tree has been unused for seven days are moved
to Trash, and new locations are never silently added. The sheet also offers
Disable weekly cleanup. There is no service installed outside the shell.

Nine backend tests cover persistence, explicit opt-in, due dates, recent-use
protection, replaced-directory protection, no new locations, and actual
recoverable Trash contents. Dates are advanced in the private fixture; no
seven-day wall-clock endurance test or user-data cleanup was performed.


### Local application leftovers

User-managed local launchers and AppImages can review matching configuration,
data, cache and state locations identified by the exact reverse-DNS desktop ID.
Names and executable substrings are not used to guess ownership. Flatpak data
remains supported. The review shows every eligible path and complete size in a
scrollable area. Linked, special or oversized trees are kept.

Personal-data removal remains explicitly optional. It now requires a review less
than fifteen minutes old, and every reviewed item is rechecked before uninstall
starts. Changed data blocks the operation; data appearing after review remains
untouched. Launcher/AppImage and selected data go to GIO Trash. Six additional
backend tests cover actual reversible uninstall, exact identities, unchanged
default behavior, missing review, stale data and newly created data.

### Super+P launcher search edit menu

The real Super+P binding routes through `rice launcher` to the integrated
Spotlight application launcher. Its search field previously inherited Qt's
unstyled native context menu. It now uses a local Basic menu with the shared
neutral surface, 30px rows, visible disabled states and rounded selection.
Right-button handling is confined to the search field; normal pointer editing,
IME and text shortcuts are left with the native TextField. Menu coordinates are
clamped to the window overlay, including near the screen's lower-right edge.

`tests/test_launcher_edit_menu_ui.py` runs the actual compiled SpotlightWindow
in the private compositor. The clone adds only references to the native field,
menu and window for observation/input. Native Qt clicks exercise right-click,
Cut, Paste, Undo, Redo and Escape; native Ctrl+Z remains functional. Dark and light
surfaces, disabled-item colors and edge containment pass, and their screenshots
were inspected. The initial unregistered QML component was caught and fixed
before deployment. No user clipboard was accessed by the isolated launcher.

### Finder internal corner fill

The inset sidebar's 6px spread shadow left transparent wedges around its 20px
corner arcs. The neutral frame now covers those wedges with an outward shadow
shifted away from the content. Its initial content-facing edge extended 10px, so it
cannot cover the neighbouring navigation control. The rule is mirrored for RTL.
It paints outside the pane, preserving the glass rather than placing an opaque
background under the whole sidebar. Outer window clipping stays with the
compositor.

A native GTK render-node capture proves that all four sampled frame wedges go
from alpha 0 to `(36,36,36,255)`. The centre glass sample remains exactly
`(79,79,79,106)`, and the navigation control's 88x45px RGBA region is unchanged.
The native Nautilus test checks the frame at 1060x700, 1280x800 and maximized
1918x1078, with opaque matching frame samples and translucent central material.
Native zoom actions and drop-state layout checks still pass. The initial centred
shadow was rejected after visual inspection showed overlap on the back button;
the final directional composition avoids that overlap. The probe writes widget
reports atomically to avoid reading partial snapshots. RTL and physical drag
input have not been exercised by this corner-specific test.

### Capture recovery with the associated image viewer open

The installed PNG association is Quickintosh Quick Look. The isolated compiled
viewer/capture test reproduced a concrete freeze path: after a save-directory
error, CaptureState reopened its stale frozen frame and retained the exclusive
capture overlay. Errors now abort that presentation, clear its frame/pending
request and release input. Cancellation during synchronous prepare/finish stops
the worker, preventing a delayed prepared event from remapping a cancelled
selection. A fresh request made during restart is retained separately.

Annotated export now rejects stale callbacks by session/token and has a five
second rendering watchdog. The busy operation also has a thirty second fallback.
Quick Look suspends its outside-dismiss shield and focus requests while capture
owns input, retaining the viewer/content. Worker cancellation terminates the
capture subprocess group and waits for its direct child, including exceptional
unwinding, so a replacement worker does not inherit an orphan capture operation.

Fifteen backend tests pass, including an actual SIGTERM cancellation of a process
with a child. The compiled private UI test passes eleven real-worker cases:
fullscreen, raw copy, explicit cancellation, save error, annotated copy, rendering
timeout from a missing image resource, cancellation during a hanging prepare,
prepare failure, the real fifteen-second grim timeout, recovery and rapid reopen.
After each case, actual compositor layer inventory confirms that the selection
and control overlays have disappeared and Quick Look remains presented. The
annotated clipboard PNG has the expected 280x200 size and exact red stroke pixel;
its screenshot and the selection screenshot were inspected. The normal Quick
Look cursor-anchored zoom, footer, ordinary scroll and two scrollbar drag
regression passes on the same compiled source.

Failure injection uses an owned grim wrapper and temporary paths. No user image,
clipboard or window is involved. Cancellation in the final fixture exercises the
native IPC cancellation route; physical Print/Escape keyboard handling is not
claimed by this test. Exploratory QtTest Escape input selected the wrong active
toplevel and is not counted as passing cancellation evidence. The thirty-second
general fallback has not been wall-clock exercised; the real render/prepare
watchdogs and subprocess cancellation were exercised as described above.

### Weather atmosphere and lifecycle

The existing card now uses condition/day-night backgrounds and Noctalia's MIT
weather shaders beneath its original PNG icons and text. Verbatim cloud, rain,
snow, stars and sun sources, their pinned revision, hashes and license ship with
the bundle. See `shell/src/assets/shaders/weather/PROVENANCE.json` for attribution.
Static skies remain available when effects are disabled or a shader fails.

The animation clock stops when the item/window is hidden, ambient animation is
disabled or the effect fails. Rain alone allocates its sampled sky texture;
changing conditions recreates the effect safely. Qt's shader cache can leave a
working effect's preparation status at Uncompiled, so lifecycle verification
checks actual changing pixels instead of treating that status as failure.

The final compiled bundle passes the native private-compositor test for eight
conditions, rounded transparent exterior, actual motion, hide/show and reduced
motion pause/resume, missing-shader fallback and recovery. Sampled hourly/high-low
caption regions exceed 4.5:1 at default intensity (minimum 4.72:1); this does not
claim every animation frame or custom intensity was measured. The sixteen home
containment states and four weather-place regressions also pass. GPU behavior
outside the tested compositor/backend and physical hardware input are untested.

The same owned synthetic data is used in both sides of the comparison below:
previous compiled card on the left, reviewed compiled card on the right. These
are test weather values, not a claim about current Contagem conditions.

![Weather before and after](review/weather-before-after.png)

![Eight reviewed weather conditions](review/weather-conditions.png)

### Playing Next request completion and player recovery

Playing Next no longer leaves an unfetched request as an empty area. It displays
loading, supported-empty, unsupported-player, vanished-player and retryable-error
states separately. A twelve-second presentation deadline bounds initial loading;
normal polling continues and successful responses replace that message. D-Bus
owner loss while installing subscriptions now returns a completed queue response
instead of only a generic backend notice. Existing track metadata, read-only
capabilities, editing and provider routing are retained.

The compiled private UI test uses the real worker and a real private MPRIS
TrackList service. It checks the upcoming row, delayed TrackAdded signal, a native
pointer GoTo action/current-track change, reopen, player exit and return. It also
renders the four status states and exercises the actual twelve-second loading
deadline. Screenshots of populated and unsupported states were inspected. Two
backend state tests cover six remote error classes and absent-player completion;
the native backend signal/vanished-owner fixture and four Spotify bridge tests
pass. Status injection is explicitly separate from the real-provider cases.

A browser/player exposing only ordinary MPRIS controls cannot supply an upcoming
queue through that interface. It receives the unsupported explanation, not an
invented queue. Spotify still uses the existing authenticated local Spicetify
bridge when configured; no user Spotify account was used for this verification.

### Hearts pin Command Center entries first

Command Center stably partitions its existing recency/priority order using the
single persisted commandFavorites list: heart-marked entries precede other
entries, with relative order retained inside each group. The same ordered model
feeds search and Favorites. Home slot order and FileTray pins are unaffected.

The final compiled catalog test passes all 33 native pointer routes and loads all
38 distinct PNGs. Actual right-click pin/unpin checks include multiple favorites,
recency of an unpinned item, search, Favorites, no/all favorites, an unknown legacy
key and restart of both catalog and worker with persisted preferences. The final
screenshot shows the two pinned entries first and was inspected. Home assignment
and Return/Space activation regressions pass. External launchers are deliberately
not executed by this test.

### Inert editor previews and suspended card drag

Home's shared content Loader is disabled during customization. Its editor-only
hover shield prevents MouseArea hover feedback, while the inherited Item input
gate removes keyboard focus and blocks descendant input without overwriting
individual capability bindings. Existing preview menus close on entry. The
catalog and sibling editor controls remain enabled, and live player/data watches
continue. Disabled controls retain their existing disabled visual treatment.

An existing-card drag captures one image, retains a dim source placeholder and
moves a single inert, rounded proxy above the slots. A dark backing keeps the
captured transparent content legible above another card. Destination borders
remain visible; the proxy is clamped inside the actual window and uses a short
fade on release, with scale/fade disabled by reduced-motion preference. Cleanup
precedes the drop because replacing the slot model destroys the drag delegate.
The old persistent 3x22 bottom-right resize marker is removed. Resizing remains
available through the unpainted 12px right edge and its resize cursor. The calendar
list delegate also tolerates its parent disappearing during replacement.

The final immutable bundle passes a real private MPRIS input test: play/pause
works outside editing; existing menus and focus clear on entry; pointer, hover,
wheel and synthetic native Space input cannot dispatch preview media actions;
playback continues. Drag/drop, cancel restoration and exiting during an active
drag release the snapshot and interaction hold. It passes at 100% and 150%; the
150% run also checks reduced-motion scale. Captured raised/inert states were
inspected. The existing full Home workflow passes catalog add, bidirectional
reorder, invisible-edge resize, cancel, both catalog wheel axes, narrow/card
layouts and restart persistence. All sixteen containment/material/edit/width
states pass too. No physical touch device, accessibility action, extended frame
rate benchmark or exhaustive input action for every card type is claimed.

### Continuous spatial fades on both catalog axes

The rounded 54px tiles in the new reference belong to the Command Center's
vertical grid, which previously had clipping without a fade. The horizontal Home
catalog already used the shared edge shader. Both now use that shader, with an
axis selector and a 32px fade zone capped at 20% of the viewport. Leading/trailing
strength grows continuously with distance from the respective limit instead of
jumping at 0.5px. A small spatial blur follows the alpha fade; the centre stays
sharp. Only scrollable content is layered, leaving glass and fixed controls
unmodified; the layer is disabled when no overflow exists.

The actual compiled UI test passes at 100% and 150%. It checks offsets 0, 0.25,
0.5, 1, 8, 16 and 32, native wheel input, both endpoints and no-overflow shutdown.
Captured masked pixels have transparent outer edges and preserve central alpha
within three levels of the unmasked control capture. The composited vertical and
horizontal captures were inspected. The complete Command Center regression still
passes all 33 pointer routes, 38 distinct loaded PNGs, keyboard, pin ordering and
restart persistence; all sixteen Home containment states also pass. This verifies
synthetic native wheel input, not physical touchpad hardware or a frame-rate
benchmark. Unmasked diagnostic captures are explicitly controls, not a claim that
the previous horizontal implementation had no fade.

### Floating player toggle and measured island anchor

The island laptop button now toggles the existing player once. Default handlers
respect inlineActions, preserving the floating player's separate audio/queue
routes. The dashboard publishes its actual body and detached navigation bounds
per output; the player retains the source anchor while open and follows relevant
geometry changes. Qt-local coordinates are converted to compositor coordinates,
including application scale and nonzero monitor origins. The requested top starts
16 logical UI pixels below navigation and the horizontal centre follows the
island, subject to usable-area clamping and compositor reservations.

Placement waits for the actual mapped client belonging to this Quickshell PID,
then dispatches one deduplicated float/resize/move request. The former fixed 60ms
size timer is removed. Existing GlassTracker inventory is retained only while
visible. Height is bounded by available space; the natural player layout remains
reachable through a guttered scroll viewport instead of overlapping navigation.
An impossible zero-space configuration reports the reason rather than placing a
window over the island. Closing clears transient anchor/inventory ownership.

The immutable compiled bundle passes the native toggle/rapid-toggle/X/Escape/
native-close/reopen test with exactly one mapped player. Real compositor client
bounds verify the navigation gap and bottom reservation. Actual tall-island,
queue and lyrics cases verify clamped height and working viewport scroll. Source
editor input remains blocked. Runs pass at 100%, 150%, a virtual monitor origin
of (320,80), and that origin combined with 150%; the test restores the private
monitor afterwards. Screenshots of normal and constrained windows were inspected.
Geometry units cover negative origins, rotation, fractional output scale, edge
clamps, reservations and impossible space. The real-MPRIS artwork/palette/audio
circle regression also passes on this source. Two physical monitors and rotated
hardware were not tested.

The initial 150% Escape test exposed immediate teardown of its virtual keyboard
sender: native key tracing and retaining that connection for 200ms prove delivery
and activation with the original shortcut. Focus/shortcut-parent experiments did
not fix delivery and were removed; no such speculative product change ships.

### Finder complete file-view outline

The sidebar corner-fill shadow originally covered the first two blue columns
of the file view's drop outline. An 8px extent first fixed that outline, but
still covered two pixels of the Trash banner. The final fill ends at the 6px
gutter and adds upper/lower offset copies to cover the neutral corner wedges.
A lone 6px shadow had exposed those wedges; the combined fills preserve all
four corners while leaving every content pixel unobstructed. This is mirrored
for RTL with no file-view displacement or opaque replacement of the glass.

Native GTK captures of the immutable compiled desktop profile, without a CSS
override, pass at output scales 100%, 125% and 150%. Normal, narrow and maximized
windows retain all four outline edges and rounded corners, selected/scrolled
content, normal focus rendering, opaque matching frame corners and translucent
sidebar pixels. A real virtual Wayland pointer drag activates the native GTK
drop state; cancellation preserves all 66 fixture folders. Before/after native
images were inspected. The separate zoom/menu/layout regression also passes.
Physical mouse hardware and RTL were not tested.

### Forecast seven-day distribution

The actual forecast allocated seven fixed 60px columns and six 6px gaps: 456px
of a 526px useful row, leaving 70px on the right. The delegate's implicit
maximum constrained the RowLayout despite fillWidth. An explicit unbounded
maximum and equal stretch now let seven uniform cells fill the useful width;
the 6px gaps and existing text/PNG sizing remain.

The immutable compiled forecast passes measured 360/570/820px panel widths:
first/last cells meet the row edges, widths agree within pixel rounding, and
every day label, PNG and high/low temperature is centred and contained. Normal
and narrow screenshots were inspected. Synthetic forecast values are fixtures,
not a live-weather assertion.

### Real compositor optics in Finder and island

Finder now explicitly opts into HyprGlass and its own `quickintosh-finder`
material, inheriting `pomme` with refraction strength 2, restrained highlights
and blur consistent with the island. This does not reduce window opacity or
replace native file-manager controls. GTK alpha reveals the compositor's
sampled/refracted background only in translucent material; opaque files and
the neutral frame cover it. GTK blur by itself remains a fallback when the
plugin is unavailable, and the Finder documentation now distinguishes them.
The same material/rule is emitted by the generated startup/restore policy.
A customized global window material takes precedence, and disabling window
glass still works; no enabled tag is forced over that preference. Thirteen
native-profile unit checks pass, including override and restore behavior.

Private native comparisons use a high-contrast checker background and the
actual preset declarations. Shader-disabled, zero-refraction and strength-2
controls keep the blur constant. Finder's optical difference occupies only
(6,6)–(245,694) of its 1000x700 client; every opaque file-area pixel is unchanged.
The actual island and detached navigation also change when only compositor
refraction is toggled; differences remain above the 400px lower guard. Captures
of both native surfaces were inspected. Presets are loaded through the private
compositor configuration/reload: merely calling its preset Lua function from
eval queues settings and is not a valid optical comparison. Each test restores
the private configuration in finally and closes its own temporary applications.

These controls establish real optical refraction, not complete performance or
hardware coverage. Physical multi-monitor movement, light-theme coverage and a
hidden-surface GPU timing benchmark remain part of the final audit. No claim
that all glass defects are resolved follows from these comparisons alone.

### Finder text-band suppression and flush location banners

The faint horizontal stripes were reproduced using a terminal-like text
background. A native blur-strength control of 0.65 retained that text structure;
the dedicated Finder default of 1.8 removes over 95% of its row-to-row variation
on dark/light backgrounds and after movement/resize. Sidebar mean luminance
still follows the underlying background, and every opaque file-area pixel is
unchanged. This preserves glass/refraction and explicit global material overrides.
Blur samples were invalidated by real geometry changes after each preset reload;
reusing a cached framebuffer would have made the comparison meaningless.

The corner-fill shadow also overpainted the first two pixels of a location
banner. Its final three-part 6px fill preserves the four gray corner wedges and
ends before the first content pixel. The real nonempty Trash banner is visibly
painted and reaches that content edge in normal, narrow and maximized windows at
100%, 125% and 150%. Its existing button/height allocation and recoverable test
item remain intact. A forced GTK_THEME changes AdwBanner's paint; the regression
uses the installed profile palette and rejects an unpainted row as a false pass.

### Settings history capsule

The approved native Finder control measures 88×44 logical pixels. Settings now
uses those dimensions, with two 32×32 targets centered at x=24 and x=64 and
symmetric 8px outer gaps. The existing PNG arrows remain; the light appearance
tints them for contrast. The compiled control passes click, disabled state,
Tab/Space activation and keyboard-only focus feedback. Light/dark, hover and
focus captures were inspected. Finder's approved navigation was not changed.

### Final delivery verification

The final immutable Arch source passes the native page review: 60 captures
across Black, Glass and Fade, provider display fixtures and expanded tools,
shared scrollbars, activity scrolling and configuration expansion. Every footer
fits the fixed Wayland buffer; the closest measured footer leaves 42px free.
The review fails on QML, binding and shader errors. Terminal/calendar/receipt
and scrolled settings captures were inspected alongside the targeted before/after
comparisons above. Provider values in these captures are synthetic.

Final regressions also pass for 33 actual Command Center pointer routes and 38
distinct PNGs, favorites/search/keyboard, sixteen Home layout states, twenty
normal and twelve interrupted compact/expanded handoffs, and output/queue/focus/
reset circular masks at Qt scales 1, 1.5 and 2. The native glass test measures
zero hidden layer draws and cache misses, then restores the private configuration.
These counters do not establish a physical GPU latency or FPS guarantee.

The associated Quick Look capture workflow passes success/copy/cancel/error and
render/preparation timeout recovery. Backend regressions cover all seven sales
adapters, local AI receipts, file operations, preview lifetime and PNG bounds.
The Discord auto-repair watcher is installed and active, its real one-shot repair
finishes with status 0, and only one repair watcher remains. Its separate command
preserves the Arch-managed launcher checksum. No Discord client or call was
restarted to apply this repair.

Both `nix build .#arch` and `nix build .#quickintosh` succeed. The Arch shell is
activated with the existing compositor and applications preserved; seven startup
error categories have no matches. Changes are committed and pushed to `main`.
No user credentials, private snapshots or provider-account data are committed.
Physical mouse/touchpad/multi-monitor hardware, reboot endurance and live paid
provider accounts were not exercised. Proprietary platform/service differences
remain explicitly described in the feature matrix; this delivery does not claim
universal pixel identity or undocumented macOS capabilities on Linux.

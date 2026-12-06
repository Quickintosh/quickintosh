# Isolated rendering evidence

These images contain synthetic fixture data, rendered in a private compositor.
They contain no user applications, accounts, screenshots of private windows or
credentials.

![File tray before and after](file-tray-before-after.png)

![PNG glyph catalog](png-catalog.png)

The reference is [Droppy File Tray](https://getdroppy.app/features/file-tray).
The local tray body is 720×260 logical pixels; the reference screenshot's body is
approximately 1050×380 pixels. Their aspect ratios agree within 0.3%. This measures
layout scale, and does not assert pixel identity across platforms or wallpapers.

The native-glass captures include dynamic, glass and black material modes, and
scales 1, 1.25, 1.5 and 2. The real handoff test performed 20 open/close cycles and
reversed unfinished morphs without an uncovered close frame. Provider adapters
use offline contract tests; their real account credentials were not used.

The full goal remains in progress. See [the review status](../../ISLAND_DROPPY_REVIEW.md)
for remaining feature and presentation work.

![Stock and index cards with a local alert](stocks-alerts.png)

This populated watchlist is synthetic. The compiled monitor test separately
verified the real background worker, shelf IPC, alert precedence over the ticker,
restoring the ticker after an alert, and removing it when monitoring is disabled.
The interactive review clicked Add Alert and opened the provider menu, confirmed
its PNG checkmark and popup ownership, and measured the scrollbar clearance and
hover expansion. Public Yahoo requests returned a rate limit during research;
provider contract tests use deterministic payloads and never bypass that limit.

![Sales report, synthetic values](sales-report.png)

![The same report while sharing: amounts and charts hidden](sales-sharing-hidden.png)

These are captures of the built bundle, with fixture sales rather than an account.
The monitor test exercised the real singleton worker and shelf activity backend:
new-sale activity takes precedence over the total, screen sharing removes revenue
activity, stopping sharing restores the total, and disabling monitoring removes it.
Offline contracts cover refunds, fees/tax, decimal currency units, pagination,
duplicate IDs, provider failure, first-load notification suppression and optional
dated reference-rate conversion. All seven read-only sales adapters are implemented (Stripe, Polar, Lemon Squeezy,
Dodo, Paddle, Gumroad and Shopify). Their documented limitations and verification
status are tracked in the feature matrix.

![Daily local AI receipt](ai-receipt.png)

![Dated local milestones](ai-rewards.png)

Both images contain synthetic counts. Offline tests created a temporary git
repository to verify co-author detection, date filtering and removal of messages,
paths and author emails from the returned result. The compiled QML test clicked
Rewards and verified its state. A separate display-bound assertion prevents tall
receipts and their navigation from being clipped by a smaller Wayland buffer.
All 45 captured page/material/detail states loaded without QML/shader failures;
the actual island owner also passed 20 morph handoffs without an uncovered frame.

![Local receipt options](ai-receipt-options.png)

The receipt now uses the reference's compact monospaced rows, aligned values,
calendar strip and an independently generated PNG barcode. Actual QtTest clicks
verified date selection, both reward controls and saving optional cost inputs.
A compiled-worker test verified daily delivery, opening the real receipt from the
activity, persisted duplicate suppression and disabling the schedule. Prices are
entered by the user and labeled estimates; no provider bill or surviving AI lines
is guessed. The 24 expanded-state captures include fifteen additional
tool views; they prove QML loading and panel bounds, not all hardware/service
interactions or pixel identity with a different platform.

![OpenRouter balance and period columns](openrouter-card.png)

![Shared scrollbar at its expanded hover width](shared-scroll-hover.png)

These are immutable compiled-source captures without QML overlays. The OpenRouter
card places the balance above a usage bar and three aligned period columns;
geometry checks measured column starts at 0, 191 and 381 and the chooser's right
edge exactly at the card's 560px content edge. Unknown periods remain unavailable,
and nonfinite primary amounts are rejected. The shared rail measured 10px wide,
with its thumb expanding 4→8px and preserving 8px of content clearance. The white
and dark backdrop deliberately stresses glass coverage; it is not a replacement
for the user's wallpaper or theme. These checks do not establish full pixel parity
for the remaining feature surfaces.

### Breather and native Transform audit

The original break tool exposed only intervals. The new view puts three daily
progress series, the next break, a seven-day strip and the streak on one surface.
Interval and daily-goal choices sit behind the settings button. Populated numbers
below are synthetic fixtures, never imported from the user's history. Both full
views are 620 px wide; the former interval form was 240 px high and the new
summary/settings surface is 340 px high. Visible text bounds are checked in both
states, with 22 px content margins and no navigation overflow.

| Before | After (synthetic progress) |
| --- | --- |
| ![Old interval controls](breather-before.png) | ![Daily progress and next break](breather-after.png) |

![Separate interval and goal settings](breather-settings.png)

This is a Linux adaptation of the public Breather reference, with original PNG
glyphs and live numerical charts; vendor screenshots are not shipped here.
The compiled private test clicks Done after the twenty-second eye countdown,
verifies call deferral, pause/resume, daily persistence and the activity's open
action. Physical microphone/camera devices and multi-day use remain conditional.

The Transform title now starts a native move on mouse press above the title
text. The real private Wayland pointer test maps the header's actual coordinates
and checks movement from both its label and blank area. The initial placement
still stops its retries when the user takes control. Media source selection also
uses the shared PNG check indicator instead of a text tick.

### Shared Stay Awake owner and activity rail

Both Stay Awake views retain the same 500 × 216 px body. The old island timer
was separate from the native Control Center state and offered only four presets.
The new control shares the native owner, retains the presets and adds indefinite
and custom 1–480 minute modes. Timed sessions restore their original deadline
rather than becoming indefinite on restart. A view process can change the shared
preference but cannot acquire another logind FD.

| Before | After |
| --- | --- |
| ![Separate timed island control](awake-before.png) | ![Shared duration and indefinite control](awake-after.png) |

The private compiled test exercises real buttons, invalid custom input,
deadline persistence, restart and expiry, two-way control from a second process,
exactly one FD acquisition, an actual Wayland idle monitor behind a full-screen
surface and normal release. The logind service is an isolated mock returning a
real Unix descriptor; physical system suspend is not invoked. Manual sleep and
locking remain available because the inhibitor requests idle prevention only.
The compiled test also toggles actual game mode using the production desktop
loader condition, verifies that an overlapping owner cannot release another
hold, and checks stop/re-enable while game mode remains active. Normal game mode
still unloads the desktop when Stay Awake is off. When it is on, desktop painting
and keyboard capture stay disabled while the mapped idle surface is retained.
The public Stay Awake poster shows a collapsed music island, so it is not used
to claim pixel parity for the expanded controls.

The 24-row Live Activities fixture measures a 6 px content gap with the thumb
expanded to 8 px. Idle width remains 4 px and the row width never changes. It
checks the chart and coffee PNGs and clicks Open to reach the matching tool.
The complete icon-policy test now counts its cases from the schema: 510
kind/state/presentation combinations, including the registered Breather event.

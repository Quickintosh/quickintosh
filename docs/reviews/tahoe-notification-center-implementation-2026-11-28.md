# Tahoe-style Notification Center implementation

The notification center keeps Quickintosh's existing live Liquid Glass, material
preferences, native compositor profiles, history service and widget services.
This is a Linux adaptation of the referenced Tahoe layout/flow, not a claim that
Apple's private animation engine or every macOS-specific behavior was reproduced.

## Changes

- Right-aligned 344 logical pixel column, responsive to focused monitor; 16px
  margin and existing top safe area. Widgets scale to the same column grid.
- 23px glass cards, 28px app marks, 12px semibold titles and two-line collapsed
  bodies. Relative receipt time; full details/actions are available on hover or
  expansion. Clear controls no longer occupy every collapsed card permanently.
- Primary click expands a grouped stack. Show Less returns to the top card;
  detail controls expand a single message. Secondary click opens app options,
  including one-hour mute, disable future notifications and notification settings.
- Inline replies use the installed Quickshell Notification.hasInlineReply and
  sendInlineReply API, with server capability advertisement enabled. Unsupported
  apps only show their actual actions. No simulated send, independent phone
  client or alternate message transport was added. KDE Connect can use this same
  notification transport when it advertises inline replies.
- Keyed notification delegates retain drafts when new notifications arrive.
  Starting a reply from a collapsed card promotes it into the stable group view.
- Expanded history only constructs cards in/near the visible scroll viewport.
  A card containing an active draft stays alive outside it. A 103-message test
  constructed 19 cards, rather than 103 complete glass/control trees.
- Opening/closing use interruptible current-value motion from ShellMotion, with
  cubic spatial easing. Group height and crossfade stay coordinated. Individual
  exits retain their layout footprint until dismissal completes, like the fixed
  lateral banners. No animation timer blocks input or lowers capture cadence.
- Motion reduction, theme, privacy previews and Focus policies remain respected.
  Muting retains history but suppresses both banner and sound until expiry.
- Upper-right becomes the default delivery location. Dynamic Island stays an
  explicit alternate route; existing per-app rules are preserved.

## Build and deployment

Owned components live under modules/quickintosh/notification-polish. integrate.py
installs them after its upstream transformations. NotifCenter source deliberately
keeps the later runtime-efficiency preparation anchors (2200ms warm timer/simple
backdrop); responsiveness.py applies the retained/prewarmed runtime form. Do not
copy a post-integration file back into those pre-integration anchors.

Current-session activation uses a source overlay and in-process reload, not a
NixOS switch or process restart. The previous overlay and notification preferences
are backed up under ~/.local/state/quickintosh/active-review and the local review
folder. The installed global placement was already corner, so no preference edit was needed;
per-app rules, sounds, themes and all other preferences are retained.

## Verification

- Updated offscreen delivery test covers DND, island/corner routing, history,
  stable groups, muted banners/sounds and receipt-time stability.
- Private nested Hyprland UI tests cover collapse/expand, actual text-reply method
  with a fixture notification, retained draft on new arrival, context-menu open/
  close, light/dark appearance, fast close/reopen, group removal, empty state,
  103-message stress and reduced motion. No user message was sent.
- Screenshots inspected for collapsed, expanded, reply, options and empty states.
  Live glass remains the same component/profile, not a screenshot replacement.
- QML logs are checked for TypeError, ReferenceError, binding loops and load
  failures. Software-rendered nested tests are not a production GPU benchmark,
  proof of identical Apple motion timings, or validation of every remote app.

Test entry points: tests/test_notification_delivery.py and
 tests/check_tahoe_notification_center_ui.py (explicit private /tmp compositor,
 no personal session bus, QI_NOTIFICATION_SOURCE, QI_NOTIFICATION_OUTPUT,
 QI_TEST_QS). The UI fixture generates its own wallpaper and needs no private
 profiles or downloaded reference assets.

References and the earlier visual proposal are recorded in
 tahoe-notifications-proposal-2026-11-28.md. The native edge-opening trackpad
 gesture is compositor/device-specific; this change does not steal global
 workspace gestures. Menu-bar toggle, outside click, Escape and scrolling remain
 the supported shell entry/exit paths.

## Follow-up: banner motion and expanded header controls

The native `quickintosh:notification-banners` namespace was missing from the
`quickintosh-panel-owned-animation` layer rule. It now receives `no_anim`, just
like the menus/center: QML owns its translation and opacity rather than combining
them with Hyprland's layer mapping animation. The banner no longer scales its
text and glass by fractional amounts during arrival. Surface height remains
stable until departure finishes. Live glass sampling is unchanged.

The expanded app-group clear button is independent of card hover. It stays in
the group header beside Show Less and identifies its action as Clear All on its
own hover. The upper header clear button acts on the whole history. Individual
card controls remain hover-only. Banner dismissal also remains hidden outside
hover without removing its layout slot and shifting the text.

Current verification artifacts: `notification-stability-motion-20261128` and
`notification-stability-center-20261128` under the local review directory. The
private motion harness exercises five arrival/departure/batch/reduced-motion
cases with the native no-animation rule enabled. The center harness distinguishes
persistent group controls from hover-only card controls and asserts that the
expanded group clear button exists. These tests do not establish exact macOS
animation equivalence or prove the absence of all stutter on the user's GPU.

## Follow-up: control geometry and closed-notification ghosts

Small clear controls now use a dedicated `NotifControl` (24x24, zero padding and
insets, circular background and centered text). Generic text-button horizontal
padding consumed the old banner clear control's entire width. Banner header
spacing and fixed layout bounds keep the receipt time separate from the clear
button. The details glyph is centered in a fixed 24px container; Show Less has
padding appropriate to its 24px height. Inactive collapsed/expanded group bodies
cannot accept input during their crossfade. Other shell button styles are unchanged.

Notification lifecycle connections now belong to `pushPopup`, including sources
that insert notifications without the server handler. A server `closed` signal
removes its popup immediately before the QObject is destroyed. Previously this
requested an animation while the model still held a dying notification, which
could leave an empty glass delegate. Normal timeout/user dismissal still uses
the visual departure animation and retains history as before.

The delivery test checks synchronous removal from both models on `closed`.
The private motion harness checks time/button non-overlap, 24x24 circular control
bounds with full-size content areas, all five motion cases, and close-then-destroy
cleanup. `controls.png` explicitly reveals controls in the test fixture for
visual inspection; it is not evidence of physical-pointer hover automation.
Artifacts: `notification-controls-fixed-motion-20261128` and
`notification-controls-fixed-center-20261128` under the local review directory.

## Follow-up: actual desktop hit testing with multiple banners

The previous tests checked model removal and screenshots but did not send pointer
input through the transparent space. A private Wayland pointer test now reproduces
the gap swallowing desktop clicks with a batch of 12 banners. The fix uses a
union of rounded per-card regions, excluding hidden/departing cards and the spaces
between them. Coordinates bind explicitly to the column and delegate positions:
Quickshell's Region.item tracks the item itself, not changes in its ancestors,
so using a nested card as the item still left stale native hit rectangles after
column reflow. This initial per-card-only attempt failed the new click test;
explicit surface coordinates passed it. No global input forwarding is used.

Banner hover follows the rendered card and is disabled during departure. A small
read-only `notificationBanners.state` IPC exposes counts/progress/input state,
without notification text, for future diagnosis of retained surfaces.

Show Less uses the same borderless translucent control material as the adjacent
clear button, with capsule rounding and measured text width, instead of the
outlined generic settings-button style. Apple's Notification Center guide
confirms its stack-collapse action; no claim is made that an expanded Tahoe
screenshot was available for a pixel-level measurement of that particular button.

The private test covers real desktop clicks before delivery, in a gap between 12
visible cards, and after automatic expiry, plus opening/closing the actual center
with three new banners. It asserts no mapped banner layer after expiry. Pointer
injection refuses the host runtime and is used only inside the nested compositor.
Artifacts are stored in `notification-input-motion-20261128` and
`notification-input-center-20261128` under the local review directory.

Technical reference: https://github.com/quickshell-mirror/quickshell/blob/master/src/core/region.cpp
Behavior reference: https://support.apple.com/guide/mac-help/get-notifications-mchl2fb1258f/mac

A subsequent read-only diagnostic in the real session exposed zero-progress
leaving delegates still retained after a reload burst. Completed exits now enqueue
stable per-popup tokens; one callLater flush removes matching rows backwards,
after the animation callbacks finish. This avoids mutating the Repeater model
inside simultaneous delegate animation completions and does not rely on a dying
notification QObject for exit identity. The private test additionally injects
32 notifications in the same event-loop turn, rather than staggering every
arrival through separate IPC calls, and waits for natural expiration.

## Follow-up: receipt-time crash and adaptive short-message layout

The actual Quickshell crash report at 20:24:11 shows SIGSEGV in
`QV4::WeakMapPrototype::method_has`, through `QV4::ESTable::has` and
`QV4::Value::sameValueZero`. This is the receipt-time WeakMap lookup introduced
in the notification service. Receipt time now lives as a numeric `receivedAt`
role in the history model. Lookup reads that role; no notification QObject is
used as a WeakMap key. The private crash report/environment was not committed.

Both banner and history headers reserve a trailing group for receipt time and
fixed-size controls; the title anchors to the group's left edge instead of
competing for implicit layout width. App icons are centered vertically against
the text block, without the old fixed top offset. This handles a summary with no
body as well as wrapped multi-line content. The history card's background action
uses a MouseArea below the content, so pressing a child control does not also
activate a passive parent left-button TapHandler. Delayed banner dismissal checks
that the notification is still tracked before invoking it.

The private motion test additionally renders short and long messages, checks
icon/text vertical centers and a minimum time/clear-button gap, and captures
`layout-short.png` and `layout-long.png`. The center test creates/dismisses/
destroys 480 fixture notifications in 40 batches with QML garbage collection,
as well as the existing expansion/reply/103-message tests. Successful fixture
stress is not a guarantee against every possible Qt/native crash; the reported
WeakMap call path itself has been removed. Review folders:
`notification-adaptive-motion-20261128` and `notification-adaptive-center-20261128`.

The private pointer test also hovers and presses the actual banner clear control
18 times across six three-banner batches, asserting exactly one dismissal per
click. These are physical Wayland pointer events in the isolated compositor.

The remaining pre-expansion overlap was a separate collapsed-stack clear control
anchored over the top card, while the card's own close slot was disabled for a
stack. The group now uses that card's reserved close slot and emits a group-clear
signal; the overlay button is removed. Tests measure the collapsed stack's
receipt/clear gap and single-line icon/text centers. Minimum-height history cards
center their content vertically, so title-only cards do not retain a top bias.

## Capture shortcut recovery after the shell restart

The installed Hyprland binding called `/run/current-system/sw/bin/rice-shell`;
its installed IPC wrapper selected an old Nix-store source and reported
`No running instances`. The per-user rice-shell launcher already targets the
active review shell and successfully opened Capture.region (ready=true,
opened=true, correct monitor). The test was cancelled afterward. Hyprland now
prefers an existing per-user rice-shell launcher; live region/hub/Print bindings
were replaced using hl.unbind/hl.bind without restarting the compositor. Other
user key overrides remain supported by the existing configurableBind path.

The details chevron is now conditional: it is absent for a short title/body,
present when text is truncated, and retained while expanded so the user can
collapse it. Title expansion wraps the title rather than toggling a flag without
revealing it. The header's available-width calculation excludes a nonexistent
chevron, avoiding a circular visibility/elision decision. The physical pointer
test hovers the collapsed stack, verifies its time/clear gap, and presses the
real details control on a long notification; it also clears a collapsed group
with the native pointer. Short-message tests assert no details control exists.
The final complete center run passed the 480-object churn and native controls.

Apple behavior reference (details/options purpose, not an always-on control):
https://support.apple.com/guide/mac-help/mh40609/mac

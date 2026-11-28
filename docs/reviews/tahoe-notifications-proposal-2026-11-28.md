# macOS Tahoe notification-center research and proposal

Research only; no production files or current-session settings were changed.
No Mac is connected here: behavior is documented/visually referenced, not claimed
as hands-on observation on macOS. The prototype is not a pixel-exact validation.

## References

- Actual macOS 26 screenshot library: https://512pixels.net/projects/aqua-screenshot-library/macos-26-tahoe/
- Full-resolution center capture: https://media.512pixels.net/downloads/macos-screenshots/26/26-Tahoe-Notification-Center.png
- Apple's actual Tahoe mirrored-notification image: https://cdsassets.apple.com/live/7WUAS350/images/macos/tahoe/macos-tahoe-26-iphone-mirroring-notifications-health-fitness.png
- Notification Center guide: https://support.apple.com/guide/mac-help/get-notifications-mchl2fb1258f/mac
- Tahoe notification settings: https://appleinsider.com/articles/26/02/17/how-to-manage-notifications-on-mac

Apple's generic guides now default to newer macOS versions. Requests for the 26
version returned HTTP 429, so do not treat current guide screenshots as Tahoe
captures. The screenshot library explicitly labels macOS 26 and is the visual
baseline. Generic guide interactions were cross-checked with Tahoe-oriented
training material/search results; precise animation timing remains unverified.

## Confirmed existing implementation vs target

The current center already floats at the right without a surrounding panel,
groups notifications, supports expand/collapse, keeps widgets below, and has an
Edit Widgets entry. Preserve those parts rather than rebuilding them gratuitously.

The current center uses 320px width, bold 14px title, fixed HH:mm timestamps and
black-based card materials. The reference appears about 344 logical pixels wide
(normalizing its 2880px image as a 2× 1440px desktop); this is a measurement estimate,
not an Apple specification. The prototype uses a light appearance; comparing it
to the current dark fixture is not proof that every dark material is incorrect.
Matching theme, scale and background is required before final pixel measurements.

The current item handler toggles expansion on right click, while the Mac guide
uses primary click on a grouped stack and detail controls; secondary click/options
should expose notification settings. The current action buttons invoke app actions
but do not provide a general inline text-reply field.

## Proposed behavior

- Click menu-bar date/time to toggle; click desktop or swipe back to close.
- Native-style upper-right banners, retained center history, widgets underneath.
  Keep Dynamic Island routing as an explicit extension, not the native Tahoe mode.
- Click top card to expand a group; Show Less collapses it. Provide individual
  removal and group Clear All, with hover controls and context settings.
- Use native app actions for opening, snoozing, marking read and replying. Inline
  text reply requires a real supported app/provider action; prefer KDE Connect
  when available. Never show a working-looking Send action with no transport.
- Align text hierarchy, card width/radii, insets, relative time and light/dark
  materials with matched reference captures. Widgets remain real Linux services.
- Per-app banners/history, sound, previews/privacy, grouping and Focus policies.
  Apple Intelligence summaries and iCloud/iPhone services are not implicit parts
  of a Linux clone.

## Artifacts and limitations

Local review folder: ~/.local/state/quickintosh/reviews/tahoe-notifications-proposal-20261128

- comparison-current-proposal-tahoe.png: current isolated fixture / proposed light
  style / real Tahoe screenshot.
- proposal-states.png: overview, expanded group/details, reply concept.
- tahoe-reference.png and apple-banners-reference.png: sourced real screenshots.
- proposal-overview.png, proposal-expanded.png, proposal-reply.png: QML prototype.

Synthetic notifications were used, without user messages/accounts. The proposal
uses existing app icons; it creates no new icon artwork. Weather/Reminders widget
images are crops of the real reference, explicitly placeholders, not implemented
Linux widgets. Reply text and controls are visual/interaction demonstrations; no
message was sent. Background is a cropped portion of the reference desktop.
A missing icon/weather in the current offline fixture is not evidence that the
user's corresponding real application or weather service is broken.

Before promising 1:1 parity: inspect actual Tahoe light/dark, collapsed/expanded,
hover/options/reply and empty states at matching scale, plus real motion video;
then render the implementation and compare each state. That work is not replaced
by the proposed mockup.

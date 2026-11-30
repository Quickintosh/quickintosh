# Notification portraits, notch and activity state fixes

Unknown/web notification origins previously treated the image hint as a large
attachment unless the app matched a short messenger allowlist. Sender names
therefore produced oversized cards. Image hints now default to contact portraits
for notification origins; explicitly marked attachments still display as media.
File/camera/screenshot origins retain their existing attachment behavior.

Grouped messages/count are passed through both activity hosts. Rendering is
bounded to the last three messages, four text lines and a maximum 160px attachment
height. Existing same-app/same-title grouping and notification replacement IDs
retain their semantics. Isolated card tests exercised 1, 2, 3 and 20 messages;
heights were 64, 77, 92 and 92px, without an attachment area for a portrait.

The attached-notch surface path was previously limited to media. It now applies
for calls and all other attached content, disabling the detached goo capsule and
using square top corners with rounded bottom corners.

Battery artwork now has a proportional fill supplied by the actual percentage.
Private rendering checked 0%, 25%, 50% and 100% levels. The original static bitmap
is excluded when the dynamic battery is rendered.

The satellite ActivityData previously received neither slot.result nor progress.
It now receives both. Download completion forces the check indicator, including
when optional smart icon selection is disabled. Available progress is clamped to
0..1 and drives the ring. Unknown progress uses an indeterminate rotating segment;
no percentage is inferred from the number of active downloads. The current
Islandd download service supplies busy/completed events rather than byte totals.

Validation: normalization/replacement tests, 450 activity icon combinations,
private Weston rendering of grouped cards and battery levels, Python syntax,
Nix package build and generated-host wiring checks. No user password, game input
or application termination is needed by these changes.

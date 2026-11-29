# Adaptive Dynamic Island notification layout

## Reproduced problems

The shared activity surface reserved 128 logical pixels whenever `image` was a
nonempty string, even if decoding failed. WhatsApp image data was treated as an
attachment because only Discord was recognized as an avatar source, and the app
name was not forwarded into the activity adapter. The generic RowLayout stretched
content inside a fixed height; long messages, empty bodies, and reply controls
therefore did not share a coherent sizing rule.

Other reproduced issues: HTML shown literally; line breaks stripped by the
history layer; missing title with no usable fallback; astral emoji split into a
replacement character in avatar initials; attachment letterboxing presented as
unused vertical space. A long group name could also grow the compact activity
without a width limit.

## Changes

- A dedicated, lazily loaded ActivityNotification measures its actual visible
  content. Empty text and unloaded/invalid attachments take no layout space.
- Avatar, sender/time, attachment, body, and reply controls have separate geometry.
  Attachments retain aspect ratio, bounded to 160 px tall and available width.
- App identity is forwarded from IslandBody and the compact window. Messaging
  clients use their notification image as the sender avatar; explicit avatar and
  attachment roles are honored independently by the normalization interface.
- Known messaging conventions are not a universal classifier: an app with no
  identity/role metadata retains generic attachment handling. Tests use simulated
  payloads, not live WhatsApp delivery or the other user's machine.
- Plain text normalization preserves line breaks, decodes entities, and removes
  markup/empty whitespace. A title falls back to app name, then Notification.
- Replies reserve only their real row height. Draft survives updates from the
  same sender; changing sender or losing reply capability clears editing state.
- Compact sender width is capped at 240 px. Expanded notification corners remain
  16 px. Expansion composes at the final content width so wrapping does not change
  repeatedly while the enclosing surface grows.
- Removed the obsolete hidden reply controls. No polling, network dependency,
  additional backdrop capture or per-notification timer was introduced. Images
  decode asynchronously with bounded sourceSize; closed/compact views do not
  instantiate the expanded notification content.

## Evidence

All GUI work used headless Sway, independent HOME/runtime, and an unavailable
session D-Bus. The active session was not changed for this revision.

- `node tests/test_notification_content.cjs`: whitespace, markup/entities,
  numeric text, messaging avatars, explicit attachment precedence, Unicode and
  title fallbacks.
- `tests/check_notification_matrix_ui.py`: 18 payloads × 296/320/400 px × before/
  after = 108 geometry cases. Captures use identical payload and scale. Assertions
  cover bounds, sender/time separation, body/reply separation, invalid images,
  compact width, real Reply click, draft transitions and 40 rapid replacements.
- Additional QML Unicode checks: emoji and Arabic × three widths × both versions.
  Corrected emoji/Arabic captures replace the earlier rows in the final gallery.
- Four extra card cases passed at Qt scale factor 1.25.
- `tests/check_notification_host_ui.py`: actual IslandBody wiring, not only a
  standalone card. Also samples expansion with 17 frame callbacks: final content
  width and message height remain stable. This is a layout check, not a claim of
  matching native macOS GPU frame pacing.
- `node tests/test_activity_icon_rules.cjs`: 450 icon policy combinations pass.
- Final card smoke test and Python syntax checks pass.

Actual IslandBody results (logical pixels, outer surface including its padding):

| Payload | Before | After |
|---|---:|---:|
| WhatsApp avatar + short message | 216 | 88 |
| Invalid image + message | 216 | 88 |
| Long message | 88 | 131 |

Screenshots and JSON results:
`~/.local/state/quickintosh/reviews/adaptive-notifications-20261129/`

- INDEX.md: individual before/after pairs for all 18 scenarios, plus three real
  IslandBody comparisons.
- contact-1.png, contact-2.png, contact-3.png: complete visual contact sheets.
- comparisons/host-whatsapp-avatar.png, host-broken-image.png, host-long-text.png:
  integrated container comparisons.
- results.json, completion.json, source-manifest.json; host-motion/results.json;
  fractional-scale/states.json; unicode/results.json.

Colored image fixtures represent controlled aspect ratios/avatars. They are test
images, not generated application icons. Captures verify layout and content; they
cannot establish all client-specific metadata conventions or production GPU FPS.

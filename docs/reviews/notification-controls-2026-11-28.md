# Notification controls follow-up

Corrected a visibility mistake: expansion was incorrectly sufficient to display
all per-card controls, even without hover. Controls now require hover, an active
options menu or an ongoing reply. Hidden detail/clear controls are disabled and
transparent while their layout slots remain stable, so text does not jump when
hover begins. Removed the redundant app-name/options footer and the persistent
textual Clear All button in the expanded group header. Show Less remains visible
because it is the navigation back out of the expanded group. Group clearing uses
a hover-only circular control.

Private center UI check asserts zero visible contextual controls in an expanded
non-hover group, and repeats reply, draft retention, grouping, stress and reduced
motion checks. Offscreen delivery tests also pass. Actual screenshots inspected:
collapsed, expanded and reply; these fixtures use synthetic Mail notifications
and generic fallback icons, not the user's app identities. No new icon artwork
or live-glass material changes.

This verifies the reported control-visibility errors; it is not a claim of complete
pixel parity with Tahoe. Reference remains the macOS 26 screenshot in the earlier
proposal review, and Apple's general guide for hover/stack behavior:
https://support.apple.com/guide/mac-help/get-notifications-mchl2fb1258f/mac
Apple's current guide defaults to a newer OS, so it is not used as a Tahoe visual
capture. Full actual pointer hover/menu placement and all native app icon states
still require additional matched-state comparison, beyond these isolated checks.

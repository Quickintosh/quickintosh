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
dated reference-rate conversion. Stripe, Polar and Lemon Squeezy are implemented;
remaining provider adapters are tracked in the feature matrix.

# Lateral banner animation

The old departure animated delegate height, then bound the layer window's height
to the column. Each exit resized the native surface and changed its capture
region while also sliding, scaling and fading the glass card.

Keep each delegate's layout footprint stable until its visual exit completes;
remove it afterward. The remaining cards reflow with their existing move
transition. Exit duration is 260 ms at default motion speed, instead of 200 ms.
The arrival duration, materials, typography, icons and live glass are unchanged.
Banner presentation holds a balanced preparation lease so speculative hidden
panel preparation yields during both entry and exit.

Private nested Hyprland, software rendering: five scenarios, including normal
entry/exit, dismissal during entrance, batches of three and two notifications,
and reduced motion. Baseline exit sampled four distinct native heights per test;
the candidate sampled one. In the sequential comparison, maximum GUI animation
sample intervals for the four animated scenarios were 47/33/33/34 ms before and
18/19/27/21 ms afterward. Durations differ, and these samples are not production
GPU presentation timestamps or proof of smoothness under every possible load.
A second candidate run also exercised the cases while another graphical test was
running; the maximum interval reached 50 ms under that contention.

`tests/check_notification_motion_ui.py` requires a private /tmp compositor, no
session bus, QI_NOTIFICATION_SOURCE, QI_NOTIFICATION_OUTPUT and QI_TEST_QS.
It verifies a real nonempty model, samples the actual card animations, checks
removal, stable exit surface height and balanced preparation leases. Fixtures
are in-process notifications; they do not require or send real user notifications.
The older delivery-only stub test timed out against current installed services;
no delivery behavior was changed in this patch.

Quick Look follow-up: DockStack stays visible but moves to the bottom layer while
previewing, letting the normal toplevel Quick Look cover it. Its overlay layer and
keyboard focus return after the preview closes. Three isolated preview cycles
confirmed focus and persistent stack state after this change.

# Activity notification geometry and Edit Controls material

The expanded activity's host used `surface.height/2` as its corner radius for
all redesigned events. A tall image notification therefore became an oval,
independently of the child card's rounded rectangle. Expanded notification hosts
now use a 24 px corner, matching the child card; compact events keep their capsule.

Discord's notification image is presented as the sender avatar beside the title
when its application icon identifies Discord. Other image notifications retain
their attachment preview. Reply controls reserve a separate 42 px row even
before editing, avoiding overlap with sender and message.

Edit Controls now uses BoxGlass, ccBackdrop, glassColor, glassRimColor and
 glassRimStrength like the surrounding Control Center controls. The previous
Rectangle and its additional black/white pigment and independent border were
removed. No extra capture source or per-frame callback was introduced.

Validation: private headless Sway, separate HOME/runtime, nonexistent session
D-Bus. The reproducible `tests/check_notification_card_ui.py` renders text,
attachment, reply and Discord-avatar cases and checks corner/height/classification.
Four Control Center reopen cycles plus interrupted editor close/reopen passed.
Software rendering verifies layout and loading, not the production glass shader.

Artifacts: ~/.local/state/quickintosh/reviews/notification-shape-20261129/

# Compact island secondary-click ownership

The compact capsule and its satellites share one right-button `MouseArea` on
`stage`. It opens the dashboard on press and keeps the grab through release.
A pointer drift during the press therefore does not cancel the command, and the
voice satellite participates in the same input region as the central capsule.
Left-button activity gestures and wheel handlers keep their existing owners.
The expanded activity retains its existing right-tap route.

`secondary_click.py` runs after the shelf ownership/layout patches and is
idempotent. It changes no drawing, material, size or call metadata.

`tests/test_island_secondary_click_ui.py` instantiates the actual island owner in
a private Wayland compositor with synthetic Stable voice metadata. The original
handler passed 3/9 position/drift fixtures: the stationary main-capsule cases.
The correction passes all nine plus five compositor-delivered pointer cases,
press/release single activation, repeated opening/closing, left-click expansion,
preset switching and native notification-wheel dismissal. The native helper is
built from `tests/fixtures/private_pointer.c` and supplied with `--native-pointer`.
Physical mouse/touchpad hardware and a live Discord call are outside this fixture.
The existing morph suite separately checks normal and interrupted handoffs.

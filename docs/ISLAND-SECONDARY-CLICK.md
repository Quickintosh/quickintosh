# Compact island secondary-click ownership

The compact capsule and its satellites share one right-button `MouseArea` on
`stage`. It opens the dashboard on press and keeps the grab through release.
A pointer drift during the press therefore does not cancel the command, and the
voice satellite participates in the same input region as the central capsule.
Left-button activity gestures and wheel handlers keep their existing owners.
The expanded activity retains its existing right-tap route.

## Primary clicks

A click on the folded Island always opens something: the card of its activity, or
the dashboard when there is none. `expandCompactActivity()` decides it.

- A card is open while `wide` is true. News opens it by itself (`opensItself`) until
  `hushed` says that it was folded; a click, or later news, takes that back. Folding
  only `opened` leaves an empty capsule whose next click counts as closing.
- The closing dashboard lies over the Island and hands on the presses meant for it
  (`pressedWhileClosing`); it then opens again from where it is.
- A folded notification reacts on release, because a press can become a swipe. Its
  click may be slow or unsteady; only a swipe far enough to dismiss is not a click.
- A small activity beside the Island without a command of its own, and the gap to
  it, open what the Island opens.

`tests/check_island_clicks_ui.py` covers these with a real pointer in a private
Hyprland. Between the dashboard's window and the Island's lies one frame in which the
compositor has neither under the pointer; a press in it is lost.

`tests/test_island_secondary_click_ui.py` instantiates the actual island owner in
a private Wayland compositor with synthetic Stable voice metadata. The original
handler passed 3/9 position/drift fixtures: the stationary main-capsule cases.
The correction passes all nine plus five compositor-delivered pointer cases,
press/release single activation, repeated opening/closing, left-click expansion,
preset switching and native notification-wheel dismissal. The native helper is
built from `tests/fixtures/private_pointer.c` and supplied with `--native-pointer`.
Physical mouse/touchpad hardware and a live Discord call are outside this fixture.
The existing morph suite separately checks normal and interrupted handoffs.

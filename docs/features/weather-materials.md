# Weather materials

Desktop and Notification Center weather widgets default to **Liquid Glass**.
The atmospheric background is hidden unless the widget's **Weather background**
setting is explicitly **Atmospheric**. Selecting it restores the animated sky.
An explicit surface override (Solid/Transparent) still takes precedence.
Live widgets and gallery snapshots share the same material default.

The Dynamic Island weather is always atmospheric. It has no material selector
and does not create an additional glass or wallpaper sampling layer.

Validation: `weather-material-fixture.py`, through the private compositor harness,
renders real desktop/island components, checks defaults, switches the desktop choice,
verifies that obsolete island glass preferences are ignored,
and saves each settled frame before changing styles. The full Settings fixture
closes/reopens three times and also closes through the private compositor before
reopening. The installed pre-fix version reproduced a missing native window after
compositor close; the corrected package remaps before requesting native focus.

Example flags for the existing `capture-native.py` harness:

- `QUICKINTOSH_REVIEW_WEATHER_MATERIAL=1`
- `QUICKINTOSH_REVIEW_FULL_SHELL=1 QUICKINTOSH_REVIEW_SETTINGS_ROOT=1`

All tests require separate HOME/runtime/D-Bus and the private compositor provided
by that harness. They must never be run on the user's desktop.

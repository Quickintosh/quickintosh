# Media and widget presentation

The widget gallery Done button grows to 1.015 on hover over 180 ms with an
InOutSine curve. Its layout slot and pointer target remain unchanged.

Shared expanded/floating media artwork, title and artist slide right by up to
56 logical pixels and fade together over 280 ms on pause. Resume reverses from
the current progress; transport and seek controls remain available. The item's
clip prevents motion from reaching adjacent cards. Reduced motion bypasses both
animations.

MprisState.expandedArtUrl separates the player presentation from the existing
compact artwork/favicons. Browser players use the installed application icon
(resolved through DesktopEntry, the application registry and the existing icon
resolver); native music players retain album artwork. ShelfMedia and expanded
player/queue tints consume that presentation URL. Delayed favicon responses
cannot replace expanded artwork. Compact artwork selection remains unchanged.

Validation uses a private MPRIS service, generated browser-profile database,
private D-Bus/compositor/HOME and existing application PNG. It checks compact
favicons, expanded and floating browser icons, native album artwork, track changes,
player disappearance/reconnection, pause frame alpha/translation, rapid reversal
and reduced motion at 100/125/150/200%. Gallery tests check intermediate hover
scale, fixed layout dimensions, pointer actions and reduced motion at those scales.
Live account or browser playback is not manipulated by these tests.

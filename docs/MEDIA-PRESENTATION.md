# Media and widget presentation

The widget gallery Done button grows to 1.015 on hover over 180 ms with an
InOutSine curve. Its layout slot and pointer target remain unchanged.

Pause transitions belong to the complete player surface: artwork, metadata,
seek bar, transport and card background move right by 48 logical pixels and fade
as a unit over 280 ms. ShelfMedia never hides its own metadata on pause. Hosts
use PlaybackPresentation to dismiss their surface only after the exit completes.
Resuming reverses from the current progress. Explicitly opening a paused player
reveals the complete card. Reduced motion bypasses the transition.

Home temporarily suppresses only its media slot. After its fade completes, it
redistributes the width and gap over 180 ms without compressing the exiting
player controls. Calendar, weather, configured slots
and saved weights are preserved. Editor previews remain complete and inert.
A media-only Home dismisses when its player finishes exiting. The floating
player and dedicated expanded player dismiss their complete surfaces.

MprisState.expandedArtUrl preserves real player-supplied artwork, including
browser video thumbnails. A browser application's icon is only a fallback;
compact site favicons must not replace genuine video artwork in larger players.
Artwork and tint consumers share the same selection policy.

Validation uses a private MPRIS service, generated browser-profile database,
private D-Bus/compositor/HOME and existing application PNG. It checks compact
favicons, native browser/video artwork, fallback application icons, track changes,
player disappearance/reconnection, pause frame alpha/translation, rapid reversal
and reduced motion at 100/125/150/200%. Gallery tests check intermediate hover
scale, fixed layout dimensions, pointer actions and reduced motion at those scales.
Live account or browser playback is not manipulated by these tests.

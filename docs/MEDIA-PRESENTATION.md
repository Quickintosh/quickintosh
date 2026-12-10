# Media and widget presentation

The widget gallery Done button grows to 1.015 on hover over 180 ms with an
InOutSine curve. Its layout slot and pointer target remain unchanged.

Pausing changes playback state only. Artwork, title, artist, seek bar, transport
and background stay visible in Home, the expanded island and the floating player.
Configured Home cards retain their widths and positions; pause never closes a
window, removes a media slot or starts a metadata fade. Manual dismissal and
normal opening/closing transitions remain available. Resume updates the same
card without reconstructing its layout. This also applies with reduced motion.

MprisState.expandedArtUrl preserves real player-supplied artwork, including
browser video thumbnails. A browser application's icon is only a fallback;
the compact browser indicator always uses the browser application icon. It does
not query profile databases or download favicons. Larger players retain their
real video/album artwork independently.
Artwork and tint consumers share the same selection policy.

Validation uses a private MPRIS service, generated browser-profile database,
private D-Bus/compositor/HOME and existing application PNG. It checks compact
browser application icons, native browser/video artwork, fallback application icons, track changes,
player disappearance/reconnection, persistent paused metadata and layout, rapid playback changes
and reduced motion at 100/125/150/200%. Gallery tests check intermediate hover
scale, fixed layout dimensions, pointer actions and reduced motion at those scales.
Live account or browser playback is not manipulated by these tests.

Both panel editing actions use EditPillGlass with the same transparent color,
transparent rim tint, rim strength, 28px height and 14px radius. Each owning panel
supplies its scene backdrop; no black rectangle is added to the widget action.
Sound uses high-resolution PNGs for low/high speaker symbols. TahoeSlider keeps
its original handle geometry and renders the fill, shadow and inset focus rim
with Qt CurveRenderer. Curves receive per-pixel antialiasing instead of retaining
the coarse corner tessellation of a small Rectangle. The glass material remains
inside the handle; its shadow gutter is sampled at twice physical resolution.
Validation covers normal, hover, focus and pressed states at fractional positions
and 100/125/150/200% scales, including unchanged handle size and real pointer drag.

The handle shine is confined to the straight top segment of the capsule.
A fixed four-pixel inset previously let the white line and its round caps extend
beyond the curved shoulders when the pressed handle increased to 31×21px.
Regression checks cover the entire shine stroke in both handle sizes.

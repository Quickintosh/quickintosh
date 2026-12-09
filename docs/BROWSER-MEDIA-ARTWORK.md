# Browser media artwork

The shared MPRIS service preserves the media cover supplied by the player. When
no cover exists, it resolves the playing site's favicon as a real PNG, shared by
the expanded island, floating player, widgets and other consumers of
`MprisState.artUrl`. The compact island's Rosa Media adapter forwards the same
artwork for the selected player, so its small spinning image uses the favicon
as well, without starting a second lookup.

The lookup is event driven and debounced, not an idle polling process. It queries
only the MPRIS owner's browser profile, in read-only mode. Chromium derivatives
(including Ardia, Chrome, Brave, Edge, Vivaldi and Opera) and Gecko derivatives
(Firefox, Zen, Floorp and LibreWolf) share adapters. Custom profile arguments,
Firefox profiles.ini and Flatpak config roots are respected. When the browser
omits the URL, an unambiguous title match in that profile can identify the site;
ambiguous matches keep the existing music placeholder rather than a wrong icon.
Private/incognito pages may have neither cached favicon nor a public page URL.

When the cache contains only a small icon, the resolver checks the identified
origin's published touch/manifest icons and favicon, preferring higher source
resolution. The largest cached site icon wins over a smaller exact-page match.
Icons are contained with transparent padding in a 256px PNG, never cropped or
stretched out of proportion. A site that publishes only a tiny icon still limits
the detail available; resampling cannot recover missing original detail.

Any MPRIS browser exposing an HTTP(S) page URL can use the same origin lookup, with no cookies, authentication, page path or query sent. Redirects
to another origin are refused. Cached PNGs and origin cache entries are bounded
to 64 each; network results are reused for 24 hours. No account data is modified.
A browser must expose MPRIS to be controlled by the media UI; this change cannot
identify a site when neither its URL nor an unambiguous cached title is available.

Validation: `python3 -m unittest tests/test_browser_favicon.py` (Pillow required).

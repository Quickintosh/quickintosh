# Browser media artwork

The shared MPRIS service gives genuine player-supplied covers and browser video
thumbnails first priority. Expanded and floating players use the application's
icon only when real artwork is unavailable. A broken image is rejected for that
track and advances to the next fallback; controls and metadata remain intact.

When a browser omits artwork for a public YouTube video, a separate event-driven
resolver validates its video ID and downloads a public thumbnail. An absent URL
can be recovered only from an exact, unambiguous title in the owning browser's
read-only history. A present non-YouTube URL never falls back to unrelated history.
Requests have time, size and pixel limits; the private cache is limited to 48
PNGs. No cookies, login data or authentication are used. Results are guarded by
player/track identity and request generation so a late result cannot replace a
new track. Private and ambiguous pages retain their fallback.

Compact artwork keeps its site-favicon fallback. Expanded players never use a
low-resolution site favicon in place of a real media cover. The compact island's
Rosa Media adapter forwards the same selected player's compact artwork without
starting a second favicon lookup.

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

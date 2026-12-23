# Command Center PNG additions

Eight original glyphs were generated with the built-in `image_gen` tool and
normalized from their raster alpha. No SVG, font glyph, canvas or programmed
shape is used to construct these icons. The interface loads the PNGs through
`ShelfIcon`; transparent gutters preserve the shared 368 px optical box inside
512×512 files. Source and output hashes are recorded in `provenance.json`.

The common prompt requested one pure white monochrome glyph on genuine
transparency, medium-bold rounded strokes, centered front-facing construction,
72% optical bounds, clear negative spaces and readability at 29 px, without an
enclosing button, color, gradients, shadows, texture, word labels or 3D effects.
The subject prompts were:

- `calculator.png`: upright rounded calculator outline, upper display and
  separated three-column keypad, with a tall equals key.
- `emoji-face.png`: round friendly face outline, two solid eyes and curved smile.
- `translate-language.png`: overlapping speech bubbles containing A and 文.
- `teleprompter-display.png`: display with three text lines, a reading cue and
  a short stand.
- `developer-code.png`: left/right angle brackets with a diagonal slash.
- `breather-wind.png`: three flowing horizontal strokes with softly curled ends.
- `notes-vault.png`: closed notebook with a spine and a diamond on its cover.
- `api-cloud-usage.png`: cloud outline containing three ascending usage bars.

Other catalog actions reuse appropriate existing PNGs, such as the terminal,
command key, activity spark, target and CPU. Home customization and Action Ring
use the same semantic roles for the same actions. All 38 catalog entries resolve
to distinct loaded bitmap assets; different actions do not share a fallback.

Compiled private UI verification checks every PNG's loaded state and actual
source at 29 px, all 33 internal routing actions, favorites/search, Home
assignment and Return/Space activation. External application launchers were not
executed by that test. Real-size catalog and calculator captures were inspected.

Applications follow-up: `applications-a.png` was generated with built-in
image_gen as one monochrome white, rounded three-stick App Store-style A,
centered on transparency, no badge/background/shadow/text. It replaces only the
Applications catalog glyph. Source/output hashes and alpha normalization are
in provenance.json; the user's reference establishes its intended silhouette.

Batteries follow-up (2026-12-13): `battery-command.png` is a generated white
battery outline with a separate charge block at 60%, as requested. It is used
by the Batteries catalog tile. The alpha was cleaned and normalized to the
shared 368px optical bounds on a 512px transparent canvas. The complete prompt,
processing steps and hashes are recorded in `provenance.json`.

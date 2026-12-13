# Website rebuild — 30 November 2026

The website was rebuilt from zero in `site/src`, using Astro 7.4.13,
TypeScript 6.0.3 and GSAP 3.15.1, with a committed npm lockfile. TypeScript 6
is deliberate: the current Astro checker does not support TypeScript 7.
Manrope is self-hosted. No application framework runtime is shipped.

The previous site's HTML, CSS and JavaScript are not imported. Actual native
capture media is retained. All individual playback/seek/fullscreen controls
were removed. The only range control compares actual light/dark screenshots.
The only global motion control is an accessibility preference in the footer.

## Presentation

- Responsive desktop opening and direct chapter navigation. A tabbed tour shows usage reports, settings, menu bar options and cloud storage.
- Native-scroll island sequence: music, widget customization and file tray.
- Interactive widget and file demonstrations, plus ten activity states.
- Paired Liquid Glass captures, real lock screen, desktop tools and settings.
- Draggable theme comparison and 32 searchable feature previews. Arrow keys cycle within filtered results.
- Portuguese, English and Spanish, from 320 px to large desktop layouts.

Videos load on intersection. Hidden panels, background tabs and offscreen
videos pause. At most two loops play, prioritized by distance to viewport
center. Hidden/offscreen decoders are released after 1.5 seconds, while the
real poster remains available. An open feature dialog owns playback. Closing releases its video.
Reduced motion removes pinning and displays all three island chapters in
normal flow; it also pauses video and disables animated transitions.

## Reproduce

See [site/README.md](../../site/README.md) and [PRODUCTION.md](PRODUCTION.md).
`qa_story.js` verifies languages, widths, input, media dialogs and scrolling.
`qa_story_motion.js` verifies actual decoding and resize cleanup.
`qa_story_screenshots.js` repeats the final website review shots without desktop
interaction. Capture scenes themselves remain scripted in tools/presentation.

## Research and skills

The [Droppy site](https://getdroppy.app/) was reviewed for product-led,
autoplay demonstrations and feature discovery. Its source and media were not
copied. Implementation follows the official
[GSAP ScrollTrigger documentation](https://gsap.com/docs/v3/Plugins/ScrollTrigger/)
and [Astro deployment documentation](https://docs.astro.build/en/guides/deploy/github/).

Installed/reviewed skills: frontend-design from anthropics/skills; official
GSAP core, timeline, ScrollTrigger and performance skills; Vercel web interface
guidelines; current UI UX Pro Max. Repository popularity is a discovery signal,
not a guarantee of design quality. Versions are pinned for reproducibility.

The previous capture and website QA reports are historical. Current website
reports are `story-browser-validation.json`, `story-motion-validation.json`
and `story-public-validation.json`. Headless timing is diagnostic, not a
promise of zero lag on every device. Encoded native media remains 60 FPS;
no synthetic frames or forced playback speed are used.

# Quickintosh website

A new Astro + TypeScript + GSAP implementation. The old website is not imported.

```sh
npm ci --prefix site
npm --prefix site run check
python3 tools/presentation/build_site.py
npm --prefix site run preview -- --port 4321
```

Open `http://127.0.0.1:4321/quickintosh/pt.html` (also `en.html`, `es.html`).
`site/src` is canonical. `website` is its generated static mirror. GitHub Pages
builds `site/dist` from the lockfile. `site/public/assets` links to the real,
versioned native captures in `website/assets`; do not replace it with mock UI.

`tools/presentation/qa_story.js` is the repeatable Playwright browser QA script.
Run it via the Playwright CLI `run-code` in a headless browser. Capture scripts
remain in `tools/presentation`; they use isolated native compositor sessions.

Motion uses native page scrolling with one GSAP pinned sequence, reversible
chapter transitions and two restrained glass parallax views. Videos have no
player controls, load on intersection and pause offscreen, in hidden panels,
when the tab is hidden or when reduced motion is selected. At most two loops
play simultaneously. The footer provides a global reduced-motion preference;
OS preference is respected until explicitly overridden. Feature tabs, activity
selectors, theme comparison, search and media dialogs support keyboard input.

The browser runner saves JSON evidence and accepts `--base` for the public site:

```sh
python3 tools/presentation/run_browser_qa.py \
  --script tools/presentation/qa_story.js \
  --base https://anglesofsin.github.io/quickintosh/ \
  --output /tmp/quickintosh-public-qa.json
```

Start the `qi-story` Playwright CLI session in headless mode first. The runner
uses the installed skill wrapper, or falls back to `npx @playwright/cli`.

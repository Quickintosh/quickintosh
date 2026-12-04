# Inteligence — Tahoe comparison, 4 December 2026

The former large dark panel, fixed model selector and generic failure were
replaced by the actual compact Siri interaction pattern documented for **macOS
26 Tahoe**, not a concept image of a future Siri release.

Reference: [AbilityNet Tahoe Siri walkthrough](https://mcmw.abilitynet.org.uk/how-to-use-siri-the-digital-assistant-in-macos-26-tahoe).
The comparison script downloads the original typing and speaking screenshots.
The reference pill measures 344 × 40 px, starting at x195/y46 in the 556 × 207
source; its right inset is 17 px. Our transparent native surface adds 3 px
around the same 344 × 40 pill. Placement targets 17 px from the monitor’s right
edge and 46 px from its top, accounting for that transparent inset. A separate
response card starts 7 px below the pill. Background sampling, text and platform
font rasterization differ; this is not proof of identical proprietary rendering.

![Actual Tahoe and isolated Qt comparison](media/inteligence-tahoe-20261204/comparison.png)

## Corrections and evidence

- Displayed name is `Inteligence`; no product heading, model dropdown or footer.
- Keyboard shortcut opens voice; menu opens typing; mic changes modes.
- Corrected the SDK voice endpoint, which previously returned 404.
- Transition cancellation prevents overlapping voice connections and live mic
  tracks after switching to text. The UI test connects the real SDK to a local
  WebRTC peer with fake audio, then checks `connectionState=connected` and all
  captured tracks `ended` after switching modes.
- Model discovery uses the installed client version, filters hidden/internal
  review models and repairs an obsolete persisted model selection.
- A minimal real-account request returned HTTP 429 `usage_limit_reached`.
  The UI now displays that condition specifically and suppresses a pointless
  immediate retry. Local fixtures cannot prove live account voice entitlement.
- Backend tests cover local authentication, origin/host checks, encrypted
  persistence, model metadata, streaming, signaling and server cleanup.
- Headless Sway runs the actual Qt/WebEngine application with separate HOME,
  runtime and no real microphone. Chromium sandbox remains enabled. Test-only
  GPU disabling is not included in production launch flags.
- Native Hyprland placement uses its existing Lua dispatch API and a validated
  floating/borderless rule. Nested Hyprland could not initialize its Aquamarine
  backend in this test environment; native placement is **not visually verified**.
  No user's active windows or workspaces were manipulated to bypass isolation.

## Reproduce

See [capture instructions](../../tools/reviews/intelligence/README.md).
After a successful capture:

```sh
python3 tools/reviews/intelligence/compare.py CAPTURE_DIRECTORY \
  docs/validation/media/inteligence-tahoe-20261204/comparison.png
node --test tests/test_intelligence_service.mjs tests/test_inteligence_transport.mjs
python3 -m unittest discover -s tests -p test_legacy_glass.py
```

Screenshots show fixtures except for the separately documented real quota
response. They do not contain an account token or a real conversation.

## Results

- 6 Node test groups passed; 4 legacy glass migration tests passed.
- Final isolated Qt run passed all assertions: 344 × 40 geometry, no select,
  connected local voice peer, explicit quota message, Retry hidden and every
  fake microphone track ended.
- Shell-only Nix package built successfully at
  `/nix/store/v6flkshnrxsgsl7ni084awp7c1q0xkz9-quickintosh`.
  All eight production assistant sources/assets matched the packaged copies
  byte for byte. The packaged CLI booted with a private HOME/runtime and
  correctly returned unauthenticated; its own test backend was then stopped.
- No current-session activation was performed during this correction.

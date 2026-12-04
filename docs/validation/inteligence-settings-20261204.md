# Inteligence Settings review — 4 December 2026

- Reused the existing encrypted ChatGPT account for voice, typing and projects. Removed the duplicate project sign-in row. The tunnel connection remains a distinct infrastructure requirement of the upstream runtime, not a second ChatGPT account.
- Scoped catalog errors to the model section before generic account error handling; failed discovery exits loading and does not remove authentication or invent models.
- Real isolated Chromium probe using the assistant's own saved session reached ChatGPT with HTTP 403. This external refusal remains unresolved; model discovery must not be described as working with the real account. No browser credentials or probe response content are committed.
- Replaced all five Basic dialogs with a shared native sheet: rounded surface, theme-aware contrast, SF fonts, Tahoe buttons, focus and Escape cancellation. MCP setup separates web URLs and local executables, hiding local arguments for web connections and replacing the default checkbox with the shared switch.
- Reduced conditional settings clutter. Added English/Portuguese/Spanish strings.

Validation: 40 JavaScript tests passed serially; the added catalog-403 regression also passed (4 catalog tests total). Eight Python tests passed. Native Settings fixture exercised voice/model preferences, disabled invalid Save actions, modal cancellation, centered deletion and access modes, and captured the actual dialogs in a private compositor. The first parallel JavaScript run hit the existing wall-clock ICE latency assertion under load; its serial rerun passed. Test windows never appeared on the user's display.

The shell-only builder preserved the pinned Hyprland derivation. Final packaged source was compared byte-for-byte with the edited Settings, state, translations and catalog files. Full package and Settings load checks are recorded in the local review logs before activation.

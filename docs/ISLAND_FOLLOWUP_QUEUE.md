# Approved Dynamic Island follow-ups

This list preserves the user's additions to the original Droppy adaptation.
It does not replace the feature matrix or narrow the original scope.

1. Published and applied (`3f1e147f`): menu-bar readout, compact calendar layout
   and normal-stream AI clear-action recovery, with compiled UI checks.
2. Published and applied (`1bf9c169`): replace incorrect/repeated Command Center icons with distinct, function-
   appropriate PNGs. A calculator must read as a calculator. Keep the same
   visual weight, optical size and alignment across the catalog and Home editor.
3. Published and applied (`6062cf38`): post-activation previous/next track motion, based on frame-by-frame
   inspection of the site's real videos. Preserve playback actions and Discord.
4. Implemented and privately verified: Home customization — usable top drag handles for reordering, horizontal
   wheel navigation through the options, and cancel/done circles aligned with
   the other option circles. Verify real dragging, scrolling, save and cancel.
5. Implemented and privately verified: calendar lower-edge clipping — the rounded lower edge
   must not flatten at an invisible crop line. Verify full-panel pixels and
   preserve glass, using the supplied lower-edge screenshots as evidence.
6. Continue the complete feature/reference audit and final button/state checks
   recorded in `island-droppy-feature-matrix.json`; no partial test establishes
   parity for an entire feature.
7. Implemented and privately verified: Finder image-viewer Ctrl+wheel — cursor-anchored
   image zoom, synchronized percent/+/- controls, normal scrolling without Ctrl,
   scrollbars for overflow, preserved layout and honest input-device test limits.

All changes require review, a main-branch commit, push, compilation where
applicable and isolated visual/interaction evidence. Icons must be PNG assets;
code may load, position and configure them, but must not draw glyphs.

8. Verified fixed by the shared border calculation: Quick Terminal edge clipping (`voC6Kc` reference): measure
   the command input and output panel against every clipping ancestor; repair
   the cut leading/rounded corners while preserving glass, then inspect other
   tool forms for the same defect. Queued after the current completed slice.

9. Implemented and privately verified: additional Home/Weather editing polish (egiuKE/cWDzGR/57C5RK/6TNDFr/
   wt9McW/9Wpcz8 references): put Weather's transparent ellipsis above its
   content card rather than inside it; keep all widget content inside its edit
   frame, including expanded states, with no Weather cap above the frame.
   Replace the hard catalog clipping edge while scrolling with a soft blur
   transition. Preserve actions and validate normal/edit/expanded/scroll states.
   Queued after the current work, as requested.

10. Implemented and verified: Quick Translate runtime dependency and add source-language selection
    alongside target language; validate real process/error/recovery behavior.
    Measure the supplied laptop icon inside its circular media button and
    correct its optical centering (kjMDp9/1r9WDz/QKNSaV references inspected).

11. Implemented and privately verified: spinning photo/artwork quality in the compact island (BkCosG
    reference inspected): check decoded source resolution, texture filtering,
    rotation/scaling and device pixel ratio; compare still/moving captures.
    Preserve artwork identity and animation; queued after current work.

12. Command Center Applications icon: replace the current four-square glyph
    with a PNG of the macOS-style A from the supplied references VT9xLC/vxhYuz
    (both inspected). Preserve its button size, alignment, label and action;
    use image generation, not programmed glyphs. Queued as requested.

13. Emoji Picker opened by the Dynamic Island only: center it on the screen,
    remove its anchor tail and place the close X at the upper right. Preserve
    other opening contexts. References VpLuv0/md3MVx inspected. Queued after
    current work as requested.

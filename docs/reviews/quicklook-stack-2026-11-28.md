# Quick Look in Dock stacks

- Exclude Quick Look windows by title before building Dock groups. Also hide
  explicit Quick Look entries in pinned/recent lists.
- Keep the stack card visible while previewing; release its keyboard grab and
  input region to the preview. Closing Quick Look restores the existing stack.
- Open stack previews directly through QuickLookState instead of spawning a
  Python/CLI opener and marking the stack closed.
- Focus the preview using Hyprland's native eval dispatcher. Remove the dynamic
  import of the Dock worker, which requires unrelated app_catalog dependencies.
  Use a validated hexadecimal window address and acknowledge successful focus.
- Begin common image/video/audio previews from their file URL before metadata
  inspection completes. Do not overlay a metadata spinner on these media.

Validation: 14 Quick Look backend tests and 8 Dock backend tests passed. Private
nested Hyprland check repeated image opening/closing three times, confirmed the
stack stayed open, preview kind was immediately image, and compositor focus moved
to the preview. The final check used installed themed/scaled sources with only
these changes overlaid. Software-compositor timings include CLI polling and
cannot establish zero latency or representative first-frame speed. Large files,
PDF rendering, network storage and codecs still have unavoidable decode/read time.

`tests/check_quicklook_stack_ui.py` runs only in a private /tmp compositor; set
QI_QUICKLOOK_SOURCE, QI_QUICKLOOK_OUTPUT and QI_TEST_QS. Screenshots and result JSON
are in ~/.local/state/quickintosh/reviews/quicklook-stack-20261128 locally.

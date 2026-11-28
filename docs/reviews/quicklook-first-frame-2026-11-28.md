# Quick Look: present media with the window

The native window used to map as soon as `opened` changed, before its asynchronous
Image decoded. The active installed image also had cache disabled and a fixed
2400×2400 decode target. Those settings made reopening and ordinary small previews
needlessly expensive.

- Set initial media data before opening. Decode the real preview while the native
  window is unmapped, and present it as soon as the image/GIF is ready or the first
  video frame reaches its sink. No fixed waiting timer or synchronous UI decode.
- Latch presentation for the open request, avoiding remapping during resize/zoom.
  Retain the previous image while a replacement resolution is loading.
- Enable Qt image cache. Decode for viewport × zoom × display DPR, preserving
  zoom detail instead of requesting a fixed oversized bitmap for every opening.
- Renew focus timing at actual presentation; closing before preparation completes
  must not map an empty closing animation. Error views remain accessible.

Validation in private nested Hyprland with installed themed/scaled sources:
three repeated image openings, then a separate five-case run covering a cold PNG,
cached PNG, 5000×3500 JPEG, animated GIF and H.264 video. FrameAnimation samples
recorded no visible image frames lacking decoded content; compositor focus and
persistent Downloads stack were also asserted. All 14 backend tests pass. The
software compositor and IPC polling do not provide real GPU presentation latency.
Disk reads and decoding cannot be literally instantaneous for arbitrary files;
this change prevents an empty window from being shown before the media is ready.

Test: `tests/check_quicklook_first_frame_ui.py`, with private /tmp compositor,
no session bus, QI_QUICKLOOK_SOURCE, QI_QUICKLOOK_OUTPUT and QI_TEST_QS.
Local evidence: ~/.local/state/quickintosh/reviews/quicklook-first-frame-20261128.

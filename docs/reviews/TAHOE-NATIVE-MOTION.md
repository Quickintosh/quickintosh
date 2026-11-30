# Native Tahoe motion reference — measured, not inferred from Quickintosh

Source: https://www.youtube.com/watch?v=yPn777Z16Q0 , excerpt 80–100 s.
The downloaded stream is 24 fps. Clip timestamps below are relative to 80 s.
Inspection: an uninterrupted shot at 12–14 s contains close and reopen without
a visible camera zoom during those transitions. It is a publicly edited video,
not a controlled experiment on a locally available Mac. Build and accessibility
settings have not been independently verified. Do not generalize to all Tahoe builds.

Measurement: scale decoded frames uniformly to 480×270 for analysis, fixed panel
ROI (304,35)–(470,225), mean absolute RGB difference against closed frame 22,
normalized to open frame 2. This metric measures visible panel difference,
not alpha, GPU frame pacing or exact native easing. No frames interpolated.

Close: last fully open frame 8 (12.333 s); first changed frame 9 (12.375 s);
first visually absent frame 14 (12.583 s). The observed interval from last-open
to absent is 250 ms; transition onset/end uncertainty is one frame (41.667 ms).
Open: last visually absent frame 30 (13.250 s); first visible frame 31 (13.292 s);
fully open frame 36 (13.500 s): 250 ms, same sampling uncertainty.
The uncut sequence supports an approximate 208–292 ms transition range, not a
claim of exact 250 ms native implementation duration.

The earlier 60 fps reference (2syWyZTGOtQ, excerpt 175–212 s) is unsuitable for
onset duration: its first open frame coincides with editing/zoom. It was rejected
for timing, not silently used as a measurement.

Quickintosh current configured CC timing under default ShellMotion:
opening 500×.56=280 ms; closing 400×.55=220 ms, subject to user motion scale.
Both lie within this coarse native observation range. This establishes timing
compatibility at the video's resolution, NOT equivalent animation or material.
Existing headless traces show render completion can take longer under software
rendering. Those traces cannot establish matching native Mac frame pacing.

Apple's materialize documentation explicitly describes fading content and
animating glass material without matching another effect's geometry:
https://developer.apple.com/documentation/swiftui/glasseffecttransition/materialize
That is a separate behavior from timing; our current whole-panel fade/scale does
not prove materialize parity. Exact easing/material parity remains unproven.

Artifacts (outside Git):
~/.local/state/quickintosh/reviews/tahoe-native-motion-20261129/
continuous-frames.png: actual 24 fps decoded sequence, 12–14 s.
native-panel-curve.json: per-frame measurements.

Reproduction after decoding the 12–14 s interval into 001.png…048.png at
480×270 (24 fps, no interpolated frames):

```sh
python3 tools/visual/measure_panel_frames.py /path/to/frames \
  --fps 24 --start 12 --closed 22 --opened 2 \
  --roi 304,35,470,225 --output native-panel-curve.json
```

Requires Pillow. Re-running this measurement reproduced all 48 numeric records
exactly. `native-close-open-evidence.png` shows the seven actual frames spanning
each transition, with timestamps. This is evidence of the reference behavior,
not a screenshot of Quickintosh or a claim of visual equivalence.

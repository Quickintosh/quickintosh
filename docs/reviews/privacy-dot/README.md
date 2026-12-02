# Privacy dot placement

The island indicator is inset 10 px from the capsule's right edge while idle. Real primary, expanded or satellite activity moves it to the rendered right edge plus 8 px. A single 320 ms InOutCubic departure property interpolates both positions and reverses from its current value; animated island geometry remains tracked each frame without chasing an independently animated x binding.

The existing 5 px colored dot keeps its diameter and gains a 1 px black outer rim. Only IslandWindow is decorated. The independent fullscreen/corner indicator is not changed.

Validation: native Qt offscreen test of idle/active endpoints, intermediate motion and reversal. The PNGs are isolated placement-component previews, not whole-shell screenshots. Runtime assembly was checked for QML loading errors after activation.

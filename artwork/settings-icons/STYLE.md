# Settings icon style

Apple HIG and generate-icons informed this replacement. Icons are original generated raster artwork, not Apple-provided SF Symbols.

Sidebar and Menu Bar settings use 256 px PNG tiles with transparent filtering margins. Standard uses bright backgrounds and high-contrast foregrounds. Dark uses charcoal tiles, subtle edge highlights and bold, optically centered symbols in their category colors. Every catalog category has a deliberate semantic assignment. Capture uses a camera/frame; compositor uses overlapping windows with sparkle. Control Center: plain white template-style symbols, no colored tiles. All assets use PNG alpha and consistent optical size.

The source atlases are retained. Code only extracts image regions and loads PNGs; it does not draw icons. Review symbols against their actual labels at 23/24 px and check transparent edges, contrast, duplication and padding before deployment.

# Settings icon style

Apple HIG and generate-icons informed this replacement. Icons are original generated raster artwork, not Apple-provided SF Symbols.

Sidebar: colored rounded tiles, consistent front-facing perspective, centered white pictograms, 256 px PNG source with transparent filtering margin for 19/23/27 px display. Every catalog category has a deliberate semantic assignment. Capture uses a camera/frame; compositor uses overlapping windows with sparkle. Control Center: plain white template-style symbols, no colored tiles. All assets use PNG alpha and consistent optical size.

The source atlases are retained. Code only extracts image regions and loads PNGs; it does not draw icons. Review symbols against their actual labels at 23/24 px and check transparent edges, contrast, duplication and padding before deployment.

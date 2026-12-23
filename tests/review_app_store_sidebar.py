"""Verify private 1220x758 App Store captures with the default blue accent.

Use the same filename prefix for each PNG. Start on Discover, hover Arcade
(hover), move outside the sidebar (mouse), press Tab (tab), Tab then
Shift+Tab (backtab). Leave and return to the workspace 50 times (return-1
through return-50). Press Down (down), then click Discover (last).
Run with the path prefix, without the trailing dash or PNG extension.
"""
import argparse
from PIL import Image


def check(prefix):
    # Sample through the flat fill to the right of the labels. Exclude icons,
    # text antialiasing and the corner radius from the focus measurement.
    def column(label):
        with Image.open(f"{prefix}-{label}.png") as image:
            if image.size != (1220, 758):
                raise ValueError(f"{label}: unexpected viewport {image.size}")
            pixels = image.crop((155, 0, 156, 418)).convert("RGB")
            return [pixels.getpixel((0, y)) for y in range(pixels.height)]

    def ring(label, expected):
        colors = column(label)
        edges = [y for y in range(110, 418) if colors[y][2] - colors[y][0] > 110]
        if edges != expected:
            raise AssertionError(f"{label}: unexpected focus edges {edges}")
        if colors[130] == colors[150]:
            raise AssertionError(f"{label}: active row missing")

    hover = column("hover")
    if (len(set(hover[148:152])) != 1 or hover[147] == hover[148]
            or hover[151] == hover[152]):
        raise AssertionError("Expected four clear pixels between Discover and Arcade")
    for label in ("mouse", "hover", "last"):
        ring(label, [])
    for label in ("tab", "backtab"):
        ring(label, [152, 153, 184, 185])
    for index in range(1, 51):
        ring(f"return-{index}", [])
    ring("down", [190, 191, 222, 223])
    print("PASS 4px gap, mouse, Tab, Shift+Tab, 50 returns, Down and click")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefix")
    check(parser.parse_args().prefix)

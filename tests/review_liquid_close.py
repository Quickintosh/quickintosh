"""Check a Liquid close sequence on a solid blue or light wallpaper.

Pass one directory per floating window with open.ppm, timestamped frames
(0000.ppm, 0064.ppm, ...) and end.ppm. Capture the full output without
panels or cursor. Test both an off-centre window and one kept open across
a compositor config reload, which can invalidate cached shadow extents.
"""
from pathlib import Path
import sys

from PIL import Image, ImageChops


def check(directory):
    with Image.open(directory / 'end.ppm') as end:
        desk = end.getchannel('B')
    lo, hi = desk.getextrema()
    assert hi - lo <= 2, (directory, 'residual pixels')

    def measure(path, initial=None):
        with Image.open(path) as frame:
            delta = ImageChops.difference(frame.getchannel('B'), desk)
        box = delta.point(lambda v: 255 if v > 3 else 0).getbbox()
        if not box:
            return None
        left, top, right, bottom = box
        # The compressed tip can legitimately collapse the shadow to a pixel.
        if initial and (right - left < (initial[2] - initial[0]) / 2 or
                        bottom - top < (initial[3] - initial[1]) / 2):
            return None
        # A soft shadow barely differs from the wallpaper at its outermost
        # visible row or column. A rectangular crop exposes a dark strip.
        edges = [
            (left > 0, (left, top, left + 1, bottom)),
            (right < delta.width, (right - 1, top, right, bottom)),
            (top > 0, (left, top, right, top + 1)),
            (bottom < delta.height, (left, bottom - 1, right, bottom)),
        ]
        for inside, strip in edges:
            if inside:
                peak = delta.crop(strip).getextrema()[1]
                assert peak <= 16, (path, 'cut shadow', strip, peak)
        return box

    initial = measure(directory / 'open.ppm')
    assert initial, (directory, 'missing window')
    paths = sorted(directory.glob('[0-9]*.ppm'))
    boxes = [measure(p, initial) for p in paths]
    assert any(box and box != initial for box in boxes), (directory, 'no moving frame')
    assert measure(paths[-1]) is None, (directory, 'unfinished close')
    print(directory, len(paths), 'frames OK')


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit('usage: review_liquid_close.py FRAME_DIRECTORY ...')
    for name in sys.argv[1:]:
        check(Path(name))

"""Normalize generated PNG alpha; does not draw or reconstruct glyph geometry.
Explicitly authorized image cleanup: remove disconnected speckles, smooth the
existing alpha, fit its measured bounds into a consistent optical box.
"""
from pathlib import Path
from collections import deque
import argparse, hashlib, json, shutil
from PIL import Image, ImageFilter


def normalize(source, target):
    with Image.open(source) as original:
        alpha = original.convert('RGBA').getchannel('A')
    alpha = alpha.point(lambda value: 255 if value >= 220 else 0)
    alpha = alpha.filter(ImageFilter.MedianFilter(5))
    width, height = alpha.size
    pixels = bytearray(alpha.tobytes())
    visited = bytearray(len(pixels))
    components = []
    for start, value in enumerate(pixels):
        if not value or visited[start]:
            continue
        queue = deque([start]); visited[start] = 1; component = []
        while queue:
            index = queue.popleft(); component.append(index)
            x, y = index % width, index // width
            for neighbor in (index - 1 if x else -1, index + 1 if x + 1 < width else -1,
                             index - width if y else -1, index + width if y + 1 < height else -1):
                if neighbor >= 0 and pixels[neighbor] and not visited[neighbor]:
                    visited[neighbor] = 1; queue.append(neighbor)
        components.append(component)
    if not components:
        raise ValueError(f'Empty alpha: {source}')
    threshold = max(64, len(max(components, key=len)) * .035)
    clean = bytearray(len(pixels)); retained = 0
    for component in components:
        if len(component) >= threshold:
            retained += 1
            for index in component:
                clean[index] = 255
    alpha = Image.frombytes('L', (width, height), bytes(clean))
    alpha = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
    box = alpha.getbbox(); alpha = alpha.crop(box)
    scale = 368 / max(alpha.size)
    size = tuple(max(1, round(v * scale)) for v in alpha.size)
    alpha = alpha.resize(size, Image.Resampling.LANCZOS)
    canvas = Image.new('RGBA', (512, 512), (255, 255, 255, 0))
    glyph = Image.new('RGBA', size, (255, 255, 255, 255)); glyph.putalpha(alpha)
    canvas.paste(glyph, ((512-size[0])//2, (512-size[1])//2))
    target.parent.mkdir(parents=True, exist_ok=True); canvas.save(target)
    return {'sourceSha256': hashlib.sha256(Path(source).read_bytes()).hexdigest(),
            'sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
            'alphaBounds': list(canvas.getchannel('A').getbbox()), 'components': retained}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs', type=Path); parser.add_argument('output', type=Path)
    args = parser.parse_args(); manifest = {}
    for name, source in json.loads(args.inputs.read_text()).items():
        manifest[name] = normalize(source, args.output / (name + '.png'))
    (args.output / 'provenance.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(f'Normalized {len(manifest)} existing PNG glyphs')

if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Preview the actual application fallback renderer, bypassing authored theme aliases."""
import argparse
import importlib.util
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('source', type=Path)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--rsvg', default='rsvg-convert')
args = parser.parse_args()
folder = Path(__file__).resolve().parents[1] / 'modules/quickintosh/layered-icons'
sys.path.insert(0, str(folder))
sys.argv = ['preview', args.rsvg]
spec = importlib.util.spec_from_file_location('materials', folder / 'fast-renderer.py')
renderer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(renderer)
args.output.mkdir(parents=True, exist_ok=True)
items = [('Original', Image.open(args.source).convert('RGBA'))]
for mode, label in [('light', 'Claro'), ('dark', 'Escuro'), ('tinted', 'Tintado'), ('clear', 'Glass')]:
    result = renderer.render({'source': str(args.source.resolve()), 'appearance': mode,
                              'dark': mode != 'light', 'applicationFallback': True,
                              'palette': {'container': '#353a51', 'ink': '#c4c9ff'}, 'strength': .8})
    image = Image.open(result['path']).convert('RGBA')
    image.save(args.output / (mode + '.png'))
    items.append((label, image))
font_path = subprocess.check_output(['fc-match', '-f', '%{file}', 'SF Pro Display'], text=True).strip()
font = ImageFont.truetype(font_path, 22)
small = ImageFont.truetype(font_path, 16)
title = ImageFont.truetype(font_path, 28)
sheet = Image.new('RGB', (1060, 390), '#181a20')
draw = ImageDraw.Draw(sheet)
draw.text((30, 23), 'Tratamento automático do ícone original', font=title, fill='#fafafa')
draw.text((30, 64), 'Prévia gerada pelo renderer do Quickintosh, sem usar uma correspondência do tema.', font=small, fill='#aeb3c0')
for index, (label, image) in enumerate(items):
    x = 30 + index * 207
    draw.rounded_rectangle((x, 108, x + 181, 340), radius=20, fill='#262933', outline='#383d4a')
    large = image.copy()
    large.thumbnail((152, 152), Image.Resampling.LANCZOS)
    sheet.paste(large, (x + (182 - large.width) // 2, 126 + (152 - large.height) // 2), large)
    draw.text((x + 91, 303), label, font=font, fill='#eeeeef', anchor='mm')
    small_image = image.copy()
    small_image.thumbnail((32, 32), Image.Resampling.LANCZOS)
    sheet.paste(small_image, (x + 145, 310), small_image)
sheet.save(args.output / 'comparison.png')
print(args.output / 'comparison.png')

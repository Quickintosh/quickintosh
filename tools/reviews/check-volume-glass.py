"""Check actual native glass screenshots from the 900×650 striped review fixture.
Requires Pillow. Counter activity is insufficient: the panel must visibly suppress
high-frequency background detail. No image is edited or synthesized here.
"""
import argparse,json,statistics
from pathlib import Path
from PIL import Image
p=argparse.ArgumentParser();p.add_argument('before',type=Path);p.add_argument('after',type=Path);args=p.parse_args()
def measure(path):
 image=Image.open(path).convert('RGB');assert image.size==(900,650),image.size
 def contrast(start,end):return statistics.pstdev(sum(image.getpixel((x,130)))/3 for x in range(start,end))
 raw=contrast(180,300);panel=contrast(390,510)
 assert raw>40,'A detailed diagnostic background is required; flat colors cannot verify glass.'
 return {'rawContrast':raw,'panelContrast':panel,'ratio':panel/raw}
result={'before':measure(args.before),'after':measure(args.after)}
assert result['before']['ratio']>.75,result
assert result['after']['ratio']<.35,result
print(json.dumps(result,indent=2))

"""Check captured pixels for stale magenta diagnostics and unreadable light clocks."""
from pathlib import Path
import json,sys
from PIL import Image
root=Path(sys.argv[1]);report=json.loads((root/'report.json').read_text());assert len(report)==12,report
checks=[]
for row in report:
 image=Image.open(row['capture']).convert('RGB');w,h=image.size
 magenta=sum(image.getpixel((x,y))==(255,0,255) for x in range(w-8,w) for y in range(int(h*.1),int(h*.35)))
 assert magenta==0,(row,'magenta viewport edge')
 dark_clock_pixels=None
 if row['background']=='light':
  dark_clock_pixels=sum(max(image.getpixel((x,y)))<190 for x in range(int(w*.32),int(w*.68)) for y in range(int(h*.04),int(h*.36)))
  assert dark_clock_pixels>500,(row,'clock insufficiently distinct on light background',dark_clock_pixels)
  sample=image.getpixel((int(w*.62+9*float(row['scale'])),int(h*.42+18*float(row['scale']))))
  assert max(sample)<180,(row,'white password text lacks contrast',sample)
 checks.append(dict(scale=row['scale'],background=row['background'],viewportMagentaPixels=magenta,darkClockPixels=dark_clock_pixels,size=[w,h]))
(root/'pixel-checks.json').write_text(json.dumps(checks,indent=2));print('PASS: 12 valid captures, no magenta viewport edges, readable light clock at every scale.')

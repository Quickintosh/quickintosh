"""Validate the shipped baked sequence, including its last-to-first boundary."""
from pathlib import Path
import json
from PIL import Image, ImageChops, ImageStat
base=Path(__file__).resolve().parents[1]/'modules/quickintosh/personalization/weather-frames'
with Image.open(base/'rain-loop.webp') as movie:
 assert movie.size==(384,256) and movie.n_frames==60
 frames=[];durations=[]
 for index in range(movie.n_frames):
  movie.seek(index);movie.load();frames.append(movie.convert('RGB').copy());durations.append(movie.info['duration'])
assert 1950<=sum(durations)<=2050,(durations,sum(durations))
def difference(a,b):return sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3
steps=[difference(a,b) for a,b in zip(frames,frames[1:])]
seam=difference(frames[-1],frames[0])
assert max(steps)<2.0 and min(steps)>0,steps
assert seam<=max(steps)*1.5,('Loop seam exceeds neighboring motion',seam,max(steps))
assert difference(frames[0],frames[30])>1.0,'Sequence must contain real changing raster pixels'
assert (base/'rain-loop.webp').stat().st_size<3_000_000
print(json.dumps(dict(frames=60,size=[384,256],durationMs=sum(durations),maxStep=max(steps),loopSeam=seam,bytes=(base/'rain-loop.webp').stat().st_size)))

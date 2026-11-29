"""Exact-size pixel comparison. Never resizes, aligns, or masks automatically."""
import argparse,json,math
from pathlib import Path
from PIL import Image,ImageChops,ImageDraw,ImageStat

def compare(reference,candidate,mask=None):
 if reference.size!=candidate.size:raise ValueError('Different dimensions; supply matching-scale captures/crops explicitly')
 a=reference.convert('RGBA');b=candidate.convert('RGBA')
 if mask is None:mask=Image.new('L',a.size,255)
 if mask.size!=a.size:raise ValueError('Mask dimensions differ')
 mask=mask.convert('L').point(lambda x:255 if x else 0)
 count=mask.histogram()[255]
 if not count:raise ValueError('Empty comparison mask')
 diff=ImageChops.difference(a,b);channels=diff.split()
 maximum=channels[0]
 for channel in channels[1:]:maximum=ImageChops.lighter(maximum,channel)
 stat=ImageStat.Stat(diff,mask)
 exact=ImageChops.multiply(maximum.point(lambda x:255 if x==0 else 0),mask).histogram()[255]
 within2=ImageChops.multiply(maximum.point(lambda x:255 if x<=2 else 0),mask).histogram()[255]
 changed=ImageChops.multiply(maximum,mask)
 report={'width':a.width,'height':a.height,'comparedPixels':count,'exactPixels':exact,'exactPercent':100*exact/count,'within2Percent':100*within2/count,'meanAbsoluteRGBA':stat.mean,'rootMeanSquareRGBA':stat.rms,'maximumChannelDifference':max(x[1] for x in stat.extrema),'changedBounds':changed.getbbox(),'pixelIdentical':exact==count}
 heat=Image.merge('RGB',(changed,Image.new('L',a.size),changed))
 return report,heat

def rectangle(text):
 values=tuple(map(int,text.split(',')))
 if len(values)!=4:raise argparse.ArgumentTypeError('Use left,top,right,bottom')
 return values

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('reference',type=Path);p.add_argument('candidate',type=Path);p.add_argument('--reference-rect',type=rectangle);p.add_argument('--candidate-rect',type=rectangle);p.add_argument('--mask',type=Path);p.add_argument('--output',required=True,type=Path);args=p.parse_args()
 a=Image.open(args.reference);b=Image.open(args.candidate)
 if args.reference_rect:a=a.crop(args.reference_rect)
 if args.candidate_rect:b=b.crop(args.candidate_rect)
 report,heat=compare(a,b,Image.open(args.mask) if args.mask else None)
 report['reference']=str(args.reference);report['candidate']=str(args.candidate);report['referenceRect']=args.reference_rect;report['candidateRect']=args.candidate_rect;report['mask']=str(args.mask) if args.mask else None
 args.output.mkdir(parents=True,exist_ok=True);(args.output/'metrics.json').write_text(json.dumps(report,indent=2));heat.save(args.output/'difference.png')
 board=Image.new('RGBA',(a.width*2,a.height));board.paste(a,(0,0));board.paste(b,(a.width,0));board.save(args.output/'side-by-side.png');print(json.dumps(report,indent=2))
if __name__=='__main__':main()

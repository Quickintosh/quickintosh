"""Clean existing sidebar PNG alpha; retain their reviewed colors and symbols.

No pictograms or tile geometry are drawn. The silhouette is segmented from the
original image, isolated from atlas noise, feathered, padded and resampled.
Run only against original artwork (a manifest prevents accidental second passes).
"""
from pathlib import Path
import argparse,hashlib,json
import numpy as np
from PIL import Image
from scipy import ndimage as nd
NAMES='account wifi bluetooth network vpn general appearance wallpaper displays battery accessibility desktop menubar controlcenter widgets island spotlight capture compositor notifications sound focus activity lock privacy users passwords accounts keyboard mouse trackpad printers defaults login ai games about updates storage datetime language sharing backups shortcuts app-permissions auto-lock weather privacy-indicators'.split()

def normalize(image):
 rgba=np.array(image.convert('RGBA'));pad=max(4,round(max(image.size)*.025));rgba=np.pad(rgba,((pad,pad),(pad,pad),(0,0)))
 opaque=rgba[:,:,3]>192
 core=nd.binary_opening(opaque,iterations=max(1,round(max(image.size)/256)))
 labels,count=nd.label(core);sizes=np.bincount(labels.ravel());sizes[0]=0
 if not count or sizes.max()<image.width*image.height*.3:raise ValueError('No opaque sidebar tile was found')
 core=nd.binary_fill_holes(labels==sizes.argmax())
 ys,xs=np.where(core);bounds=(xs.min(),ys.min(),xs.max()+1,ys.max()+1)
 # Smooth existing coverage, rather than imposing a new rounded-rectangle mask.
 sigma=max(.6,max(bounds[2]-bounds[0],bounds[3]-bounds[1])/256*.65)
 alpha=nd.gaussian_filter(core.astype(float),sigma=sigma)
 alpha[alpha<1/255]=0
 # Extend nearest valid edge color only into the antialias band. This removes
 # cyan/black atlas contamination without modifying interior artwork colors.
 _,indices=nd.distance_transform_edt(~core,return_indices=True)
 rgb=rgba[:,:,:3];rgb[~core]=rgb[tuple(indices[:,~core])]
 rgba[:,:,:3]=rgb;rgba[:,:,3]=np.rint(alpha*255).astype(np.uint8)
 margin=max(3,round(sigma*4));x0,y0,x1,y1=bounds
 tile=Image.fromarray(rgba).crop((x0-margin,y0-margin,x1+margin,y1+margin))
 ratio=240/max(x1-x0,y1-y0);resized=tile.resize((round(tile.width*ratio),round(tile.height*ratio)),Image.Resampling.LANCZOS)
 result=Image.new('RGBA',(256,256));result.alpha_composite(resized,((256-resized.width)//2,(256-resized.height)//2))
 pixels=np.array(result);pixels[:,:,3][pixels[:,:,3]<4]=0;result=Image.fromarray(pixels)
 if result.getchannel('A').getextrema()[1]!=255:raise ValueError('Icon opacity lost')
 return result

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--assets',type=Path,required=True);parser.add_argument('--manifest',type=Path,required=True);args=parser.parse_args()
 if args.manifest.exists():raise SystemExit('Normalization already recorded; use original files before rerunning')
 report={}
 for name in NAMES:
  path=args.assets/(name+'.png');original=path.read_bytes()
  with Image.open(path) as image:clean=normalize(image);size=image.size
  clean.save(path,optimize=True);report[name]={'originalSize':size,'originalSha256':hashlib.sha256(original).hexdigest(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
 args.manifest.write_text(json.dumps({'size':256,'nominalTileEdge':240,'transparentInset':8,'method':'existing-alpha-component-and-feather','icons':report},indent=2)+'\n')
 print('Normalized',len(report),'existing sidebar icons without redrawing symbols')
if __name__=='__main__':main()

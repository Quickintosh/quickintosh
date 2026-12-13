#!/usr/bin/env python3
"""Prepare the share-card HTML; render with isolated Playwright at 1200 × 630."""
from pathlib import Path
import argparse
import base64
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--frame',required=True,type=Path,help='PNG extracted directly from a stabilized original recording')
parser.add_argument('--output',type=Path,default=Path('/tmp/quickintosh-social-preview.html'))
parser.add_argument('--version',choices=['v1','v2'],default='v1')
args=parser.parse_args()
if args.frame.suffix.lower()!='.png':parser.error('--frame must be an original PNG matrix')
root=Path(__file__).resolve().parents[2]
def asset(name):
 p=root/'website/assets'/name
 return 'data:image/'+('png' if name.endswith('.png') else 'webp')+';base64,'+base64.b64encode(p.read_bytes()).decode()
html='''<!doctype html><html><meta charset="utf-8"><style>
*{box-sizing:border-box}body{margin:0;width:1200px;height:630px;overflow:hidden;background:radial-gradient(ellipse at 95% 0%,#bce9dc,transparent 55%),linear-gradient(135deg,#f7faf9,#e3eeea);font-family:Arial,sans-serif;color:#142c2a}.heading{position:absolute;left:64px;top:42px;display:flex;align-items:center;gap:22px}.logo{width:100px;height:100px;object-fit:contain}h1{font-size:66px;letter-spacing:-3px;margin:0;font-weight:700}.tag{position:absolute;top:160px;left:69px;font-size:27px;letter-spacing:-.6px;color:#415c57}.domain{position:absolute;right:65px;top:85px;font-size:18px;color:#42665e}.screen{position:absolute;left:245px;top:210px;width:710px;border:1px solid #ffffffc9;border-radius:22px;box-shadow:0 22px 65px #0e443a35;overflow:hidden}.screen img{display:block;width:100%}</style><div class="heading"><img class="logo" src="LOGO"><h1>Quickintosh</h1></div><div class="domain">quickintosh.github.io</div><div class="tag">The BEST Linux desktop inspired by macOS.</div><div class="screen"><img src="DESKTOP"></div></html>'''
if args.version=='v1':html=html.replace('The BEST Linux desktop inspired by macOS.','The beauty of Tahoe. The freedom of Linux.')
frame='data:image/png;base64,'+base64.b64encode(args.frame.read_bytes()).decode()
out=args.output;out.write_text(html.replace('LOGO',asset('quickintosh.png')).replace('DESKTOP',frame))
print(out)

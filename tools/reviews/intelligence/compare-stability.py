"""Before and real compositor after; no UI redraw or synthetic glass."""
import sys,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root,out,before=map(Path,sys.argv[1:4]);fontpath=subprocess.check_output(['fc-match','-f','%{file}','sans'],text=True)
f=ImageFont.truetype(fontpath,17);small=ImageFont.truetype(fontpath,13)
canvas=Image.new('RGB',(910,320),'#17181c');d=ImageDraw.Draw(canvas)
d.text((20,18),'Antes · captura enviada',font=f,fill='white');d.text((470,18),'Depois · Hyprland isolado',font=f,fill='white')
a=Image.open(before).convert('RGB');canvas.paste(a,(20,55))
b=Image.open(root/'desktop-voice.png').convert('RGB');canvas.paste(b.crop((1548,42,1915,105)),(470,55))
b=Image.open(root/'desktop-limit.png').convert('RGB');canvas.paste(b.crop((1548,42,1915,225)),(470,120))
d.text((20,204),'Sem preenchimento azul-claro.',font=small,fill='#bec4d0')
d.text((20,230),'Margem transparente maior para o vidro.',font=small,fill='#bec4d0')
d.text((20,256),'Mover o mouse não fecha mais o popup.',font=small,fill='#bec4d0')
out.parent.mkdir(parents=True,exist_ok=True);canvas.save(out);print(out)

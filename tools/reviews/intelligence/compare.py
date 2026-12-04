"""Compose real Tahoe screenshots and captured Qt surfaces without redrawing UI."""
import sys,io,urllib.request
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
capture=Path(sys.argv[1]);output=Path(sys.argv[2])
font_path='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
try:font=ImageFont.truetype(font_path,17);small=ImageFont.truetype(font_path,13)
except OSError:
 import subprocess
 font_path=subprocess.check_output(['fc-match','-f','%{file}','sans'],text=True)
 font=ImageFont.truetype(font_path,17);small=ImageFont.truetype(font_path,13)
canvas=Image.new('RGB',(1120,590),'#17181c');draw=ImageDraw.Draw(canvas)
draw.text((24,20),'macOS Tahoe · referência real',font=font,fill='white')
draw.text((582,20),'Inteligence · captura Qt isolada',font=font,fill='white')
for i,(mode,filename,label) in enumerate([
 ('text','mcmw_siri_type_to_siri_interface-1.png','Digitação'),
 ('voice','mcmw_siri_talk_to_siri_interface.png','Voz')]):
 url='https://mcmw.abilitynet.org.uk/media/public/2025/11/'+filename
 reference=Image.open(io.BytesIO(urllib.request.urlopen(url,timeout=25).read())).convert('RGB')
 # Both surfaces remain at their original 344 × 40 pixel size.
 y=92+i*130
 draw.text((24,y-27),label,font=small,fill='#b9bec8')
 canvas.paste(reference.crop((177,31,556,116)),(24,y))
 new=Image.open(capture/f'assistant-{mode}.png').convert('RGBA')
 bg=Image.new('RGBA',(379,85),'#329dc9');bg.alpha_composite(new,(18,12));canvas.paste(bg.convert('RGB'),(582,y))
 draw.text((582,y+91),'344 × 40 px · sem seletor de modelo no painel',font=small,fill='#b9bec8')
draw.text((24,390),'Erro corrigido · limite de conta explícito',font=font,fill='white')
new=Image.open(capture/'assistant-limit.png').convert('RGBA');canvas.paste(new,(582,390),new)
draw.text((24,427),'A conta retornou usage_limit_reached.',font=small,fill='#b9bec8')
draw.text((24,451),'O teste de voz usa um peer WebRTC local e áudio artificial.',font=small,fill='#b9bec8')
draw.text((24,475),'Não representa uma conversa ChatGPT ao vivo.',font=small,fill='#b9bec8')
draw.text((24,548),'Referência: AbilityNet · How to use Siri in macOS 26 Tahoe',font=small,fill='#9198a5')
output.parent.mkdir(parents=True,exist_ok=True);canvas.save(output)
print(output)

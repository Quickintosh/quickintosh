"""Unmodified before image beside crops of real private Hyprland captures."""
import sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import subprocess
root=Path(sys.argv[1]);out=Path(sys.argv[2]);before=Image.open(sys.argv[3]).convert('RGB')
fontfile=subprocess.check_output(['fc-match','-f','%{file}','sans'],text=True)
font=ImageFont.truetype(fontfile,18);small=ImageFont.truetype(fontfile,13)
canvas=Image.new('RGB',(940,390),'#17181c');d=ImageDraw.Draw(canvas)
d.text((20,18),'Antes · captura enviada',font=font,fill='white');d.text((500,18),'Depois · Hyprland isolado + HyprGlass',font=font,fill='white')
canvas.paste(before,(20,58))
new=Image.open(root/'desktop-limit.png').convert('RGB');canvas.paste(new.crop((1536,40,1920,225)),(500,58))
d.text((500,260),'Popup fixo · sem janela na dock ou no Alt+Tab',font=small,fill='#bcc1cc')
d.text((500,285),'Vidro nativo · cartão e barra recortados separadamente',font=small,fill='#bcc1cc')
d.text((20,344),'Novo login necessário: o servidor recusou o token salvo e sua renovação.',font=small,fill='#bcc1cc')
out.parent.mkdir(parents=True,exist_ok=True);canvas.save(out);print(out)

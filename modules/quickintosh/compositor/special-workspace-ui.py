"""Backdrop source selector; status menus retain their opaque native material."""
from pathlib import Path
import sys,json
root=Path(sys.argv[1])
translations={
 'pt_BR':{'Glass background':'Fundo do vidro','Windows behind':'Janelas atrás','Desktop wallpaper':'Wallpaper da área de trabalho'},
 'es':{'Glass background':'Fondo del cristal','Windows behind':'Ventanas detrás','Desktop wallpaper':'Fondo de escritorio'},
}
for language,values in translations.items():
 p=root/'assets/i18n'/f'{language}.json'
 data=json.loads(p.read_text());data.update(values)
 p.chmod(p.stat().st_mode|0o200);p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')

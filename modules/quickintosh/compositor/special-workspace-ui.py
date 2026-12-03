"""Backdrop source selector; status menus retain their opaque native material."""
from pathlib import Path
import sys,json
root=Path(sys.argv[1])
def edit(name,old,new):
 p=root/name;s=p.read_text()
 if s.count(old)!=1:raise ValueError(f'{name}: expected one anchor {old[:60]}')
 p.chmod(p.stat().st_mode|0o200);p.write_text(s.replace(old,new,1))
# Status controls and application tray menus share the same host. Keep its
# opaque native menu material; restoring glass here also washes out tray menus.
for name in ['ui/settings/pages/AppearancePage.qml','ui/settings/pages/LegacyAppearancePage.qml']:
 edit(name,'import qs.services','import qs.services\nimport qs.settingsapp')
 edit(name,'    AppearanceControls{', '''    SettingsCard {
        SettingsRow {
            label:I18n.tr("Glass background")
            kind:"choice"
            choices:[I18n.tr("Windows behind"),I18n.tr("Desktop wallpaper")]
            selection:SettingsPreferences.inputOverrides['native-glass:windows:xray']===true ? 1:0
            onPicked:index=>SettingsPreferences.input('native-glass:windows:xray',index===1)
            separator:false
        }
    }
    AppearanceControls{''')
translations={
 'pt_BR':{'Glass background':'Fundo do vidro','Windows behind':'Janelas atrás','Desktop wallpaper':'Wallpaper da área de trabalho'},
 'es':{'Glass background':'Fondo del cristal','Windows behind':'Ventanas detrás','Desktop wallpaper':'Fondo de escritorio'},
}
for language,values in translations.items():
 p=root/'assets/i18n'/f'{language}.json'
 data=json.loads(p.read_text());data.update(values)
 p.chmod(p.stat().st_mode|0o200);p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')

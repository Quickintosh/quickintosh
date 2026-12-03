"""Backdrop source selector and glass for status controls, without changing menus."""
from pathlib import Path
import sys,json
root=Path(sys.argv[1])
def edit(name,old,new):
 p=root/name;s=p.read_text()
 if s.count(old)!=1:raise ValueError(f'{name}: expected one anchor {old[:60]}')
 p.chmod(p.stat().st_mode|0o200);p.write_text(s.replace(old,new,1))
# This host also displays Wi-Fi/Bluetooth controls. Application context menus
# remain neutral; status controls regain their original shared glass material.
edit('ui/topbar/statusarea/StatusSubMenuWindow.qml',"color: Theme.isLight ? '#fcfcfd':'#29292e'; border.width:1; border.color:Theme.isLight ? '#1a000000':'#21ffffff'",'color:SettingsPreferences.accessibility.reduceTransparency || !RenderingState.options.glassEnabled ? "#29292e":"#34ffffff";border.width:1;border.color:"#21ffffff"')
edit('ui/topbar/statusarea/StatusSubMenuWindow.qml','                WlrLayershell.namespace:     "quickshell:statusmenu"','                WlrLayershell.namespace:     "quickshell:statusmenu"\n                BackgroundEffect.blurRegion:Region{item:menuContainer}')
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

"""Final, shared Settings interaction controls. No compositor bindings are mutated to record keys."""
from pathlib import Path
import shutil
import sys
root=Path(sys.argv[1]);here=Path(__file__).parent
for name in ['ShortcutRecorder.qml','SettingsTip.qml','SettingsTime.qml']:
    shutil.copy2(here/name,root/'settingsapp'/name)
p=root/'settingsapp/qmldir';p.write_text(p.read_text()+'\nShortcutRecorder ShortcutRecorder.qml\nSettingsTip SettingsTip.qml\nSettingsTime SettingsTime.qml\n')
p=root/'settingsapp/SettingsRow.qml';s=p.read_text()
s=s.replace("root.kind==='field' ? 190:","['field','shortcut'].includes(root.kind) ? 190:")
s=s.replace("root.kind==='field' ? field:","root.kind==='shortcut' ? shortcut:root.kind==='field' ? field:")
s=s.replace("root.kind==='shortcut' ? shortcut:","root.kind==='time' ? time:root.kind==='shortcut' ? shortcut:")
s=s.replace(' Component{id:field;'," Component{id:time;SettingsTime{value:root.value;onEdited:time=>root.edited(time)}}\n Component{id:field;")
s=s.replace(' Component{id:field;'," Component{id:shortcut;ShortcutRecorder{value:root.value;onRecorded:chord=>root.edited(chord)}}\n Component{id:field;")
s=s.replace('anchors.leftMargin:-4;anchors.rightMargin:-4;anchors.topMargin:-2;anchors.bottomMargin:-2','anchors.leftMargin:-12;anchors.rightMargin:-12;anchors.topMargin:-4;anchors.bottomMargin:-4')
s=s.replace('id:rowMouse;anchors.fill:parent;', 'id:rowMouse;anchors.fill:parent;anchors.leftMargin:-12;anchors.rightMargin:-12;anchors.topMargin:-4;anchors.bottomMargin:-4;')
p.write_text(s)
p=root/'ui/topbar/menubar/activewindows/ActiveWindow.qml';s=p.read_text();anchor='    function formatName(winClass, winTitle) {';assert anchor in s
s=s.replace(anchor,anchor+'''
        const own = {'org.quickintosh.activitymonitor':'Activity Monitor','org.quickintosh.settings':'Settings','org.quickintosh.calculator':'Calculator','org.quickintosh.quicklook':'Quick Look','org.quickintosh.about':'About Quickintosh','org.quickintosh.finder':'Finder'}
        const id = String(winClass || '').toLowerCase()
        if (own[id]) return I18n.tr(own[id])
''',1);p.write_text(s)

p=root/'settingsapp/backend.py';s=p.read_text().replace("'/usr/share/X11/xkb/rules/evdev.xml'",repr(sys.argv[2]));p.write_text(s)

p=root/'settingsapp/SettingsContent.qml';s=p.read_text()
s=s.replace("row('From','field'", "row('From','time'").replace("row('To','field'", "row('To','time'")
p.write_text(s)
# Give Settings actual, process-owned actions through IPC instead of generic File/Edit placeholders.
base=root/'ui/topbar/menubar/globalmenu'
p=base/'data/SettingsMenus.qml';p.write_text('''pragma Singleton
import QtQuick
import Quickshell
import qs.services
QtObject {
 function item(label,action){return {label:I18n.tr(label),command:[Quickshell.env('QUICKINTOSH_QS') || 'qs','-p',Quickshell.shellPath('settings.qml'),'ipc','call','settingsWindow','menu',action]}}
 readonly property var menus:[
  {label:I18n.tr('File'),items:[item('Close Window','close')]},
  {label:I18n.tr('Edit'),items:[item('Search','search')]},
  {label:I18n.tr('View'),items:[item('Back','back'),item('Forward','forward')]},
  {label:I18n.tr('Window'),items:[item('Minimize','minimize')]}
 ]
}
''')
p=base/'data/qmldir';p.write_text(p.read_text()+'\nsingleton SettingsMenus SettingsMenus.qml\n')
p=base/'GlobalMenuService.qml';s=p.read_text().replace('        if (!id) return "fallback"','        if (/^org\\.quickintosh\\.settings$/i.test(id)) return "settings"\n        if (!id) return "fallback"').replace('        case "calculator":','        case "settings": return SettingsMenus.menus\n        case "calculator":');p.write_text(s)
# Appearance tiles must never try to load file:/// or the previous still image for a video wallpaper.
p=root/'ui/settings/pages/AppearanceControls.qml';s=p.read_text()
s=s.replace("source:QuickLookState.urlFor(ShellConfig.options.wallpaper.path)","source:!wallpaperPreviewPath ? '':WallpaperSettings.isVideo(wallpaperPreviewPath) ? (WallpaperLibrary.thumbnails[wallpaperPreviewPath] || ''):QuickLookState.urlFor(wallpaperPreviewPath)")
s=s.replace("  id:tile", "  id:tile\n  readonly property string wallpaperPreviewPath:WallpaperSettings.previewPath('',mode==='light' ? 'desktopLight':mode==='dark' ? 'desktopDark':'desktop')\n  onWallpaperPreviewPathChanged:if(WallpaperSettings.isVideo(wallpaperPreviewPath))WallpaperLibrary.request(wallpaperPreviewPath)\n  Component.onCompleted:if(!icon && WallpaperSettings.isVideo(wallpaperPreviewPath))WallpaperLibrary.request(wallpaperPreviewPath)")
p.write_text(s)
# New interaction strings follow the selected locale.
import json
for locale,words in {'pt_BR':{'Press a shortcut…':'Pressione um atalho…'},'es':{'Press a shortcut…':'Pulsa un atajo…'}}.items():
    p=root/'assets/i18n'/f'{locale}.json';catalog=json.loads(p.read_text());catalog.update(words);p.write_text(json.dumps(catalog,ensure_ascii=False,indent=1)+'\n')
# The application-name menu must also work for our own windows.
p=root/'ui/topbar/menubar/activewindows/ActiveWindow.qml';s=p.read_text()
s=s.replace("enabled:GlobalMenuService.category==='filemanager'", "enabled:['filemanager','settings','calculator'].includes(GlobalMenuService.category) || String(currentAppId).toLowerCase()==='org.quickintosh.activitymonitor'")
s=s.replace('appMenu.items=FinderMenus.applicationMenu;', '''appMenu.items=GlobalMenuService.category==='filemanager' ? FinderMenus.applicationMenu:GlobalMenuService.category==='settings' ? [SettingsMenus.item('About Quickintosh','about'),{separator:true},SettingsMenus.item('Close Window','close')]:GlobalMenuService.category==='calculator' ? [CalculatorMenus.item('Close Window','close')]:NativeAppMenus.menus.flatMap(menu=>menu.submenu || menu.items || []).filter(item=>item.label===I18n.tr('Close Window'));''')
p.write_text(s)
shutil.copy2(here/'SettingsAppPicker.qml',root/'settingsapp/SettingsAppPicker.qml')
p=root/'settingsapp/qmldir';p.write_text(p.read_text()+'\nSettingsAppPicker SettingsAppPicker.qml\n')
p=root/'settingsapp/SettingsRow.qml';s=p.read_text().replace("root.kind==='time' ? time:","root.kind==='apps' ? apps:root.kind==='color' ? color:root.kind==='time' ? time:")
s=s.replace(' Component{id:field;'," Component{id:apps;SettingsAppPicker{value:root.value;onEdited:value=>root.edited(value)}}\n Component{id:color;ColorSetting{label:root.label;compact:true;value:root.value;onPicked:value=>root.edited(String(value))}}\n Component{id:field;");p.write_text(s)
p=root/'settingsapp/SettingsContent.qml';s=p.read_text().replace("row('When Using Apps','field'", "row('When Using Apps','apps'").replace("row('Custom Color','field'", "row('Custom Color','color'")
p.write_text(s)
for locale,words in {'pt_BR':{'Choose Apps…':'Escolher aplicativos…'},'es':{'Choose Apps…':'Elegir aplicaciones…'}}.items():
    p=root/'assets/i18n'/f'{locale}.json';catalog=json.loads(p.read_text());catalog.update(words);p.write_text(json.dumps(catalog,ensure_ascii=False,indent=1)+'\n')

p=root/'components/ColorSetting.qml';s=p.read_text().replace(" property string label:"," property bool compact:false\n property string label:",1).replace("Text{Layout.fillWidth:true;text:root.label;", "Text{visible:!root.compact;Layout.fillWidth:true;text:root.label;",1);p.write_text(s)

for key, pt, es in [
    ('Swap','Trocar','Intercambiar'), ('Already used by','Já usado por','Ya usado por'),
    ('Reactivation required','Reativação necessária','Reactivación necesaria'),
    ('Waiting for call','Aguardando chamada','Esperando llamada'),
    ('Device unavailable','Dispositivo indisponível','Dispositivo no disponible'),
    ('System Default','Padrão do sistema','Predeterminado del sistema'),
    ('Advanced','Avançado','Avanzado'),
]:
    for locale, translation in [('pt_BR',pt), ('es',es)]:
        p=root/'assets/i18n'/f'{locale}.json'
        catalog=json.loads(p.read_text())
        catalog[key]=translation
        p.write_text(json.dumps(catalog,ensure_ascii=False,indent=1)+'\n')

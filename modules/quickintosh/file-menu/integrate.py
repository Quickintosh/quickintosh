from pathlib import Path
import sys

root=Path(sys.argv[1])
here=Path(__file__).parent

def edit(name,before,after):
    p=root/name
    s=p.read_text()
    assert s.count(before)==1,(name,before)
    p.write_text(s.replace(before,after))

edit('ui/settings/pages/GeneralPage.qml','{ id: "fr",   label: I18n.tr("Français") },','{ id: "pt_BR", label: "Português (Brasil)" },')
edit('settingsapp/SettingsContent.qml',".indexOf(ShellConfig.options.general.language),'language'",".indexOf(ShellConfig.options.general.language==='fr' ? 'en':ShellConfig.options.general.language),'language'")
edit('shell.qml','function wallpaper(): void',r'''function applyBackground(target:string,encoded:string):void {
            const path=decodeURIComponent(encoded)
            if(!path.startsWith("/") || !["wallpaper","lockscreen"].includes(target))return
            WallpaperSettings.apply("",target,{path:path,video:WallpaperSettings.isVideo(path)})
        }
        function wallpaper(): void''')
edit('ui/desktop/DesktopLayer.qml','DesktopFiles.fileMenu(DesktopFiles.selection.length)','DesktopFiles.fileMenu(menu.target)')
name='services/DesktopFiles.qml'
s=(root/name).read_text()
edit(name,s[s.index('    function fileMenu(count)'):s.index('    function handle(action, target)')],
     (here/'actions.qml.inc').read_text().replace('@ACTIONS@',sys.argv[2]))
edit(name,'function handle(action, target) {','''function handle(action, target) {
        if(action.startsWith("file:")){runQuick(action,target.path);return}
        if(action==="chooser"){QuickLookState.send({action:"chooseApp",path:target.path});return}
        if(action==="preview"){QuickLookState.show([target.path],0,"desktop");return}''')

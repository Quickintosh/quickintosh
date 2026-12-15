"""Compiled Dock preview live icons, private compositor at fractional scales."""
from pathlib import Path
import inspect,shlex
import test_shell_locale_menus_ui as base
base.__dict__['shlex']=shlex
base.QML='''import QtQuick
import QtQuick.Window
import Quickshell
import Quickshell.Io
import qs.services
import qs.settingsapp as Settings
ShellRoot{
 FloatingWindow{id:host;visible:true;title:'Dock Preview QA';implicitWidth:800;implicitHeight:200;color:'#202124'
  Settings.DockSettingsPreview{id:preview;width:760;anchors.centerIn:parent}
 }
 IpcHandler{target:'localeMenus'
  function theme(mode:string):void{ShellConfig.options.appearance.mode=mode}
  function state():string{
   function icons(item){
    let found=[]
    if(item.objectName.startsWith('dock-preview-icon-'))found.push(item)
    for(const child of item.children)found=found.concat(icons(child))
    return found
   }
   const images=icons(preview)
   return JSON.stringify({ready:I18n.ready && images.length===4 && images.every(img=>img.status===Image.Ready),
      mode:Theme.mode,styled:images.filter(img=>img.layer.enabled).length,
      width:preview.width,height:preview.height,dpr:host.screen.devicePixelRatio,
      mipmap:images.every(img=>img.mipmap),smooth:images.every(img=>img.smooth),edge:preview.edge})
  }
 }
}'''
src=inspect.getsource(base.main);a=src.index("    wait(lambda s:s['ready']);");b=src.index('    os.killpg(proc.pid',a)
src=src[:a]+'''    state=wait(lambda s:s['ready']);assert state['mipmap'] and state['smooth'],state
    assert state['edge']>0,state
    for mode,styled in [('light',0),('dark',4),('light',0)]:
     ipc('theme',mode)
     wait(lambda s:s['ready'] and s['mode']==mode and s['styled']==styled)
     subprocess.run(['grim',str(a.output/f'dock-preview-{mode}-{scale}.png')],env=e,check=True,timeout=8)
    subprocess.run(['grim',str(a.output/f'dock-preview-{scale}.png')],env=e,check=True,timeout=8)
    report.append(dict(scale=scale,**state))
''' +src[b:]
src=src.replace('PASS languages, all Finder/terminal menus, label fit, captured-window dispatch and localized Help URLs at scales','PASS compiled dock preview live icons at scales')
exec(compile(src,__file__,'exec'),base.__dict__)
if __name__=='__main__':base.main()

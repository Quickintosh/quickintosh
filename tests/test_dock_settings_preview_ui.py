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
import qs.tahoedock
ShellRoot{
 FloatingWindow{id:host;visible:true;title:'Dock Preview QA';implicitWidth:800;implicitHeight:200;color:'#202124'
  Settings.DockSettingsPreview{id:preview;width:350;anchors.verticalCenter:parent.verticalCenter;anchors.horizontalCenter:parent.horizontalCenter;anchors.horizontalCenterOffset:155}
  Row{id:dock;anchors.verticalCenter:preview.verticalCenter;anchors.horizontalCenter:parent.horizontalCenter;anchors.horizontalCenterOffset:-145
   Repeater{model:4
    DockTile{
     required property int index
     iconSize:Math.round(preview.edge)
     entry:({kind:'app',key:['launchpad','org.gnome.nautilus','kitty','settings-app'][index],running:index===1 || index===3,
       icon:[LayeredIcons.resolve('file://'+Quickshell.shellDir+'/assets/pngs/launchpad.png','launchpad'),
             DockIcons.byName('system-file-manager'),DockIcons.byName('kitty'),LayeredIcons.resolve('','preferences-system',true)][index]})
    }
   }
  }
 }
 IpcHandler{target:'localeMenus'
  function theme(mode:string,style:string):void{ShellConfig.options.appearance.mode=mode;WidgetState.widgetStyle=style}
  function state():string{
   function icons(item){
    let found=[]
    if(item.objectName.startsWith('dock-preview-icon-'))found.push(item)
    for(const child of item.children)found=found.concat(icons(child))
    return found
   }
   const images=icons(preview)
   const actual=[]
   function collect(item){
    if(item.candidate!==undefined && item.visible)actual.push(String(item.source))
    for(const child of item.children)collect(child)
   }
   collect(dock)
   const paths=images.map(img=>String(img.source))
   return JSON.stringify({ready:I18n.ready && images.length===4 && images.every(img=>img.status===Image.Ready),
      mode:Theme.mode,appearance:LayeredIcons.appearance,paths,actual,pending:LayeredIcons.pending,
      unfiltered:images.every(img=>!img.layer.enabled),
      width:preview.width,height:preview.height,dpr:host.screen.devicePixelRatio,
      mipmap:images.every(img=>img.mipmap),smooth:images.every(img=>img.smooth),edge:preview.edge})
  }
 }
}'''
src=inspect.getsource(base.main);a=src.index("    wait(lambda s:s['ready']);");b=src.index('    os.killpg(proc.pid',a)
src=src[:a]+'''    state=wait(lambda s:s['ready']);assert state['mipmap'] and state['smooth'],state
    assert state['edge']>0,state
    snapshots={}
    for mode,style in [('light','auto'),('dark','auto'),('dark','clear'),('dark','tinted'),('light','auto')]:
     ipc('theme',mode,style)
     appearance=mode if style=='auto' else style
     # Let the deferred material requests enter the worker queue.
     time.sleep(.12)
     current=wait(lambda s:s['ready'] and s['mode']==mode and s['appearance']==appearance and not s['pending']
                  and s['paths']==s['actual'] and all(path.endswith('.png') for path in s['paths']))
     assert current['unfiltered'],current
     if appearance in snapshots:assert snapshots[appearance]==current['paths']
     snapshots[appearance]=current['paths']
     time.sleep(.15)
     subprocess.run(['grim',str(a.output/f'dock-preview-{appearance}-{scale}.png')],env=e,check=True,timeout=8)
    assert all(len(set(paths))==4 for paths in zip(*snapshots.values())),snapshots
    subprocess.run(['grim',str(a.output/f'dock-preview-{scale}.png')],env=e,check=True,timeout=8)
    report.append(dict(scale=scale,**state))
''' +src[b:]
src=src.replace('PASS languages, all Finder/terminal menus, label fit, captured-window dispatch and localized Help URLs at scales','PASS compiled dock preview live icons at scales')
exec(compile(src,__file__,'exec'),base.__dict__)
if __name__=='__main__':base.main()

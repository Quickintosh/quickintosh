"""Compiled Dock preview raster quality, private compositor at fractional scales."""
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
  function state():string{const img=preview.children[0];return JSON.stringify({ready:I18n.ready && img.status===Image.Ready,width:preview.width,height:preview.height,textureWidth:img.layer.textureSize.width,textureHeight:img.layer.textureSize.height,dpr:host.screen.devicePixelRatio,layer:img.layer.enabled,mipmap:img.mipmap,smooth:img.smooth})}
 }
}'''
src=inspect.getsource(base.main);a=src.index("    wait(lambda s:s['ready']);");b=src.index('    os.killpg(proc.pid',a)
src=src[:a]+'''    state=wait(lambda s:s['ready']);assert state['layer'] and state['mipmap'] and state['smooth'],state
    assert state['textureWidth']>=state['width']*scale*2-1,state
    subprocess.run(['grim',str(a.output/f'dock-preview-{scale}.png')],env=e,check=True,timeout=8)
    report.append(dict(scale=scale,**state))
''' +src[b:]
src=src.replace('PASS languages, all Finder/terminal menus, label fit, captured-window dispatch and localized Help URLs at scales','PASS compiled dock preview native raster and supersampling at scales')
exec(compile(src,__file__,'exec'),base.__dict__)
if __name__=='__main__':base.main()

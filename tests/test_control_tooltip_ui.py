"""Focused native Popup.Item QA; private compositor, source symlink overlay only."""
from pathlib import Path
import inspect, shlex
import test_shell_locale_menus_ui as base
base.__dict__['shlex'] = shlex
base.QML = '''import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Window
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
ShellRoot {
 id:qa
 property bool wanted:false
 property var events:[]
 property string label:'Open KDE Connect'
 FloatingWindow {
  id:host; visible:true; title:'Tooltip Private QA'; implicitWidth:480; implicitHeight:300; color:'#202126'
  Row { x:20; y:220; spacing:22
   Image { width:22; height:22; source:Quickshell.shellDir+'/assets/control-gallery/timer.png'; sourceSize:Qt.size(22*Screen.devicePixelRatio,22*Screen.devicePixelRatio);smooth:true }
   Image { width:22; height:22; source:Quickshell.shellDir+'/assets/control-gallery/stopwatch.png'; sourceSize:Qt.size(22*Screen.devicePixelRatio,22*Screen.devicePixelRatio);smooth:true }
  }
  TextInput { id:input; objectName:'focus-sentinel'; x:20;y:20;width:200;height:30;text:'Focus sentinel';color:'white';focus:true }
  Rectangle {id:target;x:210;y:100;width:60;height:40;color:'#44464d'
   MouseArea {id:mouse;anchors.fill:parent;hoverEnabled:true
    ControlTooltip {id:tip;onVisibleChanged:qa.events=qa.events.concat([{time:Date.now(),visible:visible,hover:mouse.containsMouse}]);requested:qa.wanted && mouse.containsMouse;text:I18n.tr(qa.label)}
   }
  }
 }
 TestCase {id:pointer;when:false;name:'TooltipPointer'}
 IpcHandler {target:'localeMenus'
  function language(code:string):void{ShellConfig.options.general.language=code}
  function prepare(label:string,edge:string):void{qa.wanted=false;qa.events=[];qa.label=label;target.x=edge==='left' ? 0:edge==='right' ? host.width-target.width:210;target.y=edge==='bottom' ? host.height-target.height:100;input.forceActiveFocus();pointer.mouseMove(host.contentItem,host.width/2,60)}
  function hover():void{qa.wanted=true;pointer.mouseMove(mouse,mouse.width/2,mouse.height/2)}
  function hide():void{qa.wanted=false}
  function state():string{const p=tip.contentItem.mapToItem(host.contentItem,0,0);return JSON.stringify({hover:mouse.containsMouse,events:qa.events,ready:I18n.ready,lang:I18n.lang,visible:tip.visible,opened:tip.opened,requested:tip.requested,text:tip.text,popupType:tip.popupType,itemType:Popup.Item,focus:host.contentItem.Window.window.activeFocusItem?.objectName || '',inputFocus:input.activeFocus,pointerX:tip.contentItem.children[0].pointerX,pointerWidth:tip.contentItem.children[0].width,anchorX:target.x+target.width/2,x:p.x,y:p.y,width:tip.width,height:tip.height,hostWidth:host.width,hostHeight:host.height})}
 }
}'''
source = inspect.getsource(base.main)
source = source.replace("  (app/'ReviewSettings.qml').write_text", "  (app/'ControlTooltip.qml').write_text(((a.source/'ui/topbar/statusarea/controlcenter/ControlTooltip.qml') if os.environ.get('QI_TOOLTIP_COMPILED') else (Path(__file__).resolve().parents[1]/'shell/src/ui/topbar/statusarea/controlcenter/ControlTooltip.qml')).read_text())\n  (app/'ReviewSettings.qml').write_text", 1)
source = source.replace("ReviewSettings ReviewSettings.qml\\n", "ReviewSettings ReviewSettings.qml\\nControlTooltip ControlTooltip.qml\\n")
source = source.replace("  for key in ['DISPLAY'", "  e['GIO_USE_VFS']='local';e['GIO_USE_VOLUME_MONITOR']='unix';e['QT_NO_XDG_DESKTOP_PORTAL']='1'\n  for key in ['DISPLAY'",1)
source=source.replace('Locale Tool QA)$','Locale Tool QA|Tooltip Private QA)$')
a = source.index("    wait(lambda s:s['ready']);")
b = source.index('    os.killpg(proc.pid', a)
source = source[:a] + '''    wait(lambda s:s['ready'])
    labels={lang:json.loads((Path(__file__).resolve().parents[1]/f'shell/src/assets/i18n/{lang}.json').read_text()) for lang in ['en','pt_BR','es']}
    for lang in (['pt_BR'] if os.environ.get('QI_TOOLTIP_SMOKE') else ['en','pt_BR','es']):
     ipc('language',lang);wait(lambda s:s['lang']==lang)
     for label in ['Open KDE Connect','Capture Region','Capture Monitor']:
      for edge in (['center','right','bottom'] if os.environ.get('QI_TOOLTIP_SMOKE') else ['center','left','right','bottom']):
       ipc('prepare',label,edge);wait(lambda s:not s['visible']);time.sleep(.1)
       ipc('hover');start=time.monotonic();early=json.loads(ipc('state'));time.sleep(.28);early2=json.loads(ipc('state'))
       assert not early['visible'] and not early2['visible'],(early,early2)
       if edge=='bottom':
        samples=[]
        for i in range(15):samples.append(json.loads(ipc('state')));time.sleep(.05)
        (a.output/f'bottom-{lang}-{label.replace(" ","-")}-{scale}.json').write_text(json.dumps(samples,indent=1))
        subprocess.run(['grim',str(a.output/f'bottom-{lang}-{label.replace(" ","-")}-{scale}.png')],env=e,check=True,stderr=subprocess.DEVNULL,timeout=8)
        ipc('hide');wait(lambda s:not s['visible']);report.append(dict(edge=edge,scale=scale,lang=lang,samples=samples));continue
       state=wait(lambda s:s['opened']);elapsed=time.monotonic()-start
       assert .38<elapsed<1.2,elapsed
       assert state['requested'] and state['popupType']==state['itemType'],state
       expectedPointer=max(14,min(state['pointerWidth']-14,state['anchorX']-state['x']-6))
       actualPointer=max(14,min(state['pointerWidth']-14,state['pointerX']))
       assert abs(actualPointer-expectedPointer)<1,state
       assert state['inputFocus'] and state['focus']=='focus-sentinel',state
       expected=labels[lang][label];assert state['text']==expected,(expected,state)
       # Includes the padded tooltip contour, not merely its label.
       assert state['x']>=0 and state['y']>=0 and state['x']+state['width']<=state['hostWidth']+.5 and state['y']+state['height']<=state['hostHeight']+.5,state
       subprocess.run(['grim',str(a.output/f'{lang}-{label.replace(" ","-")}-{edge}-{scale}.png')],env=e,check=True,stderr=subprocess.DEVNULL,timeout=8)
       ipc('hide');closed=wait(lambda s:not s['visible']);assert closed['inputFocus'],closed
       report.append(dict(state,scale=scale,edge=edge,elapsed=elapsed))
    # Leaving before the delay must cancel the pending open.
    ipc('prepare','Capture Region','center');ipc('hover');time.sleep(.15);ipc('hide');time.sleep(.5);assert not json.loads(ipc('state'))['visible']
''' + source[b:]
source = source.replace("print('PASS languages, all Finder/terminal menus, label fit, captured-window dispatch and localized Help URLs at scales',a.scales)", "print('Completed tooltip QA at scales',a.scales)")
source=source.replace("   print('Completed tooltip QA at scales',a.scales)", "   failures=[r for r in report if r.get('edge')=='bottom' and not all(s['opened'] and s['requested'] for s in r['samples'][-3:])]\n   assert not failures, 'Bottom-edge hover lost to clamped popup; see result.json and bottom-*.json'\n   print('PASS tooltip QA at scales',a.scales)")
exec(source, base.__dict__)
if __name__ == '__main__': base.main()

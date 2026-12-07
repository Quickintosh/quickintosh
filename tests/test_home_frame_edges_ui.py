"""Actual Home toolbar/card containment and soft catalog clipping, with weather data."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time
from PIL import Image


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['environment','source','output']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);e=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(e['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp')
 with tempfile.TemporaryDirectory(prefix='qi-home-frames-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item,target_is_directory=item.is_dir())
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.rosa.services
import qs.rosa.overlays
ShellRoot {
 TestCase{id:pointer;when:false;name:'HomeFramePointer'}
 PanelWindow{anchors{left:true;right:true;top:true;bottom:true}WlrLayershell.layer:WlrLayer.Background;color:'#203c49';mask:Region{}
 exclusionMode:ExclusionMode.Ignore}
 IslandDashboard{id:panel;output:Quickshell.screens[0];visible:true;expanded:true;entered:true}
 Component.onCompleted:{IslandConfig.setStyle('shelfLowBatteryBlack',false);IslandConfig.setStyle('shelfWidth',1140);['media','calendar','weather','none'].forEach((key,i)=>IslandConfig.setStyle('shelfSlot'+(i+1),key));panel.selectPage(0)}
 function named(item,name){if(!item || item.visible===false)return null;if(item.objectName===name)return item;for(const child of item.children || []){const hit=named(child,name);if(hit)return hit}return null}
 function assets(item){let result=[];if(!item || !item.visible)return result;if(item.asset!==undefined)result.push(item.asset);for(const child of item.children || [])result=result.concat(assets(child));return result}
 function bounds(item,root){const p=item.mapToItem(root,0,0);return {x:p.x,y:p.y,width:item.width,height:item.height}}
 function badText(root){const result=[];function visit(item){if(!item || !item.visible)return;if(item.text!==undefined && String(item.text) && item.font!==undefined){const b=bounds(item,root);if(b.x<-.5 || b.y<-.5 || b.x+b.width>root.width+.5 || b.y+b.height>root.height+.5)result.push(Object.assign({text:String(item.text)},b))}for(const child of item.children || [])visit(child)}visit(root);return result}
 IpcHandler{target:'homeFrameQA'
  function state():string{const editor=named(panel.contentItem,'shelf-home-editor'),home=named(editor,'shelf-home'),options=named(editor,'home-options'),weather=named(home,'shelf-weather'),catalog=named(editor,'home-catalog-scroll');return JSON.stringify({ready:ShelfState.ready,editing:ShelfState.editing,options:options ? Object.assign(bounds(options,editor),{color:String(options.color),border:options.border.width}):null,weather:weather ? Object.assign(bounds(weather,editor),{embedded:weather.embedded,border:weather.border.width,available:WeatherState.available,assets:assets(weather)}):null,slots:[0,1,2].map(i=>{const slot=named(home,'home-slot-'+i),loader=named(slot,'home-widget-content');return slot && loader?.item ? {width:slot.width,height:slot.height,content:bounds(loader,slot),bad:badText(loader.item)}:null}),catalog:catalog ? {enabled:catalog.layer.enabled,width:catalog.width,height:catalog.height,contentWidth:catalog.contentWidth,x:catalog.contentX}:null})}
  function configure(editing:bool,cards:bool,narrow:bool,available:bool):void{IslandConfig.setStyle('shelfWidth',narrow ? 850:1140);IslandConfig.setStyle('shelfWidgetCards',cards);ShelfState.editing=editing;WeatherState.available=available;WeatherState.tempC=22;WeatherState.description='Partly cloudy';WeatherState.weatherCode=2;WeatherState.forecast=available ? [{tempMin:18,tempMax:25}]:[];WeatherState.hourly=available ? [0,1,2,3].map(i=>({time:'2026-12-07T'+String(14+i).padStart(2,'0')+':00',code:i ? 0:2,temp:22+i})):[]}
  function hover(mode:string):void{const button=named(panel.contentItem,'home-options');if(mode==='hover')pointer.mouseMove(button,button.width/2,button.height/2);else if(mode==='press')pointer.mousePress(button,button.width/2,button.height/2,Qt.LeftButton);else if(mode==='release')pointer.mouseRelease(button,button.width/2,button.height/2,Qt.LeftButton);else if(mode==='focus')button.forceActiveFocus(Qt.TabFocusReason);else pointer.mouseMove(panel.contentItem,1,1)}
  function menuClose():void{named(panel.contentItem,'shelf-home-editor').contextMenu.close()}
  function catalogMiddle():void{const v=named(panel.contentItem,'home-catalog-scroll');v.contentX=(v.contentWidth-v.width)/2}
  function catalogPixels(path:string,soft:bool):void{const v=named(panel.contentItem,'home-catalog-scroll');v.layer.enabled=soft;Qt.callLater(()=>v.parent.grabToImage(result=>result.saveToFile(path)))}
 }
}''')
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent');e.pop('DISPLAY',None)
  logpath=a.output/'qml.log';records=[]
  with logpath.open('w') as log:app=subprocess.Popen([e['QUICKINTOSH_TEST_QS'],'--no-duplicate','-p',tmp],env=e,stdout=log,stderr=log)
  try:
   def ipc(*values):return subprocess.check_output([e['QUICKINTOSH_TEST_QS'],'-p',tmp,'ipc','call','homeFrameQA',*values],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(predicate):
    end=time.monotonic()+20;last={}
    while time.monotonic()<end:
     assert app.poll() is None,logpath.read_text()[-4000:]
     try:
      last=json.loads(ipc('state'))
      if predicate(last):return last
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(last)
   wait(lambda s:s.get('ready') and s.get('weather') and all(s.get('slots',[])))
   for editing in [False,True]:
    for cards in [False,True]:
     for narrow in [False,True]:
      for available in [False,True]:
       ipc('configure',*[str(v).lower() for v in [editing,cards,narrow,available]]);time.sleep(.6);state=json.loads(ipc('state'));label='-'.join(str(v).lower() for v in [editing,cards,narrow,available]);records.append(dict(name=label,**state))
       assert all(not slot['bad'] for slot in state['slots']),state
       if available:assert state['weather']['assets'] and 'document' not in state['weather']['assets'],state
       if editing:
        assert state['weather']['embedded'] and state['weather']['border']==0,state
        for slot in state['slots']:
         c=slot['content'];assert c['x']>=12 and c['y']>=28 and c['x']+c['width']<=slot['width']-12+.1 and c['y']+c['height']<=slot['height']-12+.1,state
       else:
        assert state['options']['y']+state['options']['height']<=state['weather']['y']+.1,state
       subprocess.run(['grim',str(a.output/(label+'.png'))],env=e,check=True,timeout=10)
   ipc('configure','false','false','false','true');time.sleep(.6)
   for mode in ['idle','hover','focus','press']:
    ipc('hover',mode);time.sleep(.1);state=json.loads(ipc('state'));assert state['options']['color']=='#00000000' and state['options']['border']==0,state
   ipc('hover','release');ipc('menuClose');ipc('configure','true','false','true','true');time.sleep(.5);ipc('catalogMiddle');time.sleep(.2)
   for soft in [False,True]:ipc('catalogPixels',str(a.output/('catalog-soft.png' if soft else 'catalog-hard.png')),str(soft).lower());time.sleep(.2)
   geometry=json.loads(ipc('state'))['catalog'];crop=(0,0,round(geometry['width']),round(geometry['height']));hard=Image.open(a.output/'catalog-hard.png').convert('RGBA').crop(crop);soft=Image.open(a.output/'catalog-soft.png').convert('RGBA').crop(crop);hard.save(a.output/'catalog-hard-crop.png');soft.save(a.output/'catalog-soft-crop.png');assert hard.size==soft.size
   assert max(soft.getpixel((x,y))[3] for x in [0,soft.width-1] for y in range(soft.height))<=3
   spill=sum(1 for x in [*range(1,24),*range(soft.width-24,soft.width-1)] for y in range(soft.height) if hard.getpixel((x,y))[3]==0 and soft.getpixel((x,y))[3]>3);assert spill>5,spill
   errors=[abs(soft.getpixel((x,y))[c]-hard.getpixel((x,y))[c]) for x in range(28,soft.width-28) for y in range(soft.height) for c in range(4)];assert sum(errors)/len(errors)<2,sum(errors)/len(errors)
   (a.output/'geometry.json').write_text(json.dumps(dict(states=records,blurSpillPixels=spill),indent=2)+'\n')
   for term in ['ReferenceError','TypeError','Binding loop','Failed to load configuration','Failed to link shader','Failed to build graphics pipeline']:assert term not in logpath.read_text(),logpath.read_text()[-4000:]
   print('PASS actual Home 16 populated/empty/card/edit/width states: top toolbar, content containment, transparent options states, soft catalog blur/alpha edges with unchanged center')
  finally:
   if app.poll() is None:app.terminate();app.wait(timeout=5)
if __name__=='__main__':main()

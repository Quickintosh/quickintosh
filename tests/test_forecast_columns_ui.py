"""Measure seven-day distribution and content alignment in compiled forecast UI."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time
from PIL import Image

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['source','environment','output']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=True);e=dict(os.environ,**json.loads(a.environment.read_text()));assert e['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-')
 with tempfile.TemporaryDirectory(prefix='qi-forecast-columns-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item)
  (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import "island-shelf" as Shelf
ShellRoot {
 PanelWindow {id:window;implicitWidth:570;implicitHeight:420;color:'#101b21'
  Shelf.ShelfForecast {id:forecast;anchors.fill:parent;anchors.margins:22}
 }
 Component.onCompleted:{WeatherState.available=true;WeatherState.weatherCode=61;WeatherState.forecast=[0,1,2,3,4,5,6].map(i=>({date:'2026-12-'+String(i+7).padStart(2,'0'),code:i<2 ? 61:95,tempMax:26+i,tempMin:18+i}))}
 function find(item,name){if(item.objectName===name)return item;for(const c of item.children || []){const hit=find(c,name);if(hit)return hit}return null}
 function cells(item){let found=[];if(item.modelData!==undefined){const b=item.mapToItem(forecast,0,0);found.push({x:b.x,y:b.y,w:item.width,h:item.height,children:item.children.filter(c=>c.text!==undefined || c.asset!==undefined).map(c=>({text:c.text,asset:c.asset,x:c.x,w:c.width}))})}for(const c of item.children || [])found=found.concat(cells(c));return found}
 IpcHandler{target:'forecastColumnsQA'
  function state():string{const row=find(forecast,'forecast-week-row');return JSON.stringify({width:forecast.width,row:row ? {x:row.x,w:row.width}:null,cells:cells(forecast)})}
  function size(w:int):void{window.implicitWidth=w}
  function capture(path:string):void{forecast.grabToImage(r=>r.saveToFile(path))}
 }
}''')
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent');e.pop('DISPLAY',None);qs=e['QUICKINTOSH_TEST_QS'];records=[]
  with (out/'qml.log').open('w') as log:app=subprocess.Popen([qs,'-p',tmp],env=e,stdout=log,stderr=log)
  try:
   def ipc(*args):return subprocess.check_output([qs,'-p',tmp,'ipc','call','forecastColumnsQA',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(width):
    end=time.monotonic()+20;state={}
    while time.monotonic()<end:
     assert app.poll() is None,(out/'qml.log').read_text()[-3000:]
     try:
      state=json.loads(ipc('state'))
      if len(state['cells'])==7 and abs(state['width']-width)<1:return state
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(state)
   wait(526)
   for width in [570,360,820]:
    ipc('size',str(width));s=wait(width-44);time.sleep(.25);s=json.loads(ipc('state'));cells=s['cells'];expected=(s['width']-36)/7
    assert abs(s['row']['w']-s['width'])<1,s
    assert abs(cells[0]['x'])<=1 and abs(cells[-1]['x']+cells[-1]['w']-s['width'])<=1,s
    for i,c in enumerate(cells):
     assert abs(c['w']-expected)<=1,(expected,c)
     if i:assert abs(c['x']-(cells[i-1]['x']+cells[i-1]['w'])-6)<=1,s
     assert len(c['children'])==4,c
     for child in c['children']:assert abs(child['x']+child['w']/2-c['w']/2)<=1 and child['x']>=-1 and child['x']+child['w']<=c['w']+1,(c,child)
    path=out/('forecast-'+str(width)+'.png');ipc('capture',str(path));end=time.monotonic()+5
    while time.monotonic()<end:
     try:im=Image.open(path);im.load();break
     except OSError:time.sleep(.05)
    else:raise AssertionError(path)
    records.append(s)
   (out/'result.json').write_text(json.dumps(records,indent=2));log=(out/'qml.log').read_text();assert not any(x in log for x in ['TypeError','ReferenceError','Binding loop','Cannot assign']),log[-3000:];print('PASS compiled forecast: seven equal full-width columns, 6px gaps, centred day/PNG/temperatures at 360/570/820px')
  finally:app.terminate();app.wait(timeout=5)

if __name__=='__main__':main()

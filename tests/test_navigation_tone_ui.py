"""Verify shared navigation tones and the rendered Lyrics PNG in Command Center."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time
from PIL import Image

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--environment',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 e=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(e['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp');e.pop('DISPLAY',None)
 with tempfile.TemporaryDirectory(prefix='qi-nav-tones-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item,target_is_directory=item.is_dir())
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import qs.rosa.services
import qs.rosa.overlays
ShellRoot{
 TestCase{id:pointer;when:false;name:'NavigationPointer'}
 IslandDashboard{id:panel;output:Quickshell.screens[0];visible:true;expanded:true;entered:true}
 function find(item,test){if(!item)return null;if(test(item))return item;for(const child of item.children || []){const found=find(child,test);if(found)return found}return null}
 function named(name){return find(panel.contentItem,item=>item.objectName===name)}
 IpcHandler{target:'navQA'
  function state():string{const buttons=['home','tray','widgets'].map(key=>named('navigation-'+key));if(buttons.some(b=>!b))return '{}';return JSON.stringify({page:panel.page,buttons:buttons.map(b=>({key:b.objectName,selected:b.selected,color:[b.foreground.r,b.foreground.g,b.foreground.b],width:b.width,height:b.height,x:b.mapToItem(panel.contentItem,0,0).x,y:b.mapToItem(panel.contentItem,0,0).y}))})}
  function interaction(mode:string):void{const button=named('navigation-widgets');if(mode==='hover')pointer.mouseMove(button,button.width/2,button.height/2);else if(mode==='press')pointer.mousePress(button,button.width/2,button.height/2,Qt.LeftButton);else if(mode==='release')pointer.mouseRelease(button,button.width/2,button.height/2,Qt.LeftButton)}
  function selectedImage(index:int,path:string):void{const button=named(['navigation-home','navigation-tray','navigation-widgets'][index]);pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton);pointer.mouseMove(panel.contentItem,1,1);button.grabToImage(result=>result.saveToFile(path))}
  function filterLyrics():bool{const library=find(panel.contentItem,item=>item.visibleWidgets!==undefined && item.homeKeys!==undefined);if(!library)return false;library.search='Lyrics';return true}
  function glyph():string{const icon=find(panel.contentItem,item=>item.basename==='lyrics' && item.visible);if(!icon)return '{}';const art=find(icon,item=>item.objectName==='generated-icon-image'),point=icon.mapToItem(panel.contentItem,0,0);return JSON.stringify({asset:icon.asset,source:String(art.source),ready:art.status===Image.Ready,x:point.x,y:point.y,width:icon.width,height:icon.height})}
 }
}''')
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_DATA_HOME=tmp+'/data',XDG_STATE_HOME=tmp+'/state',XDG_CACHE_HOME=tmp+'/cache',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent')
  with (a.output/'qml.log').open('w') as f:app=subprocess.Popen([e['QUICKINTOSH_TEST_QS'],'--no-duplicate','-p',tmp],env=e,stdout=f,stderr=f)
  try:
   def ipc(*args):return subprocess.check_output([e['QUICKINTOSH_TEST_QS'],'-p',tmp,'ipc','call','navQA',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   end=time.monotonic()+20
   while True:
    assert app.poll() is None,(a.output/'qml.log').read_text()
    try:
     state=json.loads(ipc('state'))
     if state:break
    except (ValueError,subprocess.SubprocessError):pass
    assert time.monotonic()<end;time.sleep(.1)
   records={};time.sleep(.8)
   for mode in ['idle','hover','press','release']:
    if mode!='idle':ipc('interaction',mode)
    time.sleep(.25);state=json.loads(ipc('state'));records[mode]=state
    for button in state['buttons']:
     expected=[245,245,247] if button['selected'] else [161,161,166]
     assert all(abs(v*255-w)<1 for v,w in zip(button['color'],expected)),(mode,button)
     assert button['width']==34 and button['height']==32,button
    path=a.output/(mode+'.png');subprocess.run(['grim',str(path)],env=e,check=True,timeout=10)
    layers=json.loads(subprocess.check_output(['hyprctl','layers','-j'],env=e,text=True));layer=next(v for monitor in layers.values() for entries in monitor['levels'].values() for v in entries if v.get('namespace')=='quickintosh-island-dashboard');buttons=state['buttons'];x=round(layer['x']+buttons[0]['x']-6);y=round(layer['y']+buttons[0]['y']-4);Image.open(path).crop((x,y,x+126,y+40)).save(a.output/('navigation-'+mode+'.png'))
   assert records['release']['page']==8,records
   luminance=[]
   for index in range(3):
    image_path=a.output/('selected-'+str(index)+'.png');ipc('selectedImage',str(index),str(image_path))
    end=time.monotonic()+5
    while not image_path.exists():assert time.monotonic()<end;time.sleep(.05)
    image=Image.open(image_path).convert('RGBA');image=Image.alpha_composite(Image.new('RGBA',image.size,(27,27,32,255)),image).convert('RGB')
    background=sum(image.getpixel((2,image.height//2)))/3
    levels=[sum(image.getpixel((x,y)))/3-background for y in range(image.height//2-9,image.height//2+9) for x in range(image.width//2-9,image.width//2+9)]
    levels=[value for value in levels if value>8];assert levels,index
    luminance.append(sum(levels)/len(levels))
   baseline=sum(luminance[:2])/2
   assert abs(luminance[2]-baseline)/baseline<.16,luminance
   (a.output/'selected-luminance.json').write_text(json.dumps(luminance))
   # Return to Widgets before verifying its Lyrics asset.
   ipc('interaction','press');ipc('interaction','release')
   end=time.monotonic()+10
   while ipc('filterLyrics').strip()!='true':assert time.monotonic()<end;time.sleep(.1)
   while True:
    glyph=json.loads(ipc('glyph'))
    if glyph.get('ready'):break
    assert time.monotonic()<end;time.sleep(.1)
   assert glyph['asset']=='lyrics' and glyph['source'].endswith('/icons/review/lyrics.png'),glyph
   subprocess.run(['grim',str(a.output/'lyrics.png')],env=e,check=True,timeout=10)
   (a.output/'states.json').write_text(json.dumps({'navigation':records,'lyrics':glyph},indent=2)+'\n')
   print('PASS shared neutral navigation states, actual Widgets activation and decoded uppercase L PNG in Lyrics tile')
  finally:
   if app.poll() is None:app.terminate();app.wait(timeout=5)
if __name__=='__main__':main()

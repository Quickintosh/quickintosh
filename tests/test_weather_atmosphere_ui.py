"""Compiled Noctalia weather backgrounds: raster, lifecycle and static fallback."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time
from PIL import Image,ImageChops


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['source','environment','output']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--overlay-atmosphere',type=Path)
 a=p.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=True);env=dict(os.environ,**json.loads(a.environment.read_text()));assert env['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-')
 with tempfile.TemporaryDirectory(prefix='qi-weather-atmosphere-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml' and (not a.overlay_atmosphere or item.name!='ui'):(root/item.name).symlink_to(item)
  if a.overlay_atmosphere:
   for relative,exclude in [('ui','widgets'),('ui/widgets','types'),('ui/widgets/types','WeatherAtmosphere.qml')]:
    target=root/relative;target.mkdir()
    for item in (a.source/relative).iterdir():
     if item.name!=exclude:(target/item.name).symlink_to(item)
   (root/'ui/widgets/types/WeatherAtmosphere.qml').write_text(a.overlay_atmosphere.read_text())
  (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import "island-shelf" as Shelf
ShellRoot{
 PanelWindow{id:win;anchors{top:true;left:true}implicitWidth:520;implicitHeight:300;color:'#101014'
  Shelf.ShelfWeather{id:weather;anchors.centerIn:parent;width:360;height:200}
 }
 function named(item,name){if(item.objectName===name)return item;for(const child of item.children || []){const hit=named(child,name);if(hit)return hit}return null}
 function captions(item){let colors=[];if(item.font?.pixelSize===10 && item.text!==undefined && item.visible)colors.push(String(item.color));for(const child of item.children || [])colors=colors.concat(captions(child));return colors}
 function atmosphere(){return named(weather,'weather-atmosphere')}
 Component.onCompleted:{RenderingState.options.ambientAnimations=true;SettingsPreferences.accessibility.reduceMotion=false}
 IpcHandler{target:'weatherAtmosphereQA'
  function state():string{const a=atmosphere(),s=named(a,'weather-atmosphere-shader');return JSON.stringify({kind:WeatherState.kind,day:WeatherState.isDay,animating:a.animating,presented:a.presented,time:a.shaderTime,status:s?.status,shader:s?.fragmentShader,shaderWidth:s?.width,shaderHeight:s?.height,shaderLog:s?.log,flow:({travel:named(a,'weather-rain-backdrop')?.travel,tileHeight:named(a,'weather-rain-backdrop')?.tileHeight}),captions:captions(weather),sky:String(a.skyTop),width:weather.width,height:weather.height})}
  function configure(code:int,day:bool):void{WeatherState.available=true;WeatherState.weatherCode=code;WeatherState.isDay=day;WeatherState.tempC=20;WeatherState.description='Clima de teste';WeatherState.forecast=[{tempMin:18,tempMax:26}];WeatherState.hourly=[0,1,2,3].map(i=>({time:'2026-12-07T'+String(14+i).padStart(2,'0')+':00',code:code,temp:20+i,isDay:day}));RenderingState.options.ambientAnimations=true;SettingsPreferences.accessibility.reduceMotion=false}
  function capture(path:string,background:bool):void{const a=atmosphere();(background ? (a.shaderKind==='rain' && a.rainSourceItem ? named(a,'weather-sky-background'):a):weather).grabToImage(result=>result.saveToFile(path))}
  function frame(value:string):void{atmosphere().speed=0;atmosphere().shaderTime=Number(value)}
  function animate():void{atmosphere().speed=1}
  function hide(value:bool):void{weather.visible=!value}
  function hideWindow(value:bool):void{win.visible=!value}
  function reduce(value:bool):void{SettingsPreferences.accessibility.reduceMotion=value}
  function effect(value:bool):void{atmosphere().active=value}
  function failShader(value:bool):void{atmosphere().shaderOverride=value ? 'file:///tmp/qi-missing-weather-shader.frag.qsb':''}
 }}''')
  env.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent');env.pop('DISPLAY',None)
  qs=env['QUICKINTOSH_TEST_QS'];app=None;records=[]
  try:
   with (out/'qml.log').open('w') as log:app=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log)
   def ipc(*args):return subprocess.check_output([qs,'-p',tmp,'ipc','call','weatherAtmosphereQA',*args],env=env,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(predicate):
    end=time.monotonic()+20;state={}
    while time.monotonic()<end:
     assert app.poll() is None,(out/'qml.log').read_text()[-4000:]
     try:
      state=json.loads(ipc('state'))
      if predicate(state):return state
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(state)
   def capture(name,background=False):
    path=out/(name+'.png');path.unlink(missing_ok=True);ipc('capture',str(path),str(background).lower())
    end=time.monotonic()+5
    while time.monotonic()<end:
     try:return Image.open(path).convert('RGBA')
     except (OSError,ValueError):time.sleep(.05)
    raise AssertionError('Incomplete capture: '+name)
   def luminance(color):
    values=[v/255 for v in color[:3]];linear=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in values];return sum(a*b for a,b in zip(linear,[.2126,.7152,.0722]))
   wait(lambda s:s['width']==360)
   for name,code,day in [('sun',0,True),('night',0,False),('cloud',3,True),('partly',2,True),('fog',45,True),('drizzle',51,True),('rain',61,True),('snow',73,True),('storm',95,False)]:
    ipc('configure',str(code),str(day).lower());state=wait(lambda s:s['animating'] and s.get('status') in [0,1]);time.sleep(.3);image=capture(name);background=capture(name+'-background',True)
    assert image.size==(360,200) and image.getpixel((0,0))[3]<10,(name,image.getpixel((0,0)))
    assert background.getpixel((180,100))[3]>=253,(name,background.getpixel((180,100)))
    assert state['captions'] and all(color=='#edf2fa' for color in state['captions']),state
    textLum=luminance((237,242,250));contrast=min((textLum+.05)/(luminance(background.getpixel((x,y)))+.05) for box in [(14,140,140,154),(280,74,346,86)] for x in range(box[0],box[2],2) for y in range(box[1],box[3],2))
    assert contrast>=4.5,(name,contrast)
    records.append(dict(name=name,captionContrast=contrast,**state))
   assert records[0]['sky']!=records[1]['sky']
   ipc('configure','51','true');wait(lambda s:s['animating']);firstFlow=json.loads(ipc('state'))['flow']['travel'];early=capture('v4-rain-background-early',True);textEarly=capture('v4-text-early');time.sleep(.7);late=capture('v4-rain-background-late',True);textLate=capture('v4-text-late');lastFlow=json.loads(ipc('state'))['flow']['travel']
   motion=ImageChops.difference(early,late).convert('RGB')
   assert motion.getbbox() and lastFlow>firstFlow,'Existing water droplets must descend while the sky stays unchanged'
   assert ImageChops.difference(textEarly,textLate).convert('RGB').getbbox(),'Literal v4 must refract the actual weather content'
   captionPixels=[(a,b) for a,b in zip(textEarly.getdata(),textLate.getdata()) if min(a[:3])>220]
   assert len(captionPixels)>100 and sum(min(b[:3])>210 for a,b in captionPixels)/len(captionPixels)<.98,'Literal v4 must include refraction of weather text'
   flow=json.loads(ipc('state'))['flow'];crop=(flow['tileHeight']-200)/2
   ipc('frame',str((crop-.01)/1.2));beforeWrap=capture('water-wrap-before',True)
   ipc('frame',str((crop+.01)/1.2));afterWrap=capture('water-wrap-after',True)
   seam=ImageChops.difference(beforeWrap,afterWrap).convert('RGB')
   assert sum(sum(pixel) for pixel in seam.getdata())/(360*200*3)<.5,'Droplet artwork must loop without a visible seam'
   ipc('animate');wait(lambda s:s['animating'])
   ipc('failShader','true');wait(lambda s:not s['animating']);fallback=capture('v4-rain-content-fallback');ipc('effect','false');plain=capture('v4-rain-content-disabled')
   assert sum(max(p[:3])>180 for p in fallback.getdata())>300,'Shader failure must preserve weather captions'
   assert sum(max(p[:3])>180 for p in plain.getdata())>300,'Disabling the shader must preserve weather captions'
   ipc('failShader','false');ipc('effect','true');wait(lambda s:s['animating'])
   ipc('configure','3','true');wait(lambda s:s['animating']);early=capture('motion-early',True);time.sleep(.5);late=capture('motion-late',True);assert ImageChops.difference(early,late).convert('RGB').getbbox(),'cloud shader did not animate'
   for method in ['hide','hideWindow','reduce','effect']:
    # effect(false) disables, the other switches disable at true.
    off='false' if method=='effect' else 'true';on='true' if method=='effect' else 'false'
    ipc(method,off);first=wait(lambda s:not s['animating']);time.sleep(.2);second=json.loads(ipc('state'));assert second['time']==first['time'],(method,first,second)
    ipc(method,on);wait(lambda s:s['animating']);resumeEarly=capture('resume-'+method+'-early',True);time.sleep(.25);resumeLate=capture('resume-'+method+'-late',True);assert ImageChops.difference(resumeEarly,resumeLate).convert('RGB').getbbox(),('shader did not resume',method)
   ipc('failShader','true');failed=wait(lambda s:not s['animating']);fallback=capture('shader-fallback',True);assert fallback.getpixel((180,100))[3]>=253
   ipc('failShader','false');wait(lambda s:s['animating'])
   log=(out/'qml.log').read_text()
   for term in ['TypeError','ReferenceError','Binding loop','Failed to load configuration','Cannot assign','Cannot use same item on different windows']:assert term not in log,log[-6000:]
   (out/'result.json').write_text(json.dumps(dict(cases=records,fallback=failed),indent=2));print('PASS nine real compiled weather conditions, literal v4 content refraction and moving cloud pixels, hidden/window/reduced-motion/effects suspension, rounded corners and missing-shader fallback')
  finally:
   if app and app.poll() is None:app.terminate();app.wait(timeout=5)

if __name__=='__main__':main()

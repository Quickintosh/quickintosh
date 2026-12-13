"""Real weather components rendered with private fixture services, no host changes."""
from pathlib import Path
import os,subprocess,json,time,shutil
r=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);source=Path(os.environ['QUICKINTOSH_REVIEW_SOURCE']).parent;root=r/'weather-review';root.mkdir()
for child in source.iterdir():
 if child.name!='shell.qml':(root/child.name).symlink_to(child)
(root/'services').unlink();(root/'services').mkdir()
(root/'services/qmldir').write_text('module qs.services\nsingleton WeatherState WeatherState.qml\nsingleton I18n I18n.qml\nsingleton ShelfState ShelfState.qml\nsingleton RenderingState RenderingState.qml\n')
(root/'services/ShelfState.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property bool editing:false}')
(root/'services/RenderingState.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property bool ambientAnimations:true;property bool effectsEnabled:true;property bool glassEnabled:true;property bool animationsEnabled:true}')
(root/'services/I18n.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property string lang:"en";function tr(value){return value}}')
(root/'services/WeatherState.qml').write_text('''pragma Singleton
import QtQuick
QtObject{property bool available:true;property string kind:'sun';property int weatherCode:0;property bool isDay:true;property string city:'Test City';property real tempC:22;property string description:'Clear';property var forecast:[{tempMax:24,tempMin:18,date:'2026-12-12'}];property var hourly:[{time:'2026-12-12T13:00',temp:22,code:0,isDay:true}];function _iconFor(code){return 'sun'}function _kindFor(code,day){return 'sun'}}''')
(root/'rosa').unlink();(root/'rosa/services').mkdir(parents=True)
(root/'rosa/services/qmldir').write_text('module qs.rosa.services\nsingleton IslandConfig IslandConfig.qml\n')
(root/'rosa/services/IslandConfig.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property string background:"atmosphere";function s(key){return key==="dashboardWeatherBackground"?background:false}}')
(root/'island-shelf').unlink();shutil.copytree(source/'island-shelf',root/'island-shelf')
for entry in (root/'island-shelf').rglob('*'):
 if entry.is_file() and not entry.is_symlink():entry.chmod(0o644)
# Only these production components are needed; no unrelated service graph is loaded.
(root/'island-shelf/qmldir').write_text('ShelfWeather ShelfWeather.qml\nShelfWeatherIcon ShelfWeatherIcon.qml\nsingleton ShelfStyle ShelfStyle.qml\nShelfIcon ShelfIcon.qml\n')
# ShelfStyle only supplies typography/spacing in this component.
(root/'island-shelf/ShelfStyle.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property string textFamily:"sans-serif";property string displayFamily:"sans-serif"}')
(root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.rosa.services
import "island-shelf"
import "ui/widgets/types"
FloatingWindow{id:window;visible:true;implicitWidth:800;implicitHeight:380;color:'#b52462'
 Item{id:scene;anchors.fill:parent
 Rectangle{id:island;anchors.fill:parent;anchors.margins:20;color:'#070709';radius:30}
 Rectangle{id:islandBackdrop;visible:false;x:20;y:20;width:760;height:340;color:'#070709';radius:30}
 ShelfWeather{id:inside;x:40;y:40;width:330;height:230;backdropSource:islandBackdrop}
 Rectangle{x:410;y:40;width:330;height:230;radius:22;color:'#29484f'}
 WeatherWidget{id:desktop;x:410;y:40;width:330;height:230;size:'m';widgetData:({});look:({light:false})}
 IpcHandler{target:'weatherReview';function setMode(glass:bool):void{IslandConfig.background=glass?'glass':'atmosphere';desktop.widgetData=glass?({}):({weatherBackground:'atmosphere'})}}
 function find(item,name){if(item.objectName===name)return item;for(const child of item.children || []){const result=find(child,name);if(result)return result}return null}
 Timer{interval:1400;running:true;property int stage:0;repeat:true;onTriggered:{
  const a=scene.find(desktop,'weather-atmosphere'),b=scene.find(inside,'weather-atmosphere');
  if(!a || !b)throw Error('Weather components missing');
  if(stage===0){if(a.visible || !b.visible)throw Error('Incorrect weather defaults');scene.grabToImage(result=>{result.saveToFile('''+json.dumps(str(r/'weather-defaults.png'))+''');desktop.widgetData=({weatherBackground:'atmosphere'});IslandConfig.background='glass';stage=1});stage=-1}
  else if(stage===1){if(!a.visible || b.visible || !inside.backdropSource)throw Error('Weather style switch failed');scene.grabToImage(result=>{result.saveToFile('''+json.dumps(str(r/'weather-switched.png'))+''');console.log('PASS weather defaults and switched styles; island samples local source');Qt.quit()});stop()}
 }}
}}''')
e=dict(os.environ);wrapper=(Path(e['QUICKINTOSH_REVIEW_PACKAGE'])/'bin/quickintosh').read_text();import re
for key in ['QML_IMPORT_PATH','QT_PLUGIN_PATH']:
 match=re.search(r'^\s*export '+key+r'="([^"]+)"',wrapper,re.M)
 if match:e[key]=match[1].replace('${'+key+':-}',e.get(key,''))
log=r/'weather-review.log';p=subprocess.run([e['QUICKINTOSH_TEST_QS'],'-p',str(root/'shell.qml'),'--no-duplicate'],env=e,stdout=log.open('w'),stderr=subprocess.STDOUT,timeout=15)
print(log.read_text());assert p.returncode==0 and 'PASS weather' in log.read_text()

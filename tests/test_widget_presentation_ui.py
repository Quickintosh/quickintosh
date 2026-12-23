"""Exercise gallery header dragging, add actions, catalog and gutters offscreen."""
from pathlib import Path
import os,re,subprocess,tempfile,shutil,unittest
SOURCE=os.environ.get('QUICKINTOSH_TEST_SHELL_SOURCE')
RUNNER=os.environ.get('QUICKINTOSH_TEST_QMLTESTRUNNER') or shutil.which('qmltestrunner')
@unittest.skipUnless(SOURCE and RUNNER,'Compiled shell and qmltestrunner required')
class WidgetPresentation(unittest.TestCase):
 def test_gallery_interactions(self):
  source=Path(SOURCE)
  with tempfile.TemporaryDirectory(prefix='qi-widget-ui-') as directory:
   p=Path(directory);(p/'runtime').mkdir(mode=0o700)
   def put(name,text):
    f=p/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(text)
   put('Quickshell/qmldir','module Quickshell\nSingleton 1.0 Singleton.qml\nsingleton QsWindow 1.0 QsWindow.qml\nsingleton Quickshell 1.0 Quickshell.qml\n')
   put('Quickshell/QsWindow.qml','pragma Singleton\nimport QtQuick\nQtObject{property var window:({screen:{devicePixelRatio:1}})}')
   put('Quickshell/Singleton.qml','import QtQuick\nQtObject{property string reloadableId}')
   put('Quickshell/Quickshell.qml','pragma Singleton\nimport QtQuick\nQtObject{property string shellDir:'+repr(str(source))+'}')
   put('Quickshell/Wayland/qmldir','module Quickshell.Wayland\n')
   put('qs/qmldir','module qs\nControllerScope 1.0 ControllerScope.qml\n')
   put('qs/ControllerScope.qml','import QtQuick\nItem{property Item scope;property bool active;property string area;property int priority;signal dismissed()}')
   put('qs/services/qmldir','module qs.services\nsingleton WidgetState 1.0 WidgetState.qml\nsingleton WidgetRegistry 1.0 WidgetRegistry.qml\nsingleton Theme 1.0 Theme.qml\nsingleton I18n 1.0 I18n.qml\nsingleton ShellMotion 1.0 ShellMotion.qml\nsingleton SettingsPreferences 1.0 SettingsPreferences.qml\n')
   put('qs/services/WidgetRegistry.qml',(source/'services/WidgetRegistry.qml').read_text())
   put('qs/services/SettingsPreferences.qml','pragma Singleton\nimport QtQuick\nQtObject{property var accessibility:({reduceMotion:false})}')
   put('qs/services/I18n.qml','pragma Singleton\nimport QtQuick\nQtObject{function tr(s){return s}}')
   put('qs/services/ShellMotion.qml','pragma Singleton\nimport QtQuick\nQtObject{function duration(ms){return 0} function effects(ms){return 0} function fade(){return 0} function spatial(){return 0} property var spatialCurve:[0,0,1,1,1,1]}')
   put('qs/services/Theme.qml','pragma Singleton\nimport QtQuick\nQtObject{function popup(c){return c} property color accent:"blue";property bool isLight:false;property color textPrimary:"white";property color textSecondary:"gray";function ink(item,secondary){return "white"} function themed(item){return false}}')
   state=(source/'services/WidgetState.qml').read_text()
   limits=state[state.index('    function area('):state.index('    readonly property int desktopOffsetX')]+state[state.index('    function resizeLimits('):state.index('    function sizeOf(')]
   put('qs/services/WidgetPlacement.js',(source/'services/WidgetPlacement.js').read_text())
   put('qs/services/WidgetState.qml','''pragma Singleton
import QtQuick
import qs.services
import "WidgetPlacement.js" as Placement
QtObject{
 id:root
 property int areaWidth:1366
 property int placementStep:16
 property int areaHeight:900
 property var desktop:[]
 property bool allowCtrlFreePlacement:true
 function collides(){return false}
 '''+limits+'''
 property int widgetLeft:7
 property string resizingId:''
 property var saved:[]
 function resizeWidgetTo(id,w,h,free,x,y){saved=[x,y,w,h]}
 property string galleryZone:'notifCenter';property string editingId:'';property bool typing:false;property string galleryTheme:'auto';property var galleryDrag:null
 property real desktopOffsetX:0;property real desktopOffsetY:0;property var added:[];property real cell:153;property real gap:14;property var notifCenter:[];property string widgetStyle:'color';property string widgetMaterial:'solid';property color effectiveWidgetTint:'blue'
 function sizeOf(size){if(typeof size==='object')return sizeOf(size.size);if(size==='wide')return {w:487,h:153};return size==='m' ? {w:320,h:153}:size==='l' ? {w:320,h:320}:{w:153,h:153}}
 function hasWidget(){return false}
 function matchWidget(){return null}
 function closeGallery(){galleryZone=''}
 function addWidget(zone,type,size,variant,theme){added=added.concat([{type:type}])}
 function addWidgetAt(){ }
}''')
   put('qs/components/qmldir','module qs.components\nPresence 1.0 Presence.qml\nTahoeField 1.0 TahoeField.qml\nTahoeCombo 1.0 TahoeCombo.qml\nTahoeButton 1.0 TahoeButton.qml\n')
   put('qs/components/Presence.qml','import QtQuick\nQtObject{property bool wanted:false;property bool present:wanted;property int exitDuration:0}')
   for name,base in [('TahoeField','TextField'),('TahoeCombo','ComboBox'),('TahoeButton','Button')]:put('qs/components/'+name+'.qml','import QtQuick.Controls\n'+base+'{}')
   put('qs/components/glass/qmldir','module qs.components.glass\nBoxGlass 1.0 BoxGlass.qml\nGlassBackdrop 1.0 GlassBackdrop.qml\n')
   put('qs/components/glass/BoxGlass.qml','import QtQuick\nRectangle{property bool trackingPaused:false;property color light;property real rimStrength;property var backdrop}')
   put('qs/components/glass/GlassBackdrop.qml','import QtQuick\nItem{property string element}')
   put('qs/components/TahoeButton.qml',(source/'components/TahoeButton.qml').read_text())
   put('GalleryAddBadge.qml',(source/'components/GalleryAddBadge.qml').read_text())
   put('GallerySearchField.qml','import QtQuick.Controls\nTextField{}')
   put('GalleryPngIcon.qml','import QtQuick\nItem{width:size;height:size;property int size;property string iconName;property bool colored;property color foreground}')
   put('GalleryScrollBar.qml',(source/'components/GalleryScrollBar.qml').read_text())
   put('WidgetView.qml','import QtQuick\nItem{property bool previewInView:true;property var widgetData;implicitWidth:320;implicitHeight:153;width:320;height:153}')
   put('Quickshell/Hyprland/qmldir','module Quickshell.Hyprland\nsingleton Hyprland 1.0 Hyprland.qml')
   put('Quickshell/Hyprland/Hyprland.qml','pragma Singleton\nimport QtQuick\nQtObject{property var activeToplevel:null}')
   put('WidgetResizeHandles.qml',(source/'ui/widgets/WidgetResizeHandles.qml').read_text())
   put('WidgetColorSurface.qml',(source/'ui/widgets/WidgetColorSurface.qml').read_text())
   put('CFClippingRect.qml','import QtQuick\nRectangle{}')
   put('RasterWidgetView.qml',(source/'ui/widgets/WidgetView.qml').read_text())
   for name in ('WidgetAppearance.qml','WidgetContent.qml'):put(name,(source/'ui/widgets'/name).read_text())
   put('WidgetPalette.qml','import QtQuick\nQtObject{property string theme;property bool fixedGlass;property color background:"#222222";property color rim:"#555555"}')
   put('types/ClockWidget.qml','import QtQuick\nItem{property string size;property var widgetData;property var look;property string variant}')
   def block(text,start):
    begin=text.index('{',start);depth=0
    for i in range(begin,len(text)):
     if text[i]=='{':depth+=1
     elif text[i]=='}':
      depth-=1
      if depth==0:return text[start:i+1]
    raise AssertionError('Unbalanced fixture source')
   notification=(source/'ui/topbar/statusarea/notifcenter/NotifCenter.qml').read_text()
   scrollbar=block(notification,notification.index('ScrollBar.vertical:ScrollBar{'))
   flow=block(notification,notification.rindex('Item {',0,notification.index('id: _widgetFlow'))).lstrip()
   edit_end=notification.index('id: _editLabel');edit_start=notification.rfind('                                EditPillGlass {',0,edit_end)
   edit=block(notification,edit_start).replace('EditPillGlass {','EditPillGlass {objectName:"test-edit-widgets-button";',1).replace('backdrop: notificationBackdrop','backdrop: null')
   put('EditPillGlass.qml',(source/'components/glass/EditPillGlass.qml').read_text())
   put('EditWidgetsButton.qml','import QtQuick\nimport qs.services\n'+edit)
   put('NotificationGrid.js',(source/'ui/topbar/statusarea/notifcenter/NotificationGrid.js').read_text())
   put('NotificationFixture.qml','import "NotificationGrid.js" as GridSlots\nimport QtQuick\nimport QtQuick.Controls\nimport QtQuick.Layouts\nimport qs.services\nItem{id:panel;width:344;height:450\nFlickable{id:notificationScroll;readonly property real cardWidth:width;objectName:"test-notification-scroll";anchors.fill:parent;anchors.rightMargin:16;contentWidth:width;contentHeight:_col.implicitHeight;clip:true;'+scrollbar+'\nColumnLayout{id:_col;width:parent.width;'+flow.replace('id: _widgetFlow','id: _widgetFlow;objectName:"test-notification-flow"')+'} }}')
   gallery=(source/'ui/widgets/WidgetGallery.qml').read_text().replace('import qs.startup as Startup','').replace('Binding on visible { when: Startup.Gate.pending; value: false }','').replace('import Quickshell.Wayland','').replace('Scope {','Item {',1).replace('sourceComponent:PanelWindow{','sourceComponent:Item{',1)
   gallery=gallery.replace("id:win;visible:","id:win;objectName:'test-gallery-window';width:1366;height:900;readonly property Item contentItem:win;property var screen:({name:'test',height:900,width:1366});visible:",1)
   gallery=re.sub(r'   anchors\{left:true;right:true;top:true;bottom:true\}\n','',gallery)
   gallery=gallery.replace("color:'transparent';exclusiveZone:-1",'')
   gallery='\n'.join(line for line in gallery.splitlines() if not line.strip().startswith(('WlrLayershell.','mask:Region{')))
   gallery=gallery.replace('id:panel',"id:panel;objectName:'test-gallery-panel'",1)
   put('WidgetGallery.qml',gallery)
   put('tst_widgets.qml','''import QtQuick
import QtQuick.Controls
import QtTest
import qs.services
Item{width:1366;height:900
 property string capturePath:CAPTURE_PATH
 WidgetGallery{id:gallery}
 NotificationFixture{id:notifications;visible:false}
 EditWidgetsButton{id:editWidgets;visible:false}
 RasterWidgetView{id:raster;visible:false;widgetData:({id:'preview',type:'clock',size:'m',theme:'color'})}
 Item {
  id:stage;anchors.fill:parent;z:500;visible:false
  Item {
   id:slot
   property var spec:({id:"sample",type:"calendar",size:"m"})
   property real resizeX:0;property real resizeY:0
   property real resizeWidth:0;property real resizeHeight:0;property bool resizing:false
   x:resizing ? resizeX:220;y:resizing ? resizeY:170
   width:resizing ? resizeWidth:320;height:resizing ? resizeHeight:180
   WidgetResizeHandles{id:edges;slot:parent;stage:parent.parent;anchors.fill:parent;visible:true}
  }
 }
 TestCase{name:'WidgetPresentation';when:windowShown
 function test_resize_edges(){
  stage.visible=true
  for(const d of ['n','s','e','w','ne','nw','se','sw']){
   const grip=findChild(edges,'widget-edge-'+d)
   verify(grip!==null)
   const point=grip.mapToItem(stage,grip.width/2,grip.height/2)
   mousePress(stage,point.x,point.y)
   verify(slot.resizing,d)
   mouseMove(stage,point.x+21,point.y+15,20)
   mouseRelease(stage,point.x+21,point.y+15)
   compare(WidgetState.saved,[d.includes('w')?241:220,d.includes('n')?185:170,
       d.includes('w')?299:d.includes('e')?341:320,d.includes('n')?165:d.includes('s')?195:180],d)
   verify(!slot.resizing)
  }
  stage.visible=false
 }
 function test_resize_clamps_before_release(){
  stage.visible=true
  for(const d of ['n','s','e','w','ne','nw','se','sw']){
   for(const grow of [false,true]){
    const grip=findChild(edges,'widget-edge-'+d)
    const p=grip.mapToItem(stage,grip.width/2,grip.height/2)
    const west=d.includes('w'),north=d.includes('n')
    const horizontal=west || d.includes('e'), vertical=north || d.includes('s')
    const x=horizontal ? (west===grow ? 0:900) : p.x
    const y=vertical ? (north===grow ? 0:800) : p.y
    mousePress(stage,p.x,p.y)
    mouseMove(stage,x,y,20)
    const w=horizontal ? (grow ? 480:153):320
    const h=vertical ? (grow ? (north ? 350:480):153):180
    const expected=[west ? 540-w:220,north ? 350-h:170,w,h]
    compare([slot.x,slot.y,slot.width,slot.height],expected,d)
    mouseRelease(stage,x,y)
    compare(WidgetState.saved,expected,d)
   }
  }
  stage.visible=false
 }
 function test_notification_gutter_and_button(){
  var items=[];for(var i=0;i<20;i++)items.push({id:'test-'+i,type:'clock',size:i===0 ? 'wide':'m'})
  notifications.visible=true;WidgetState.notifCenter=items;wait(50)
  var scroll=findChild(notifications,'test-notification-scroll'),track=findChild(notifications,'notification-widget-scrollbar'),flow=findChild(notifications,'test-notification-flow')
  verify(scroll.contentHeight>scroll.height,"content "+scroll.contentHeight+" height "+scroll.height);verify(track.x-scroll.width>=4);verify(track.x+track.width-5-scroll.width>=10)
  for(var j=0;j<flow.children.length;j++)verify(flow.children[j].x+flow.children[j].width<=scroll.width+.1)
  scroll.contentY=80;wait(20);verify(track.position>0)
  compare(editWidgets.height,28);compare(String(editWidgets.color),'#00000000');compare(editWidgets.radius,14);notifications.visible=false
 }
 function test_preview_resolution(){compare(raster.layer.textureSize.width,640);compare(raster.layer.textureSize.height,306);verify(!raster.layer.mipmap);raster.scale=.66;compare(raster.layer.textureSize.width,422);compare(raster.layer.textureSize.height,202);raster.scale=1;verify(raster.galleryPreview);verify(raster.layer.enabled);raster.previewInView=false;verify(!raster.layer.enabled);raster.previewInView=true}
 function test_catalog(){verify(!WidgetRegistry.galleryTypes.some(t=>['microphone','shortcuts'].includes(t.type)));verify(WidgetRegistry.info('microphone')!==null)}
 function test_drag_add_and_gutter(){
  wait(100)
  var win=findChild(gallery,'test-gallery-window'),panel=findChild(gallery,'test-gallery-panel')
  verify(win!==null);verify(panel!==null)
  var handle=findChild(gallery,'widget-gallery-drag-handle');verify(handle!==null)
  var oldX=panel.x,oldY=panel.y,pos=handle.mapToItem(win,10,10)
  mousePress(handle,10,10);mouseMove(win,pos.x+80,pos.y-60,30);mouseRelease(win,pos.x+80,pos.y-60)
  tryCompare(panel,'x',oldX+80);tryCompare(panel,'y',oldY-60)
  var track=findChild(gallery,'widget-gallery-scrollbar');verify(track!==null)
  var list=track.parent.children.find(c=>c.contentY!==undefined && c.model!==undefined)
  verify(list!==undefined);verify(track.x-(list.x+list.width)>=9)
  var viewport=findChild(gallery,'widget-gallery-viewport');verify(viewport!==null)
  compare(track.parent,viewport);compare(track.y,0);compare(track.height,viewport.height)
  verify(track.x+track.width<=viewport.width+.1);verify(viewport.clip)
  var thumb=findChild(gallery,'widget-gallery-scroll-thumb');verify(thumb!==null)
  mouseMove(panel,4,4);wait(30);compare(thumb.width,5)
  mouseMove(track,track.width/2,track.height/2);tryCompare(thumb,'width',8)
  compare(track.width,12);compare(list.anchors.rightMargin,22)
  mouseMove(panel,4,4);tryCompare(thumb,'width',5)
  var bottom=track.mapToItem(panel,0,track.height);verify(bottom.y<panel.height-40)
  list.contentY=100;wait(30);compare(track.y,0);compare(track.height,viewport.height)
  list.contentY=0;wait(30)
  var symbol=findChild(gallery,'widget-add-symbol');verify(symbol!==null)
  var face=symbol.parent.parent;mouseMove(face,face.width/2,face.height/2);wait(20)
  compare(symbol.x+symbol.width/2,symbol.parent.width/2);compare(symbol.y+symbol.height/2,symbol.parent.height/2)
  compare(symbol.width,16);compare(symbol.height,16)
  if(capturePath!==""){var saved=false;panel.grabToImage(function(result){saved=result.saveToFile(capturePath)});tryVerify(function(){return saved})}
  var done=findChild(gallery,'widget-gallery-done');verify(done!==null)
  var buttonWidth=done.width,buttonHeight=done.height
  mouseMove(done,done.width/2,done.height/2);wait(60);verify(done.confirmationScale>1 && done.confirmationScale<1.015);tryCompare(done,'confirmationScale',1.015)
  compare(done.background.scale,1.015);compare(done.contentItem.scale,1.015)
  if(capturePath!==""){var hoverSaved=false;done.grabToImage(function(result){hoverSaved=result.saveToFile(capturePath+'.hover.png')});tryVerify(function(){return hoverSaved})}
  compare(done.width,buttonWidth);compare(done.height,buttonHeight)
  mouseMove(panel,4,4);tryCompare(done,'confirmationScale',1)
  SettingsPreferences.accessibility={reduceMotion:true}
  mouseMove(done,done.width/2,done.height/2);compare(done.confirmationScale,1)
  var count=WidgetState.added.length;mouseClick(face,face.width/2,face.height/2);compare(WidgetState.added.length,count+1)
  mouseClick(done,done.width/2,done.height/2);compare(WidgetState.galleryZone,'')
 }
 }
}'''.replace('CAPTURE_PATH',repr(os.environ.get('QUICKINTOSH_TEST_CAPTURE',''))))
   env=dict(os.environ,HOME=directory,XDG_CONFIG_HOME=str(p/'config'),XDG_CACHE_HOME=str(p/'cache'),XDG_STATE_HOME=str(p/'state'),XDG_RUNTIME_DIR=str(p/'runtime'),DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',QT_QPA_PLATFORM='offscreen',QT_QUICK_BACKEND='software',QML_IMPORT_PATH=directory+':'+str(Path(RUNNER).parent.parent/'lib/qt-6/qml'))
   for key in ['DISPLAY','WAYLAND_DISPLAY','HYPRLAND_INSTANCE_SIGNATURE']:env.pop(key,None)
   result=subprocess.run([RUNNER,'-input',directory],env=env,capture_output=True,text=True,timeout=20)
   self.assertEqual(result.returncode,0,result.stdout+result.stderr)
   self.assertNotIn('QWARN',result.stdout+result.stderr)
if __name__=='__main__':unittest.main()

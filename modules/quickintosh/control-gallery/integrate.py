"""Settings palette and PNG control gallery; wheel-enabled category strip."""
from pathlib import Path
import shutil,sys,re
root=Path(sys.argv[1]);here=Path(__file__).parent
for name,target in [('GalleryFrame.qml','components'),('GalleryPngIcon.qml','components'),('ControlPreview.qml','ui/topbar/statusarea/controlcenter')]:
 p=root/target/name;p.chmod(p.stat().st_mode|0o200) if p.exists() else None;shutil.copyfile(here/name,p)
shutil.copytree(here/'assets',root/'assets/control-gallery',dirs_exist_ok=True)
p=root/'components/qmldir';p.write_text(p.read_text()+'\nGalleryPngIcon GalleryPngIcon.qml\n')
# Opt-in supersampling stays local to gallery surfaces. Existing BoxGlass users
# retain their material and default raster size.
p=root/'components/glass/BoxGlass.qml';s=p.read_text();anchor='    property real radius: 50';assert s.count(anchor)==1;s=s.replace(anchor,'    property real rasterScale: 1\n'+anchor,1);s=s.replace('            baseColor: box.transparent', '            rasterScale:box.rasterScale\n            baseColor: box.transparent',1);p.write_text(s)
p=root/'components/glass/GlassRim.qml';s=p.read_text().replace('import QtQuick\n','import QtQuick\nimport QtQuick.Window\n',1);s=s.replace('    property real     radius:', '    property real rasterScale:1\n    layer.textureSize:Qt.size(Math.max(1,Math.ceil(width*Screen.devicePixelRatio*rasterScale)),Math.max(1,Math.ceil(height*Screen.devicePixelRatio*rasterScale)))\n    property real     radius:',1);p.write_text(s)
p=root/'services/ControlCatalog.qml';s=p.read_text();s,n=re.subn(r'(key:\s*"screen",\s*title:\s*)I18n.tr\("Screen"\)',r'\1I18n.tr("Screen Capture")',s);assert n==1;p.write_text(s)
def block(s,start):
 at=s.index('{',start);depth=1;end=at+1
 while depth:
  if s[end]=='{':depth+=1
  elif s[end]=='}':depth-=1
  end+=1
 return end
p=root/'ui/topbar/statusarea/controlcenter/ControlGallery.qml';s=p.read_text();s=s.replace('import QtQuick\n','import QtQuick\nimport QtQuick.Window\n',1)
s=s.replace('searchPlaceholder: "Search Controls"','searchPlaceholder: I18n.tr("Search Controls")').replace('emptyText: "No Controls Found"','emptyText: I18n.tr("No Controls Found")')
s=s.replace('Qt.size(face.width, face.height)','Qt.size(Math.ceil(face.width*Screen.devicePixelRatio),Math.ceil(face.height*Screen.devicePixelRatio))')
a=s.index('                                                Rectangle {',s.index('id: dragHandler'));b=block(s,a)
s=s[:a]+'''                                                Rectangle {
                                                    objectName:'control-add-badge-'+tile.modelData.id
                                                    anchors.top:parent.top;anchors.right:parent.right;anchors.topMargin:-4;anchors.rightMargin:-4
                                                    width:22;height:22;radius:11;antialiasing:true
                                                    color:tile.added ? Theme.isLight ? '#7d7d85':'#57575b':Theme.accent
                                                    visible:tile.added || faceArea.containsMouse
                                                    GalleryPngIcon{anchors.centerIn:parent;size:15;iconName:tile.added ? 'check':'plus';foreground:'white'}
                                                }'''+s[b:]
s=s.replace('id: panel\n','id: panel\n                    objectName:"control-gallery-panel"\n',1)
s=s.replace('text: tile.modelData.title\n                                                elide: Text.ElideRight','text: tile.modelData.title\n                                                wrapMode: Text.WordWrap',1)
p.write_text(s)
p=root/'ui/topbar/statusarea/spotlight/SpotlightCategoryGrid.qml';s=p.read_text();s=s.replace('text: pill.label','text: I18n.tr(pill.label)',1)
s=s.replace('    property string activeCategory:', '    function scrollCategoryWheel(event){categoryStrip.scrollCategories(event)}\n    property string activeCategory:',1)
s=s.replace('onClicked: pill.clicked()', 'onWheel:event=>root.scrollCategoryWheel(event);onClicked: pill.clicked()',1)
anchor='        Flickable {\n            Layout.fillWidth: true';assert s.count(anchor)==1
s=s.replace(anchor,'''        Flickable {
            id:categoryStrip
            objectName:'launchpad-category-strip'
            flickableDirection:Flickable.HorizontalFlick
            onDraggingChanged:if(dragging)categoryWheel.stop()
            onContentWidthChanged:{if(categoryWheel)categoryWheel.stop();contentX=Math.max(0,Math.min(contentX,Math.max(0,contentWidth-width)))}
            onWidthChanged:{if(categoryWheel)categoryWheel.stop();contentX=Math.max(0,Math.min(contentX,Math.max(0,contentWidth-width)))}
            NumberAnimation{id:categoryWheel;target:categoryStrip;property:'contentX';duration:SettingsPreferences.accessibility.reduceMotion ? 0:110;easing.type:Easing.OutCubic}
            function scrollCategories(event){
                    if(categoryStrip.contentWidth<=categoryStrip.width){event.accepted=false;return}
                    categoryStrip.cancelFlick()
                    const pixels=event.pixelDelta.x || event.pixelDelta.y
                    const delta=pixels || (event.angleDelta.x || event.angleDelta.y)*.4
                    const start=categoryWheel.running ? categoryWheel.to:categoryStrip.contentX
                    const destination=Math.max(0,Math.min(categoryStrip.contentWidth-categoryStrip.width,start-delta))
                    categoryWheel.stop()
                    if(pixels || SettingsPreferences.accessibility.reduceMotion)categoryStrip.contentX=destination
                    else{categoryWheel.from=categoryStrip.contentX;categoryWheel.to=destination;categoryWheel.start()}
                    event.accepted=true
            }
            WheelHandler{parent:categoryStrip;target:null;orientation:Qt.Vertical;acceptedDevices:PointerDevice.Mouse | PointerDevice.TouchPad;onWheel:event=>categoryStrip.scrollCategories(event)}
            WheelHandler{parent:categoryStrip;target:null;orientation:Qt.Horizontal;acceptedDevices:PointerDevice.Mouse | PointerDevice.TouchPad;onWheel:event=>categoryStrip.scrollCategories(event)}
            contentHeight:height
            Layout.fillWidth: true''',1)
p.write_text(s)

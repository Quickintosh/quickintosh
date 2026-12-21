"""Settings palette and PNG control gallery; wheel-enabled category strip."""
from pathlib import Path
import shutil,sys,re
root=Path(sys.argv[1]);here=Path(__file__).parent
for name,target in [('GalleryAddBadge.qml','components'),('GalleryScrollBar.qml','components'),('GalleryMaterial.qml','components'),('GallerySearchField.qml','components'),('GalleryFrame.qml','components'),('GalleryPngIcon.qml','components'),('ControlPreview.qml','ui/topbar/statusarea/controlcenter')]:
 p=root/target/name;p.chmod(p.stat().st_mode|0o200) if p.exists() else None;shutil.copyfile(here/name,p)
shutil.copytree(here/'assets',root/'assets/control-gallery',dirs_exist_ok=True)
p=root/'components/qmldir';p.write_text(p.read_text()+'\nGalleryAddBadge GalleryAddBadge.qml\nGalleryPngIcon GalleryPngIcon.qml\nGalleryMaterial GalleryMaterial.qml\nGallerySearchField GallerySearchField.qml\nGalleryScrollBar GalleryScrollBar.qml\n')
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
p=root/'ui/topbar/statusarea/controlcenter/ControlGallery.qml';s=p.read_text();s=s.replace('import QtQuick\n','import QtQuick\nimport QtQuick.Window\nimport qs.components.glass\n',1)
s=s.replace('                GalleryFrame {', '                GlassBackdrop{objectName:"control-gallery-backdrop";element:"widget-editor";gateEnabled:false;excludedPid:Quickshell.processId}\n                GalleryFrame {',1)
# Like WidgetGallery, this is a masked overlay panel, never a tiled app window.
s=s.replace('import Quickshell\n','import Quickshell\nimport Quickshell.Wayland\n',1)
s=s.replace('FloatingWindow {','PanelWindow {',1)
s=s.replace('                title: I18n.tr("Edit Controls")','                property string title:I18n.tr("Edit Controls")',1)
s,n=re.subn(r'                implicitWidth: 820\n                implicitHeight: 600\n                minimumSize: Qt.size\([^\n]+\)\n','''                anchors { left:true;right:true;top:true;bottom:true }
                exclusiveZone:-1
                WlrLayershell.namespace:"quickintosh:control-gallery"
                WlrLayershell.layer:WlrLayer.Overlay
                WlrLayershell.keyboardFocus:WlrKeyboardFocus.Exclusive
                mask:Region { item:panel }
                property real offsetX:0
                property real offsetY:0
                property point pointerStart:Qt.point(0,0)
                property point offsetStart:Qt.point(0,0)
                function beginGalleryMove(area,x,y) {
                    pointerStart=area.mapToItem(win.contentItem,x,y)
                    offsetStart=Qt.point(offsetX,offsetY)
                }
                function moveGallery(area,x,y) {
                    const point=area.mapToItem(win.contentItem,x,y)
                    offsetX=Math.max(12-(width-panel.width)/2,Math.min((width-panel.width)/2-12,offsetStart.x+point.x-pointerStart.x))
                    offsetY=Math.max(12-(height-panel.height)/2,Math.min((height-panel.height)/2-12,offsetStart.y+point.y-pointerStart.y))
                }
''',s,count=1);assert n==1
s=s.replace('                onClosed: ControlCatalog.galleryOpen = false','')
s=s.replace('                    anchors.fill: parent\n                    window: win','''                    width:Math.min(win.width-40,820)
                    height:Math.min(win.height-60,600)
                    x:(win.width-width)/2+win.offsetX
                    y:(win.height-height)/2+win.offsetY
                    focus:true
                    Keys.onEscapePressed:ControlCatalog.galleryOpen=false
                    window: win''',1)
s=s.replace('searchPlaceholder: "Search Controls"','searchPlaceholder: I18n.tr("Search Controls")').replace('emptyText: "No Controls Found"','emptyText: I18n.tr("No Controls Found")')
s=s.replace('Qt.size(face.width, face.height)','Qt.size(Math.ceil(face.width*Screen.devicePixelRatio),Math.ceil(face.height*Screen.devicePixelRatio))')
a=s.index('                                                Rectangle {',s.index('id: dragHandler'));b=block(s,a)
s=s[:a]+'''                                                GalleryAddBadge {
                                                    id:controlBadge
                                                    objectName:'control-add-badge-'+tile.modelData.id
                                                    added:tile.added
                                                    onActivated:{
                                                        const type=tile.modelData.id
                                                        const item=ControlCatalog.items.find(it=>it.type===type)
                                                        if(item) ControlCatalog.remove(item.uid)
                                                        else ControlCatalog.add(type)
                                                    }
                                                    hovered:faceArea.containsMouse
                                                }'''+s[b:]
s=s.replace('onPressed: face.grabToImage', """property point pressPoint
                                                    property bool moved:false
                                                    onPositionChanged:event=>{if(pressed && Math.hypot(event.x-pressPoint.x,event.y-pressPoint.y)>12)moved=true}
                                                    onPressed:event=>{pressPoint=Qt.point(event.x,event.y);moved=false;if(!tile.added)face.grabToImage""",1)
s=s.replace('onClicked: ControlCatalog.add(tile.modelData.id)', '}\n                                                    onClicked: if(!moved)controlBadge.activated()',1)
s=s.replace('id: dragHandler','id: dragHandler; enabled: !tile.added',1)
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

# Search styling is opt-in; don't change unrelated Settings text fields.
p=root/'ui/widgets/WidgetGallery.qml';s=p.read_text();old="TahoeField{Layout.fillWidth:true;placeholderText:I18n.tr('Search Widgets')"
# This stage follows widget presentation and precedes localization.
assert s.count(old)==1;s=s.replace(old,"GallerySearchField{Layout.fillWidth:true;placeholderText:I18n.tr('Search Widgets')",1);p.write_text(s)
a=s.index('Rectangle{anchors.right:parent.right;anchors.top:parent.top;anchors.margins:7',s.index('id:face'))
b=s.index('MouseArea{',a)
s=s[:a]+'''readonly property string widgetType: tile.modelData.type || section.modelData.type
              function existsIn(zone) {
               return WidgetState.hasWidget(zone,widgetType,tile.modelData.size,tile.modelData.variant,WidgetState.galleryTheme)
              }
              GalleryAddBadge {
               id: widgetBadge
               onActivated:{
                const zone=WidgetState.galleryZone
                const args=[zone,face.widgetType,tile.modelData.size,tile.modelData.variant,WidgetState.galleryTheme]
                const item=WidgetState.matchWidget(...args)
                if(item) WidgetState.removeWidget(zone,item.id)
                else WidgetState.addWidget(...args)
               }
               symbolName: "widget-add-symbol"
               added: face.existsIn(WidgetState.galleryZone)
               hovered: addMouse.containsMouse
              }
              '''+s[b:]

s=s.replace('dragged=true;updateDrag(event)', 'dragged=true;if(!face.existsIn("desktop"))updateDrag(event)',1)
s,n=re.subn(r'onClicked:if\(!dragged\)WidgetState.addWidget\([^\n]+', 'onClicked:if(!dragged)widgetBadge.activated()',s,count=1)
assert n==1
# Both editor views use exactly the same thumb geometry and interaction policy.
s=s.replace("if(dragged){updateDrag(event);","if(dragged && root.opened && WidgetState.galleryDrag){updateDrag(event);")
a=s.index('ScrollBar.vertical:ScrollBar{id:galleryScrollbar');b=block(s,a)
s=s[:a]+'''ScrollBar.vertical:GalleryScrollBar{id:galleryScrollbar;objectName:"widget-gallery-scrollbar";thumbObjectName:"widget-gallery-scroll-thumb";parent:galleryViewport;anchors.right:parent.right;anchors.top:parent.top;anchors.bottom:parent.bottom}'''+s[b:];p.write_text(s)
# Use PNG artwork in the live game button and timer as well as gallery previews.
p=root/'ui/topbar/statusarea/controlcenter/ControlCenter.qml';s=p.read_text()
a=s.index('                                Item {',s.index('id: gameModeWidget'));b=block(s,a)
s=s[:a]+"""                                GalleryPngIcon {anchors.centerIn:parent;size:30;iconName:'game';foreground:GameMode.enabled ? Theme.accent:'#ffffff'}"""+s[b:]
p.write_text(s)

p=root/'ui/topbar/statusarea/controlcenter/ControlCenter.qml';s=p.read_text()
a=s.index('                                CFVI {',s.index('id: timerWidget'));b=block(s,a)
old=s[a:b];old=old.replace('CFVI {','GalleryPngIcon {',1).replace('width: 22','size: 22').replace('                                    height: 22\n','').replace('icon: "notch/clock.svg"',"iconName: 'timer'").replace('color: (TimerState.running', 'foreground: (TimerState.running')
s=s[:a]+old+s[b:];p.write_text(s)

# GlassBackdrop also serves movable floating editor windows. Read compositor
# geometry (including live animation frames) rather than non-existent anchors.
p=root/'components/glass/GlassBackdrop.qml';s=p.read_text()
anchor='    function computePosition() {';assert s.count(anchor)==1
s=s.replace(anchor,"""    readonly property var floatingClient: win && !win.anchors ? GlassTracker.clientsSnapshot.find(c => c.pid === Quickshell.processId && c.title === win.title && c.mapped !== false && !c.hidden) || null : null
    readonly property var floatingFrame: floatingClient && RenderingState.geometryAvailable ? RenderingState.geometry[String(floatingClient.address || '').replace(/^0x/i, '').toLowerCase()] || null : null
"""+anchor,1)
anchor='        var a = win.anchors';assert s.count(anchor)==1
s=s.replace(anchor,"""        if (!win.anchors) {
            const at = floatingFrame?.at || floatingClient?.at
            if (at) return Qt.point(at[0] - (scr?.x || 0), at[1] - (scr?.y || 0))
            return Qt.point((screenSize.width-win.width)/2, (screenSize.height-win.height)/2)
        }
"""+anchor,1);p.write_text(s)

# Keep capture/phone actions separate from shared window controls/calculator.
from control_actions import integrate_actions
integrate_actions(root, here, block)

# Check the actual destination again on commit, including native drops.
p=root/'services/WidgetState.qml'
s=p.read_text()
anchor='    function addWidget(zone, type, size, variant, theme) {'
assert s.count(anchor)==1
s=s.replace(anchor,'''    function hasWidget(zone, type, size, variant, theme) {
        return !!root.matchWidget(zone, type, size, variant, theme)
    }
    function matchWidget(zone, type, size, variant, theme) {
        const entries = zone === "desktop" ? root.desktop : root.notifCenter
        return entries.find(w => w.type === type && w.size === size &&
            (w.variant || "") === (variant || "") && (w.theme || "auto") === (theme || "auto"))
    }

'''+anchor)
s=s.replace('        var tmp = list[i]', '''        if(zone==='notifCenter') {
            list=list.map(w=>{const copy=Object.assign({},w);delete copy.gridSlot;return copy})
        }
        var tmp = list[i]''')
for name in ['addWidget', 'addWidgetAt']:
    a=s.index('{',s.index('function '+name+'('))+1
    s=s[:a]+'\n        if (root.hasWidget(zone, type, size, variant, theme)) return'+s[a:]
p.write_text(s)
p=root/'services/ControlCatalog.qml'
s=p.read_text()
for name,condition in [('add',''),('place','!root.items.some(it => it.uid === uid) && ')]:
    a=s.index('{',s.index('function '+name+'('))+1
    s=s[:a]+'\n        if ('+condition+'ShellConfig.ccWidgetVisible(type)) return'+s[a:]
shutil.copyfile(here/'NotificationGrid.js',p.parent/'NotificationGrid.js')
s='import "NotificationGrid.js" as GridSlots\n'+s
s=s.replace('    function savedPositions() {', """    function compact(list) {
        const rows = {}
        for (const item of list) {
            const info = root.infoOf(item.type)
            if (!info || item.y === undefined) continue
            for (let dy=0; dy<info.h; dy++) rows[item.y+dy] = true
        }
        const map = GridSlots.rowMap(rows)
        return list.map(item => map[item.y] === undefined ? item : Object.assign({},item,{y:map[item.y]}))
    }

    function savedPositions() {""")
a=s.index('    function savedPositions()')
b=s.index('    function currentSaved()',a)
s=s[:a]+s[a:b].replace('var out = {}','var out = {}\n        const saved = root.compact(root.items)').replace('root.items.length','saved.length').replace('root.items[i]','saved[i]')+s[b:]
s=s.replace('ShellConfig.options.controlCenter.items = list','ShellConfig.options.controlCenter.items = root.compact(list)')
s=s.replace('        return { uid: uid, type: type, x: x, y: y, moves: moves }', """        const next = [{uid:uid,type:type,x:x,y:y}]
        for (const key in rest.layout) {
            const current = rest.layout[key]
            const dest = moves[key] || {x:current.xPos,y:current.yPos}
            next.push({uid:key,type:root.typeOfUid(key),x:dest.x,y:dest.y})
        }
        const packed = root.compact(next)
        for (let i=1; i<packed.length; i++) {
            const entry = packed[i]
            if (entry.y !== next[i].y) moves[entry.uid] = {x:entry.x,y:entry.y}
        }
        return { uid: uid, type: type, x: x, y: packed[0].y, moves: moves }""")
p.write_text(s)

p=root/'ui/topbar/statusarea/notifcenter/NotifCenter.qml'
s=p.read_text()
def center_edit(old,new):
    global s
    assert s.count(old)==1, old
    s=s.replace(old,new)

center_edit("onOpenedChanged: NotifService.centerOpened = root.opened", """onOpenedChanged: {
        NotifService.centerOpened = root.opened
        if (!root.opened) {
            if (WidgetState.galleryZone === "notifCenter") WidgetState.closeGallery()
            if (WidgetState.editingZone === "notifCenter" && WidgetState.editingId) {
                WidgetState.flushConfiguration()
                WidgetState.editingId = ""
            }
        }
    }""")
center_edit("id: ncWin", """id: ncWin
                Connections {
                    target: root
                    function onOpenedChanged() {
                        if (!root.opened) {
                            _widgetFlow.finish(false)
                            _widgetMenu.close()
                            notificationScroll.cancelFlick()
                        }
                    }
                }""")
# Extend only the clipped viewport and input region. Keep card geometry unchanged.
center_edit("id:notificationScroll", """id:notificationScroll
                        readonly property int gutter: 10
                        readonly property real cardWidth: width-gutter
                        anchors.leftMargin: -gutter""")
center_edit("id: _col\n                            width: parent.width", """id: _col
                            x: notificationScroll.gutter
                            width: notificationScroll.cardWidth""")
center_edit("id: galleryMask\n                    item: panel", """id: galleryMask
                    x:panel.x-10;y:panel.y;width:panel.width+10;height:panel.height""")
s=s.replace("notificationScroll.width/","notificationScroll.cardWidth/")
shutil.copyfile(here/'NotificationGrid.js',p.parent/'NotificationGrid.js')
s='import "NotificationGrid.js" as GridSlots\n'+s
a=s.rindex('Flow {',0,s.index('id: _widgetFlow'))
b=s.index('spacing:',s.index('id: _widgetFlow'))
s=s[:a]+"""Item {
                                id: _widgetFlow
                                Layout.fillWidth:true
                                Layout.preferredHeight:Math.max(0,rows*step-spacing)
                                readonly property real """+s[b:]
center_edit('WidgetState.addWidget("notifCenter", spec.type, spec.size, spec.variant, spec.theme)', """const slot=_widgetFlow.slotAt(_widgetFlow.mapFromItem(this,drop.x,drop.y))
                            const before=_widgetFlow.positioned
                            WidgetState.addWidget("notifCenter", spec.type, spec.size, spec.variant, spec.theme)
                            const list=WidgetState.listOf("notifCenter")
                            if(slot>=0 && list.length===before.length+1){
                                const next=before.concat([list[list.length-1]])
                                _widgetFlow.save(next,_widgetFlow.arrange(next,before.length,slot))
                            }""")
a=s.index('Repeater {',s.index('id: _widgetFlow'))
s=s[:a]+(here/'notification-drag.qml.inc').read_text()+'Repeater { id:slots\n'+s[a+len('Repeater {'):]
a=s.index('WidgetView {',s.index('id: _wslot'))
s=s[:a]+(here/'notification-slot.qml.inc').read_text()+s[block(s,a):]
p.write_text(s)

p=root/'ui/widgets/WidgetGallery.qml'
s=p.read_text()
a=s.index("Rectangle{width:24;height:24;radius:6;color:modelData.tint")
s=s[:a]+"""GalleryPngIcon{
           readonly property var shared:({all:'all',musicsticker:'media',display:'display',clock:'utilities',focus:'focus'})
           iconName:shared[modelData.type] ? 'category-'+shared[modelData.type] : 'widget-'+modelData.type
           size:26;colored:true
          }"""+s[block(s,a):]
s=s.replace("text:modelData.title","text:I18n.tr(modelData.title)").replace("text:section.modelData.title","text:I18n.tr(section.modelData.title)").replace("t.title.toLowerCase()","I18n.tr(t.title).toLowerCase()")
s=s.replace('width:tile.dims.w*tile.previewScale;height:tile.dims.h*tile.previewScale','width:Math.round(tile.dims.w*tile.previewScale);height:Math.round(tile.dims.h*tile.previewScale)')
p.write_text(s)

p=root/'ui/desktop/DesktopLayer.qml'
s=p.read_text().replace("import qs.components.glass","import qs.components\nimport qs.components.glass",1)
s=s.replace('    id: root', '''    id: root
    Connections {
        target: WorkspaceWatcher
        function onChanged() {
            if (WidgetState.galleryZone === "desktop" || WidgetState.resizingId !== "") {
                if (WidgetState.editingZone === "desktop") WidgetState.editingId = ""
                WidgetState.closeGallery()
            }
        }
    }''',1)
anchor="                    WidgetResizeHandles{"
assert s.count(anchor)==1
p.write_text(s.replace(anchor,'''                    GalleryAddBadge {
                        objectName:"desktop-remove-"+slot.spec.id
                        visible:WidgetState.galleryZone==="desktop" && !slot.dragging && slot.arrival===1 && slot.scale<=1.001
                        removeOnly:true
                        anchors.leftMargin:-WidgetState.badgeOutset
                        anchors.topMargin:-WidgetState.badgeOutset
                        color:"#303034"
                        border.width:1
                        border.color:"#50ffffff"
                        z:1100
                        added:true
                        hovered:false
                        onActivated:WidgetState.removeWidget("desktop",slot.spec.id)
                    }
'''+anchor))

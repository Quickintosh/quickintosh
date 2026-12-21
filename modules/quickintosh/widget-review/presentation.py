"""Final widget presentation: separate scroll gutters, movable gallery, crisp previews."""
from pathlib import Path
import sys,shutil
root=Path(sys.argv[1]);here=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).parent
def read(name):return (root/name).read_text()
def write(name,value):
 p=root/name;p.chmod(p.stat().st_mode|0o200);p.write_text(value)
def replace(text,before,after):
 assert text.count(before)==1,(before[:90],text.count(before))
 return text.replace(before,after,1)

p='services/WidgetRegistry.qml';s=read(p)
s=replace(s,"galleryTypes:types.filter(t=>t.type!=='personalclock')","galleryTypes:types.filter(t=>!['personalclock','microphone','shortcuts'].includes(t.type))")
write(p,s)

p='ui/topbar/statusarea/notifcenter/NotifCenter.qml';s=read(p)
s=replace(s,'id:notificationScroll\n                        anchors.fill: parent','id:notificationScroll\n                        anchors.fill: parent\n                        anchors.rightMargin:16')
s=replace(s,'ScrollBar.vertical:ScrollBar{\n                            policy:', 'ScrollBar.vertical:ScrollBar{\n                            objectName:"notification-widget-scrollbar"\n                            parent:panel;x:panel.width-width;y:0;height:notificationScroll.height\n                            policy:')
s=replace(s,'width:5\n                            contentItem:Rectangle{radius:2.5;color:Theme.ink(parent, true);opacity:parent.active ? .55:0;Behavior on opacity{NumberAnimation{duration:ShellMotion.effects(.6)}}}',"""id:notificationBar;hoverEnabled:true;width:12;padding:0;minimumSize:0.08
                            contentItem:Item{implicitWidth:12
                                Rectangle{anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter;width:notificationBar.hovered || notificationBar.pressed ? 8:5;height:parent.height;radius:width/2;color:Theme.ink(parent,true);opacity:notificationBar.active || notificationBar.hovered || notificationBar.pressed ? .55:0
                                    Behavior on width{NumberAnimation{duration:ShellMotion.effects(.6)}}
                                    Behavior on opacity{NumberAnimation{duration:ShellMotion.effects(.6)}}
                                }
                            }""")
s=replace(s,'readonly property var dims: WidgetState.sizeOf(_wslot.modelData.size)','readonly property var dims: WidgetState.sizeOf(_wslot.modelData)\n                                        readonly property real widgetScale:Math.min(notificationScroll.width/WidgetState.sizeOf("m").w,notificationScroll.width/Math.max(1,_wslot.dims.w))')
s=s.replace('WidgetState.gap*panel.width/320','WidgetState.gap*notificationScroll.width/WidgetState.sizeOf("m").w').replace('_wslot.dims.w*panel.width/320','_wslot.dims.w*_wslot.widgetScale').replace('_wslot.dims.h*panel.width/320','_wslot.dims.h*_wslot.widgetScale')
# Match Control Center's actual material, not a similarly colored rectangle.
material=root/'components/glass/EditPillGlass.qml'
shutil.copyfile(here/'EditPillGlass.qml',material)
q=root/'components/glass/qmldir';write('components/glass/qmldir',q.read_text()+'\nEditPillGlass EditPillGlass.qml\n')
s=replace(s,'GlassBackdrop { element: "notifcenter"','GlassBackdrop { id: notificationBackdrop; element: "notifcenter"')
# Locate by the label rather than relying on another widget's layout height.
a=s.rfind('                                Rectangle {',0,s.index('width: _editLabel.implicitWidth + 28'))
b=s.index('                                    Text {',a)
s=s[:a]+"""                                EditPillGlass {
                                    anchors.centerIn: parent
                                    width: _editLabel.implicitWidth + 28
                                    backdrop: notificationBackdrop

"""+s[b:];write(p,s)
p='ui/topbar/statusarea/controlcenter/ControlCenter.qml';s=read(p)
s=replace(s,'BoxGlass {\n                        id: editPill','EditPillGlass {\n                        id: editPill')
a=s.index('                        id: editPill');b=s.index('                        opacity:',a)
segment=s[a:b]
for line in ['                        color: root.glassColor\n','                        light: root.glassRimColor\n','                        rimStrength: root.glassRimStrength\n']:
 segment=replace(segment,line,'')
s=s[:a]+segment+s[b:];write(p,s)

# Sound symbols share a high-resolution PNG path, without a vector/tint pass.
shutil.copyfile(here/'SoundLevelIcon.qml',root/'components/SoundLevelIcon.qml')
q=root/'components/qmldir';write('components/qmldir',q.read_text()+'\nSoundLevelIcon SoundLevelIcon.qml\n')
p='ui/topbar/statusarea/controlcenter/ControlCenter.qml';s=read(p)
import re
pattern=r'CFVI\s*\{[^{}]*?icon:\s*"volume/audio-volume-([13])\.svg"[^{}]*?\}'
def sound_png(match):
 text=match.group(0).replace('CFVI','SoundLevelIcon',1)
 text=re.sub(r'color:\s*"#fff"\s*','',text)
 return re.sub(r'icon:\s*"volume/audio-volume-[13]\.svg"','quiet:'+('true' if match.group(1)=='1' else 'false'),text)
s,count=re.subn(pattern,sound_png,s)
assert count>=2,('volume symbols',count)
write(p,s)
# Use the same PNG speaker family in the separate audio output popover.
p='ui/topbar/statusarea/volume/VolumePanel.qml';s=read(p)
pattern=r'VectorImage\s*\{[^{}]*?source:\s*"../../../../assets/icons/volume/"\s*\+\s*root.volumeIconName\(\)[^{}]*?\}'
s,count=re.subn(pattern,"SoundLevelIcon { objectName:'volume-panel-level';anchors.fill:parent;size:18;muted:root.muted || root.volume===0;level:root.volume<.33 ? 'low':root.volume<.66 ? 'medium':'high' }",s)
assert count==1,('dynamic volume icon',count)
pattern=r'VectorImage\s*\{[^{}]*?source:\s*"../../../../assets/icons/volume/audio-volume-3.svg"[^{}]*?\}'
def panel_symbol(match):
 return "SoundLevelIcon { anchors.centerIn:parent;size:"+('16' if 'width: 16' in match.group(0) else '18')+" }"
s,count=re.subn(pattern,panel_symbol,s);assert count==2,('output sound symbols',count)
s=re.sub(r'    function volumeIconName\(\) \{.*?\n    \}\n', '', s, flags=re.S)
write(p,s)

p='ui/widgets/WidgetGallery.qml';s=read(p)
s=replace(s,"id:win;visible:WidgetState.editingId==='';anchors",'''id:win;visible:WidgetState.editingId===''
   property real galleryOffsetX:0
   property real galleryOffsetY:0
   property point galleryPointerStart:Qt.point(0,0)
   property point galleryOffsetStart:Qt.point(0,0)
   function beginGalleryMove(area,x,y){galleryPointerStart=area.mapToItem(win.contentItem,x,y);galleryOffsetStart=Qt.point(galleryOffsetX,galleryOffsetY)}
   function moveGallery(area,x,y){
    const point=area.mapToItem(win.contentItem,x,y),baseX=(win.width-panel.width)/2,baseY=win.height-panel.height-18
    galleryOffsetX=Math.max(12-baseX,Math.min(win.width-panel.width-12-baseX,galleryOffsetStart.x+point.x-galleryPointerStart.x))
    galleryOffsetY=Math.max(12-baseY,Math.min(win.height-panel.height-12-baseY,galleryOffsetStart.y+point.y-galleryPointerStart.y))
   }
   anchors''')
s=replace(s,'anchors.horizontalCenter:parent.horizontalCenter;anchors.bottom:parent.bottom;anchors.bottomMargin:18','x:Math.max(12,Math.min(win.width-width-12,(win.width-width)/2+win.galleryOffsetX));y:Math.max(12,Math.min(win.height-height-12,win.height-height-18+win.galleryOffsetY))')
move='''MouseArea{objectName:"widget-gallery-drag-handle";anchors.fill:parent;cursorShape:pressed ? Qt.ClosedHandCursor:Qt.OpenHandCursor
 onPressed:mouse=>win.beginGalleryMove(this,mouse.x,mouse.y)
 onPositionChanged:mouse=>{if(pressed)win.moveGallery(this,mouse.x,mouse.y)}
 onDoubleClicked:{win.galleryOffsetX=0;win.galleryOffsetY=0}}
'''
s=replace(s,"font.pixelSize:25;font.weight:Font.Bold;color:Theme.textPrimary;Layout.leftMargin:8}","font.pixelSize:25;font.weight:Font.Bold;color:Theme.textPrimary;Layout.leftMargin:8;"+move.replace('MouseArea{','MouseArea{id:galleryMoveLeft;',1).replace('this,','galleryMoveLeft,')+'}')
s=replace(s,"font.weight:Font.DemiBold;color:Theme.textPrimary;Layout.fillWidth:true}","font.weight:Font.DemiBold;color:Theme.textPrimary;Layout.fillWidth:true;"+move.replace('MouseArea{','MouseArea{id:galleryMoveRight;',1).replace('this,','galleryMoveRight,')+'}')
# A layout must allocate only the viewport, never the detached attached scrollbar.
s=replace(s,'       ListView{\n        id:list;Layout.fillWidth:true;Layout.fillHeight:true;', '       Item{\n        id:galleryViewport;objectName:"widget-gallery-viewport";Layout.fillWidth:true;Layout.fillHeight:true;clip:true\n       ListView{\n        id:list;anchors.fill:parent;anchors.rightMargin:22;')
s=replace(s,'model:root.filtered;ScrollBar.vertical:ScrollBar{}','model:root.filtered;ScrollBar.vertical:ScrollBar{id:galleryScrollbar;objectName:"widget-gallery-scrollbar";parent:galleryViewport;anchors.right:parent.right;anchors.top:parent.top;anchors.bottom:parent.bottom;width:12;padding:0;hoverEnabled:true;policy:ScrollBar.AsNeeded;minimumSize:0.08\n contentItem:Item{implicitWidth:12\n  Rectangle{objectName:"widget-gallery-scroll-thumb";anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter;width:galleryScrollbar.hovered || galleryScrollbar.pressed ? 8:5;height:parent.height;radius:width/2;color:Theme.ink(parent,true);opacity:galleryScrollbar.active || galleryScrollbar.hovered || galleryScrollbar.pressed ? .55:0\n   Behavior on width{NumberAnimation{duration:ShellMotion.effects(.6)}}\n   Behavior on opacity{NumberAnimation{duration:ShellMotion.effects(.6)}}\n  }\n }\n}')
s=replace(s,"       RowLayout{Layout.fillWidth:true\n        Text{Layout.fillWidth:true;text:I18n.tr('Click to add, or drag a widget onto your desktop.')", "       }\n       RowLayout{Layout.fillWidth:true\n        Text{Layout.fillWidth:true;text:I18n.tr('Click to add, or drag a widget onto your desktop.')")
# Existing PNG symbol; the clip removes asymmetric padding and isolated edge noise.
s=replace(s,"Text{anchors.centerIn:parent;text:I18n.tr('+');color:'white';font.pixelSize:20}",'''Image{objectName:"widget-add-symbol";x:(parent.width-width)/2;y:(parent.height-height)/2;width:14;height:14
 source:Quickshell.shellDir+'/assets/icons/settings-png/add.png';sourceSize:Qt.size(128,128);sourceClipRect:Qt.rect(37,36,49,48);fillMode:Image.PreserveAspectFit;smooth:true;mipmap:true}''')
write(p,s)

# A tiny visual lift for the gallery's Done action; do not resize its layout
# slot or hit target, and honor the system's reduced-motion preference.
p='ui/widgets/WidgetGallery.qml';s=read(p)
s=replace(s,';onClicked:WidgetState.closeGallery()}', ''';id:galleryDone;objectName:"widget-gallery-done";hoverEnabled:true
         onClicked:WidgetState.closeGallery()}''')
write(p,s)

p='ui/widgets/WidgetView.qml';s=read(p)
s=replace(s,'import QtQuick\n','import QtQuick\nimport Quickshell\n')
s=replace(s,'    layer.enabled:root.muted','''    readonly property bool galleryPreview:root.widgetData.id==='preview'
    readonly property real rasterDpr:Math.max(1,QsWindow.window?.screen?.devicePixelRatio || 1)
    property bool previewInView:true
    layer.enabled:root.muted || (root.galleryPreview && root.previewInView)
    layer.smooth:true
    // A single bilinear sample at 2x the final pixel grid averages four samples.
    layer.mipmap:!root.galleryPreview
    layer.textureSize:Qt.size(Math.max(1,root.galleryPreview ? 2*Math.round(width*root.scale*root.rasterDpr):Math.ceil(width*root.rasterDpr)),Math.max(1,root.galleryPreview ? 2*Math.round(height*root.scale*root.rasterDpr):Math.ceil(height*root.rasterDpr)))''')
write(p,s)
# A second low-resolution clock layer must not undo the gallery supersampling.
p='ui/widgets/types/PersonalClock.qml';s=read(p)
s=replace(s,'id:digits;anchors.fill:parent;', '''id:digits;anchors.fill:parent;renderType:Text.CurveRendering
    layer.smooth:true
    layer.textureSize:Qt.size(Math.max(1,Math.ceil(width*2*Math.max(1,QsWindow.window?.screen?.devicePixelRatio || 1))),Math.max(1,Math.ceil(height*2*Math.max(1,QsWindow.window?.screen?.devicePixelRatio || 1))));''')
write(p,s)
for p in (root/'ui/widgets/types').glob('*.qml'):
 s=p.read_text();s=s.replace('Text.NativeRendering','Text.CurveRendering').replace('Text.QtRendering','Text.CurveRendering');p.chmod(p.stat().st_mode|0o200);p.write_text(s)

# Recycled sections outside the gallery viewport need no high-resolution texture.
p='ui/widgets/WidgetGallery.qml'
s=replace(read(p),'WidgetView{transformOrigin:Item.TopLeft;',"""WidgetView{
               readonly property real previewTop:section.y+previews.y+tile.y-list.contentY
               previewInView:previewTop < list.height && previewTop+face.height > 0
               transformOrigin:Item.TopLeft;""")
write(p,s)

# Leave 12 design units between the artwork and title box even in the small tile.
p='ui/widgets/types/MediaWidget.qml'
s=replace(read(p),'artS: w.isSmall ? 110 :','artS: w.isSmall ? Math.max(1, Math.min(w.wr - 2*w.mx, w.hr - 60 - 15 - w.artY - 12)) :')
write(p,s)

# Hint the tiny weekday at its actual display resolution outside the scaled gallery.
p='ui/widgets/types/WorldClockWidget.qml'
s=read(p)
start=s.index('font.pixelSize: 12 * root.k')
s=s[:start]+s[start:].replace('renderType: Text.CurveRendering',"""renderType: root.widgetData?.id === "preview" ? Text.CurveRendering : Text.NativeRendering
                    font.hintingPreference: Font.PreferVerticalHinting""",1)
write(p,s)

# A custom card may be wide and shallow or tall and narrow. Keep artwork
# and controls scaled to both dimensions, even between preset breakpoints.
for kind in ('Media', 'Focus', 'Volume', 'Bluetooth', 'Battery'):
    path = f'ui/widgets/types/{kind}Widget.qml'
    obj = 'w' if kind == 'Media' else 'root'
    before = f'{obj}.isSmall ? {obj}.width / 202 : ({obj}.isMedium ? {obj}.height / 202 : {obj}.width / 446)'
    after = f'Math.max(.01, Math.min({obj}.width / ({obj}.isSmall ? 202 : 446), {obj}.height / ({obj}.isLarge ? 446 : 202)))'
    write(path,replace(read(path),before,after))
path='ui/widgets/types/CalendarWidget.qml'
write(path,replace(read(path),
    'root.isSmall ? root.width / 158 : (root.isMedium ? root.width / 338 : root.height / 354)',
    'Math.min(root.width / (root.isSmall ? 158 : root.isMedium ? 338 : 354), root.height / (root.isLarge ? 354 : 158))'))
path='ui/widgets/types/WeatherWidget.qml'
write(path,replace(read(path),'w.isLarge ? w.width / 358 :','w.isLarge ? Math.min(w.width, w.height) / 358 :'))

"""One compact music silhouette: round spinning cover, clock space and bars."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def edit(name,old,new,count=1):
 p=root/name;s=p.read_text()
 if s.count(old)!=count:raise ValueError(f'Media island anchor {name}: {old[:70]!r} ({s.count(old)})')
 p.chmod(p.stat().st_mode|0o200);p.write_text(s.replace(old,new))
name='rosa/overlays/IslandPill.qml'
edit(name,'import qs.rosa.services','import qs.rosa.services\nimport qs.services as Native')
edit(name,'    readonly property int inner: Math.max(12, pill.height - 8)','    readonly property bool compactMedia: pill.miniMedia && !pill.flashing && pill.kind !== "voice"\n    readonly property int inner: Math.max(12, pill.height - 8)')
edit(name,'pill.miniMedia ? Math.round(pill.inner + 14) : 0','pill.miniMedia ? Math.round(pill.inner + 8) : 0')
edit(name,'pill.coreW + pill.sideRoom * 2 + 24','pill.coreW + pill.sideRoom * 2 + (pill.compactMedia ? 14 : 24)')
p=root/name;s=p.read_text();a=s.index('        Item {\n            id: miniArt');b=s.index('        IslandBars {\n            id: miniBars',a)
s=s[:a]+'''        Item {
            id: miniArt
            anchors.left: parent.left
            anchors.leftMargin: pill.compactMedia ? 6 : 6
            anchors.verticalCenter: parent.verticalCenter
            width: pill.inner
            height: width
            opacity: pill.miniMedia ? 1 : 0
            visible: opacity > 0.01
            Behavior on opacity { NumberAnimation { duration:Motion.isleHideMs } }
            ClippingRectangle {
                id: record
                anchors.fill:parent
                opacity:pill.artVeil
                radius:width/2
                color:Colors.alpha(pill.mediaTint,0.28)
                RotationAnimator on rotation {
                    from:0;to:360;duration:14000;loops:Animation.Infinite
                    running:miniArt.visible && pill.miniMedia && !Native.SettingsPreferences.accessibility.reduceMotion
                    paused:running && (!Media.playing || Stage.gaming)
                }
                Image {
                    anchors.fill:parent
                    visible:Media.art!==""
                    source:Media.art
                    fillMode:Image.PreserveAspectCrop
                    asynchronous:true;cache:true;smooth:true;mipmap:true
                    sourceSize:Qt.size(96,96)
                }
                Text {
                    anchors.centerIn:parent;visible:Media.art===""
                    text:"󰎈";color:pill.mediaTint;font.family:Fonts.glyph
                    font.pixelSize:Math.max(8,parent.width*.6)
                }
                Rectangle {
                    anchors.centerIn:parent;width:3;height:width;radius:width/2
                    color:"#c0000000";border.width:.5;border.color:"#70ffffff"
                }
            }
        }

'''+s[b:];p.write_text(s)
a=s.index('        IslandBars {\n            id: miniBars');tail=s[a:].replace('anchors.rightMargin: 8','anchors.rightMargin: pill.compactMedia ? 6 : 8',1).replace('width: Math.round(pill.inner * 1.1)','width: pill.inner',1).replace('height: Math.round(pill.inner * 0.8)','height: Math.round(pill.inner * 0.8)',1);p.write_text(s[:a]+tail)
name='rosa/overlays/IslandWindow.qml'
edit(name,'target: win.hub.kind === "voice" ? pill.implicitWidth : Math.max(IslandConfig.s("pillMin"), pill.implicitWidth + 26)','target: win.hub.kind === "voice" || pill.compactMedia ? pill.implicitWidth : Math.max(IslandConfig.s("pillMin"), pill.implicitWidth + 26)')
edit(name,'win.hub.kind === "voice" ? pill.implicitWidth : Math.max(IslandConfig.s("pillMin"),pill.implicitWidth+26)','win.hub.kind === "voice" || pill.compactMedia ? pill.implicitWidth : Math.max(IslandConfig.s("pillMin"),pill.implicitWidth+26)')
# A single music capsule uses the same rectangle and height as the call state.
# Goo is only useful when joining separate activity bubbles.
edit(name,'visible: IslandConfig.s("goo") && count > 0 && !win.hub.voiceSide','visible: IslandConfig.s("goo") && count > 0 && !win.hub.voiceSide && !pill.compactMedia')
edit(name,'visible: !IslandConfig.s("goo") || goo.count <= 0 || win.hub.voiceSide','visible: !IslandConfig.s("goo") || goo.count <= 0 || win.hub.voiceSide || pill.compactMedia',count=3)

# The outside silhouette is stable. Only the bars respond to audio levels;
# border pulse and jelly must not make the black capsule look compressed.
edit(name,'IslandConfig.s("pulse") && win.hub.miniMedia && win.visible','IslandConfig.s("pulse") && win.hub.miniMedia && !pill.compactMedia && win.visible')
edit(name,'readonly property real jelly: IslandConfig.s("jelly")','readonly property real jelly: IslandConfig.s("jelly") && !pill.compactMedia')
edit(name,'visible: IslandConfig.s("glow") && aura.power > 0.005 && !win.hub.voiceSide','visible: IslandConfig.s("glow") && aura.power > 0.005 && !win.hub.voiceSide && !pill.compactMedia')

# Keep the configured height shared by music/call/idle. Guarantee breathing
# room at the screen edge for both collapsed and expanded presentations.
edit(name,'? Math.max(0, Math.round(\n                (BarConfig.s("barHeight", win.modelData.name)','? Math.max(4, Math.round(\n                (BarConfig.s("barHeight", win.modelData.name)')
# The call avatar already has vertical centering. Match its outer left inset
# to that same inset, without moving the centered clock or replacing icons.
edit('rosa/overlays/IslandPill.qml','VoiceView { id:voice; anchors.centerIn:parent; visible:pill.kind === "voice"; width:implicitWidth; height:implicitHeight }','VoiceView { id:voice; anchors.centerIn:parent; visible:pill.kind === "voice"; keepWave:pill.kind === "voice" && !!pill.Window.window?.visible; width:Math.max(24,pill.width-Math.max(0,pill.height-20)); height:Math.min(implicitHeight,pill.height) }')
# Retire side activities at the start of hiding, before the main capsule folds.
edit(name,'    readonly property bool privacyHandoff:', '''    readonly property bool sideActivitiesVisible:win.mine && win.wanted && !win.blocked
        && !idleVisibility.hideRequested && !IslandBus.locked && IslandConfig.s("enabled")
    onSideActivitiesVisibleChanged:Qt.callLater(function(){goo.requestSync()})
    readonly property bool privacyHandoff:''')
edit(name,'target: stage.minimalOn ? 1 : 0','target: win.sideActivitiesVisible && stage.minimalOn ? 1 : 0')
edit(name,'target: stage.leftOn ? 1 : 0','target: win.sideActivitiesVisible && stage.leftOn ? 1 : 0')
edit(name,'visible: stage.dotShow > 0.015','visible: win.sideActivitiesVisible && stage.dotShow > 0.015')
edit(name,'visible: stage.headDetach > 0.015','visible: win.sideActivitiesVisible && stage.headDetach > 0.015')
# Spread the now-playing palette across the audio bars without an extra render
# pass or animation clock. Bar heights still use the existing Cava stream.
name='rosa/overlays/IslandBars.qml';p=root/name;s=p.read_text()
s=s.replace('    property color tint: Colors.accent','''    property color tint: Colors.accent
    readonly property bool mediaGradient:IslandConfig.s("mediaGradient")
    readonly property color gradientEnd:IslandConfig.s("mediaGradientCustom") ? IslandConfig.s("mediaGradientEnd"):
        tint.hsvSaturation<.08 ? Qt.darker(tint,1.45):Qt.hsva((tint.hsvHue+.12)%1,Math.min(1,tint.hsvSaturation*1.05),Math.max(.45,tint.hsvValue*.85),tint.a)
    function barTint(index){
        if(!mediaGradient)return tint
        const t=count>1 ? index/(count-1):0
        return Qt.rgba(tint.r+(gradientEnd.r-tint.r)*t,tint.g+(gradientEnd.g-tint.g)*t,tint.b+(gradientEnd.b-tint.b)*t,tint.a+(gradientEnd.a-tint.a)*t)
    }''',1)
s=s.replace('            readonly property real v:', '            readonly property color columnTint:bars.barTint(index)\n            readonly property real v:',1)
s=s.replace('Qt.lighter(bars.tint, 1.18)','Qt.lighter(columnTint, bars.mediaGradient ? 1.35:1.18)').replace('Qt.darker(bars.tint, 1.12)','Qt.darker(columnTint, bars.mediaGradient ? 1.35:1.12)')
p.write_text(s)

"""Tahoe compact Control Center details, preserving the panel glass renderer."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'ui/topbar/statusarea/controlcenter/ControlCenter.qml'
s=p.read_text()
# Material correction also applies to already-reviewed compact layouts.
a=s.index('                    Rectangle {\n                        id: editPill') if '                    Rectangle {\n                        id: editPill' in s else -1
if a>=0:
    s=s[:a]+s[a:].replace('                    Rectangle {','                    BoxGlass {',1)
a=s.index('                        id: editPill');b=s.index('                        Text {',a)
section=s[a:b]
section=section.replace('color: Qt.rgba(1,1,1,0.10)','backdrop: ccBackdrop\n                        color: root.glassColor\n                        light: root.glassRimColor\n                        rimStrength: root.glassRimStrength').replace('color: "#40000000"','backdrop: ccBackdrop\n                        color: root.glassColor\n                        light: root.glassRimColor\n                        rimStrength: root.glassRimStrength')
section=section.replace('                        border.width: 1\n','').replace('                        border.color: "#30ffffff"\n','')
s=s[:a]+section+s[b:]
p.chmod(p.stat().st_mode|0o200);p.write_text(s)
if "// Tahoe compact control details v1" in s:
    sys.exit(0)
# The editor button inherits the panel tint instead of adding black pigment.
a=s.index('                        id: editPill');b=s.index('                    MouseArea {',a)
s=s[:a]+s[a:b].replace('color: "#40000000"','color: Qt.rgba(1,1,1,0.10)')+s[b:]
# Focus uses a two-line name and separate status, never an elided single line.
a=s.index('                                id: focusWidget');b=s.index('\n                    Repeater {',a)
section=s[a:b];x=section.index('                                CFText {');y=section.index('                                MouseArea {',x)
section=section[:x]+'''                                Column {
                                    anchors.left: focusCircle.right
                                    anchors.leftMargin: 9
                                    anchors.right: parent.right
                                    anchors.rightMargin: 10
                                    anchors.verticalCenter: parent.verticalCenter
                                    spacing: 0
                                    CFText {
                                        width: parent.width
                                        text: root.focusOn ? I18n.tr("Do Not Disturb"):I18n.tr("Focus")
                                        wrapMode: Text.WordWrap
                                        font.family: "SF Pro Text"
                                        font.pixelSize: 13
                                        font.weight: Font.DemiBold
                                        color: "#fff"
                                    }
                                    CFText {
                                        visible: root.focusOn
                                        text: I18n.tr("On")
                                        font.family: "SF Pro Text"
                                        font.pixelSize: 11
                                        color: "#bfffffff"
                                    }
                                }
'''+section[y:];s=s[:a]+section+s[b:]
# A standalone Bluetooth control has one glass disc, not nested discs.
a=s.index('                                id: btWidget');b=s.index('\n                    Repeater {',a)
section=s[a:b].replace('color: btWidget.enabled ? "#fff" : Qt.rgba(1,1,1,0.18)','color: "transparent"')
s=s[:a]+section+s[b:]
# No artwork is an empty translucent rounded placeholder, not a music app icon.
a=s.index('                                id: musicWidget');b=s.index('                                    Row {',a)
section=s[a:b]
section=section.replace('                                        source: root.musicArt','                                        source: root.musicArt\n                                        visible: root.musicArt.length > 0')
marker='                                    Column {\n                                        x: 12'
section=section.replace(marker,'''                                    Rectangle {
                                        x: 12; y: 12; width: 42; height: 42; radius: 11
                                        visible: root.musicArt.length === 0
                                        color: Qt.rgba(1,1,1,0.13)
                                    }
                                    Column {
                                        x: 12''',1)
section=section.replace('y: 66','y: root.musicArt.length > 0 ? 66 : 76',1)
s=s[:a]+section+s[b:]
p.chmod(p.stat().st_mode|0o200);p.write_text(s+"\n// Tahoe compact control details v1\n")

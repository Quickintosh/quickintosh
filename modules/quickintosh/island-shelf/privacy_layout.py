"""Privacy is inset in an empty capsule and moves outside only for real activity."""
from pathlib import Path

def transform(text):
 start=text.index('            readonly property point visualRight:',text.index('            id: privacy'))
 end=text.index('            readonly property bool cam:',start)
 visual=text[start:end]
 main=visual.replace('readonly property point visualRight:', 'readonly property point mainRight:')
 edge_start=main.index('                const edge=');edge_end=main.index('                const cx=',edge_start)
 main=main[:edge_start]+'                const edge=surface.x+surface.width;\n'+main[edge_end:]
 text=text[:end]+main+'''            readonly property bool hasActivity: win.hub.miniMedia || pill.compactMedia || pill.flashing || win.wide || win.seeking || stage.dotShow || stage.headDetach || !["", "clock"].includes(win.hub.kind)
            ShelfVisual.PrivacyPlacement {
                id: privacyPlacement
                active: privacy.hasActivity
                insideX: privacy.mainRight.x - privacy.width - 10
                outsideX: privacy.visualRight.x + 8
                insideY: privacy.mainRight.y - privacy.height / 2
                outsideY: privacy.visualRight.y - privacy.height / 2
            }
'''+text[end:]
 a=text.index('            x:Math.min(',text.index('            id: privacy'));b=text.index('            opacity:',a)
 text=text[:a]+'''            x: Math.min(win.width-width-4,Math.max(4,privacyPlacement.dotX+(1-win.privacyPhase)*14))
            y: privacyPlacement.dotY
'''+text[b:]
 a=text.index('            Rectangle {',text.index('            readonly property color hue:',text.index('            id: privacy')))
 text=text[:a]+'''            // This rim belongs only to the island indicator, never the corner dot.
            Rectangle {
                anchors.fill: parent
                anchors.margins: -1
                radius: width / 2
                color: "black"
                antialiasing: true
            }
'''+text[a:]
 return text

def integrate(root):
 root=Path(root);p=root/'rosa/overlays/IslandWindow.qml';p.write_text(transform(p.read_text()))
 q=root/'island-shelf/qmldir';q.write_text(q.read_text()+'\nPrivacyPlacement PrivacyPlacement.qml\n')

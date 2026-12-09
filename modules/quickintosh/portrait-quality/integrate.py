"""Unify account portraits and supersample other circular avatar crops."""
from pathlib import Path
import sys
root=Path(sys.argv[1]);here=Path(__file__).parent
(root/'components/CircularPortrait.qml').write_text((here/'CircularPortrait.qml').read_text())
p=root/'components/qmldir';s=p.read_text()
if 'CircularPortrait CircularPortrait.qml' not in s:p.write_text(s+'\nCircularPortrait CircularPortrait.qml\n')
p=root/'ui/topbar/notch/dashboard/ProfilePhotoModule.qml';s=p.read_text()
s=s.replace('import QtQuick.Effects','import qs.components')
a=s.index('        Item {\n            id: maskShape');b=s.index('\n        Text {',a)
s=s[:a]+'''        CircularPortrait {
            anchors.fill: parent
            source: root.avatarSource !== "" ? "file://" + root.avatarSource : ""
            visible: root.avatarSource !== ""
        }
''' + s[b:]
s=s.replace('        radius: width / 2','        radius: width / 2\n        antialiasing: true',1);p.write_text(s)
p=root/'ui/lockscreen/LockSurface.qml';s=p.read_text()
a=s.index('                id: avatarWrap');b=s.index('\n            }',a)
section=s[a:b]
section=section.replace('                CFClippingRect {','                Item {',1)
section=section.replace('                    radius: width / 2\n','',1)
section=section.replace('                    Image {','                    CircularPortrait {',1)
for line in ['                        fillMode: Image.PreserveAspectCrop\n','                        asynchronous: true\n','                        smooth: true\n','                        cache: true\n','                        sourceSize: Qt.size(width * (root.screen?.devicePixelRatio ?? 1), height * (root.screen?.devicePixelRatio ?? 1))\n']:
 section=section.replace(line,'',1)
section=section.replace('                        color: Qt.rgba(1, 1, 1, 0.14)','                        color: Qt.rgba(1, 1, 1, 0.14)\n                        radius: width/2\n                        antialiasing: true',1)
s=s[:a]+section+s[b:];p.write_text(s)
p=root/'ui/settings/pages/AccountPage.qml';s=p.read_text()
a=s.index('        CFClippingRect {');b=s.index('\n        CFText {',a)
section=s[a:b].replace('        CFClippingRect {','        Item {',1).replace('            radius: 44\n','',1)
section=section.replace('                color: Theme.fillControl','                color: Theme.fillControl\n                radius: width/2\n                antialiasing: true',1)
section=section.replace('            Image {','            CircularPortrait {',1)
for line in ['                fillMode: Image.PreserveAspectCrop\n','                asynchronous: true\n','                smooth: true\n','                sourceSize.width: 256\n']:
 section=section.replace(line,'',1)
s=s[:a]+section+s[b:];p.write_text(s)

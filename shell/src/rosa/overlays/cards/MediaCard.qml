import QtQuick
import "../../../island-shelf"
Item {
 id:root
 property color tint:"white"
 property var demo:({})
 property bool big:false
 readonly property Item hero:player.hero
 ShelfMedia{id:player;anchors.fill:parent;demo:root.demo}
}

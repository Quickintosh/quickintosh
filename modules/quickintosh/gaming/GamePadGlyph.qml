pragma ComponentBehavior: Bound
import QtQuick
import qs.services

Item {
    id:badge
    required property var device
    required property int code
    required property real unit
    property int prefix:-1
    property string caption:""
    readonly property bool paired:prefix>=0 && prefix!==code
    readonly property string label:caption || (code<0?"":Controllers.nameFor(code,device))
    readonly property real gap:Math.min(width*.07,28*unit)
    readonly property real side:Math.max(1,Math.min(height,99*unit,paired?(width-3*gap)/2:width))
    Accessible.role:Accessible.StaticText
    Accessible.name:(paired?Controllers.nameFor(prefix,device)+" + ":"")+label
    component Mark:Rectangle {
        required property int button
        required property string title
        height:badge.side
        anchors.verticalCenter:parent.verticalCenter
        width:Math.min(badge.paired?(badge.width-3*badge.gap)/2:badge.width,
                       Math.max(height,glyph.implicitWidth+height*.43))
        radius:height/2
        border.width:Math.max(1,Math.round(2*badge.unit))
        border.color:"#91b5c4d8"
        color:"#df080c14"
        ControllerGlyph {
            id:glyph
            anchors.fill:parent
            pixels:parent.height*(parent.button>=0 && parent.button<4?.55:parent.title.length>2?.31:.43)
            text:parent.title
            color:parent.button<0 || parent.button>3 ? "white":
                badge.device?.family==="PlayStation" || badge.device?.layout==="wheel" ?
                ["#85beff","#ff8481","#f9a8c8","#76e5ca"][parent.button]:
                badge.device?.family==="Nintendo"?"white":["#65e363","#ff6558","#54bbff","#ffdf49"][parent.button]
        }
    }
    Mark {
        id:first
        visible:badge.paired
        button:badge.prefix
        title:visible?Controllers.nameFor(button,badge.device):""
    }
    GameSymbol {
        visible:badge.paired
        anchors.verticalCenter:parent.verticalCenter
        iconName:"plus"
        x:first.width+badge.gap
        size:Math.round(badge.gap)
    }
    Mark {
        x:badge.paired?first.width+badge.gap*3:0
        button:badge.code
        title:badge.label
    }
}

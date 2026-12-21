pragma ComponentBehavior: Bound
import QtQuick

Rectangle {
    id:badge
    property string icon:"game"
    property string presence:""
    property string picture:""
    property var options:["game","moon","sun","coffee","music","image","cloud","camera","watch","play","volume","grid"]
    readonly property int position:Math.max(0,options.indexOf(icon))
    readonly property color tint:["#537df3","#8774e5","#fa994c","#e05e7b","#cb66bf","#12bda3",
        "#58b0e1","#a37df1","#7ebe57","#458eec","#e06a40","#559ba8"][position]
    radius:width/2
    height:width
    border.color:"#33ffffff"
    border.width:Math.max(1,width*.009)
    gradient:Gradient {
        GradientStop {position:0;color:Qt.lighter(badge.tint,1.13)}
        GradientStop {position:1;color:Qt.darker(badge.tint,1.85)}
    }
    GameSymbol {
        anchors.centerIn:parent
        size:Math.round(badge.width*.56)
        iconName:badge.options[badge.position]
    }
    Loader {
        anchors.fill:parent
        active:!!badge.picture && badge.visible
        sourceComponent:GameCover {
            radius:width/2
            picture:badge.picture
            symbol:badge.icon
            tint:badge.tint
            pixels:Math.min(384,Math.max(64,Math.round(width*1.5)))
        }
    }
    Rectangle {
        visible:!!badge.presence
        x:parent.width*.715;y:x
        width:parent.width*.293;height:width
        radius:width/2
        border.color:"#101922"
        border.width:Math.max(1.5,width*.098)
        color:badge.presence==="available"?"#6be1a2":badge.presence==="away"?"#f9c45a":badge.presence==="busy"?"#f67878":"#838e9f"
    }
}

pragma ComponentBehavior: Bound
import QtQuick

// Text is supplied by the page so the field and keyboard stay in the same
// focus context. All control legends are separate from the key labels.
Item {
    id: board
    property string value:""
    property string placeholder:"Buscar"
    property string accept:"Buscar"
    property string icon:"search"
    property string selection:"M"
    property bool numeric:false
    property bool lower:false
    property bool accent:false
    property bool narrow:width<670
    property int gap:9
    property int step:Math.floor((width-gap*9)/10)
    property int line:Math.min(66,Math.max(50,Math.round(width/11.5)))
    property var keys:accent?["ÁÀÂÃÄÉÈÊËÍ","ÌÎÏÓÒÔÕÖÚÙ","ÛÜÇÑÝÆØ"]:numeric?["1234567890","@#$%&*()-+","./_~:;!?"] : ["QWERTYUIOP","ASDFGHJKLÇ","ZXCVBNM"]
    readonly property real boardHeight: 111 + 5*line + 4*gap
    implicitHeight:boardHeight
    Rectangle {
        width:parent.width;height:73;radius:22
        color:"#12000000"
        border.width:1;border.color:"#74ffffff"
        Symbol {visible:board.icon!=="";name:board.icon;size:26;x:21;anchors.verticalCenter:parent.verticalCenter}
        ConsoleText {
            id: entry
            text:board.value||board.placeholder
            color:board.value?"white":"#c4c8d2"
            px:25;x:board.icon?66:23
            width:parent.width-x-61
            elide:Text.ElideLeft
            anchors.verticalCenter:parent.verticalCenter
            Rectangle {
                x:board.value?Math.min(parent.width,parent.contentWidth)+4:0
                width:3;height:32;radius:2;color:"#f8fafb";anchors.verticalCenter:parent.verticalCenter
            }
        }
        Symbol {visible:!!board.value;name:"delete";size:23;anchors.right:parent.right;anchors.rightMargin:24;anchors.verticalCenter:parent.verticalCenter}
    }
    component Key: Rectangle {
        id: key
        property string glyph:""
        property string label:""
        property bool highlighted:glyph?board.selection===glyph:board.selection===label
        property bool special:false
        property bool primary:false
        color: highlighted?"#ffffff":primary?"#32ffffff":special?"#0effffff":"#1affffff"
        border.color:highlighted?"white":primary?"#60ffffff":"#16ffffff"
        radius:14;height:board.line;width:board.step
        ConsoleText {
            text:key.label
            color:key.highlighted?"#151822":"white"
            anchors.centerIn:parent
            px:key.label.length>2?18:board.narrow?20:24
            weight:key.highlighted?Font.Bold:Font.Medium
            visible:!key.glyph
        }
        Symbol {visible:!!key.glyph;name:key.glyph;anchors.centerIn:parent;size:24;color:key.highlighted?"#11151c":"#e5e9f4"}
    }
    Column {
        anchors.horizontalCenter:parent.horizontalCenter
        y:109;spacing:board.gap
        Repeater {
            model:board.keys
            Row {
                id: letters
                required property int index
                required property string modelData
                anchors.horizontalCenter:parent.horizontalCenter
                spacing:board.gap
                Key {
                    visible:letters.index===2;glyph:"arrow-big-up";special:true
                    width:(board.step*(10-letters.modelData.length)+(9-letters.modelData.length-1)*board.gap)/2
                }
                Repeater {
                    model:letters.modelData.length
                    Key {required property int index;label:board.lower?letters.modelData[index].toLowerCase():letters.modelData[index]}
                }
                Key {
                    visible:letters.index===2;glyph:"delete";special:true
                    width:(board.step*(10-letters.modelData.length)+(9-letters.modelData.length-1)*board.gap)/2
                }
            }
        }
        Row {
            anchors.horizontalCenter:parent.horizontalCenter;spacing:board.gap
            Key {label:board.numeric?"ABC":"123";width:board.step*1.5+board.gap/2;special:true}
            Key {label:board.accent?"ABC":"ÀÁ";special:true}
            Key {glyph:"chevron-left";special:true}
            Key {label:"Espaço";width:board.step*4+board.gap*3}
            Key {glyph:"chevron-right";special:true}
            Key {glyph:"globe";width:board.step*1.5+board.gap/2;special:true}
        }
        Item {
            width:board.width;height:board.line
            ConsoleText {text:"Português (Brasil)";px:17;color:"#cbd0db";anchors.verticalCenter:parent.verticalCenter}
            Key {label:board.accept;primary:true;width:board.step*3+board.gap*2;anchors.right:parent.right}
        }
    }
}

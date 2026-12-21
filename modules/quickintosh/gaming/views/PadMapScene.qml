pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Shapes
import "ControllerMaps.js" as Maps
import "PadGeometry.js" as Geometry

Item {
    id:map
    readonly property var ui:parent.context
    readonly property var device:Maps.devices[ui.page]
    readonly property string layout:Maps.layout(device)
    readonly property var labels:Maps.map(Geometry.points(layout,false),device)
    readonly property var anchor:labels[ui.itemIndex]||labels[0]
    readonly property real span:width-2*ui.side
    readonly property var legends:({ps:["×","○","□","△","L1","R1"],nin:["B","A","Y","X","L","R"],
        cube:["A","B","X","Y","L","R"],joy:["1","2","3","4","5","6"]})[device[2]]||["A","B","X","Y","LB","RB"]
    readonly property bool playstation:device[2]==="ps"
    readonly property bool narrow:layout==="joyLeft"||layout==="joyRight"
    Atmosphere {picture:map.ui.art["1977170"].banner;amount:.53}
    Rectangle {
        anchors.fill:parent
        gradient:Gradient {
            orientation:Gradient.Horizontal
            GradientStop {position:0;color:"#b2080c12"}
            GradientStop {position:.5;color:"#142b4356"}
            GradientStop {position:1;color:"#a3090d16"}
        }
    }
    SectionHeader {
        ui:map.ui;title:"Controles"
        prevKey:map.legends[4];nextKey:map.legends[5]
        tabs:["Botões","Analógicos e gatilhos","Feedback","Perfis"]
        note:"Jogador 1";symbol:"gamepad-2"
    }
    ConsoleText {
        text:map.device[1]
        width:map.span;horizontalAlignment:Text.AlignHCenter
        x:map.ui.side;y:126;px:36;weight:Font.DemiBold
    }
    Item {
        id:field
        anchors.horizontalCenter:parent.horizontalCenter
        y:192;height:498
        width:Math.min(map.span,1366)
        readonly property real rim:Math.max(map.narrow?435:282,(width-photo.paintedWidth)*.5-130)
        readonly property real w:photo.paintedWidth
        readonly property real h:photo.paintedHeight
        readonly property real dx:(width-w)/2
        readonly property real dy:(height-h)/2
        Image {
            id:photo
            source:map.ui.resourcesModel.pads[map.device[0]]||""
            width:Math.min(parent.width-682,721)
            height:432;anchors.centerIn:parent
            fillMode:Image.PreserveAspectFit;mipmap:true
        }
        Repeater {
            model:photo.status===Image.Ready?map.labels:[]
            Item {
                id:callout
                required property var modelData
                required property int index
                readonly property var slot:modelData
                readonly property bool onRight:slot.rail[0]===1
                readonly property bool face:typeof slot.code==="number"&&slot.code>=0&&slot.code<=3&&!slot.custom
                readonly property real cx:field.dx+field.w*slot.x+(onRight?1:-1)*(face?field.w*.024:4)
                readonly property real cy:field.dy+field.h*slot.y+(face&&slot.code===2?5:0)
                readonly property real py:slot.place*field.height
                readonly property real px:onRight?field.width-field.rim:field.rim
                readonly property bool selected:index===map.ui.itemIndex
                readonly property real bend:Math.min(Math.abs(px-cx)*.48,Math.max(23,Math.abs(cy-py)))
                readonly property real x1:face?field.dx+field.w*[.86,.946,.84,.93][slot.code]:cx+(onRight?bend:-bend)
                readonly property real y1:face?cy+field.h*[.108,.01,.038,0][slot.code]:py
                readonly property real x2:face?Math.min(px-12,Math.max(x1+7,field.dx+field.w*.974)):x1
                readonly property real y2:face&&slot.code===2?cy+field.h*.14:y1
                anchors.fill:parent
                component Line: ShapePath {
                    fillColor:"transparent"
                    joinStyle:ShapePath.RoundJoin
                    startX:callout.cx;startY:callout.cy
                    PathLine {x:callout.x1;y:callout.y1}
                    PathLine {x:callout.face&&callout.slot.code===2?callout.x2-10:callout.x1;y:callout.y2}
                    PathLine {x:callout.x2;y:callout.y2}
                    PathLine {x:callout.face?callout.px-19:callout.px;y:callout.py}
                    PathLine {x:callout.px;y:callout.py}
                }
                Shape {
                    anchors.fill:parent
                    preferredRendererType:Shape.CurveRenderer
                    Line {strokeWidth:3;strokeColor:"#77091119"}
                    Line {strokeWidth:callout.selected?2.3:1.5;strokeColor:callout.selected?"white":"#b6cfdae7"}
                }
                Rectangle {
                    x:callout.cx-width/2;y:callout.cy-height/2
                    width:callout.selected?11:7;height:width;radius:width/2
                    border.color:"#c70a0d17";color:"white"
                }
                Rectangle {
                    id:pill
                    height:46
                    width:Math.max(134,tag.implicitWidth+31)
                    radius:height/2
                    x:callout.onRight?callout.px:callout.px-width
                    y:callout.py-height/2
                    color:callout.selected?"#f6f8fc":"#b71a2231"
                    border.color:callout.selected?"white":"#40e8f3fe"
                    FocusFrame {visible:callout.selected;space:5;corner:23;border.width:2}
                    Accessible.role:Accessible.Button
                    Accessible.focused:callout.selected
                    Accessible.name:callout.slot.key[1]+", "+callout.slot.key[2]
                    Accessible.onPressAction:map.ui.command("row",callout.index)
                    TapHandler {onTapped:map.ui.command("row",callout.index)}
                    Row {
                        id:tag
                        anchors.centerIn:parent;spacing:12
                        Rectangle {
                            width:glyph.face?29:Math.max(29,glyph.implicitWidth+13);height:29;radius:15
                            color:"#f1090d15"
                            ControllerGlyph {
                                id:glyph
                                text:callout.slot.key[0]
                                pixels:glyph.face?19:16
                                color:callout.slot.key[3]||"#f3f6f9"
                                anchors.fill:parent
                            }
                        }
                        ConsoleText {
                            text:callout.slot.key[1]
                            anchors.verticalCenter:parent.verticalCenter
                            px:19;weight:Font.DemiBold;color:callout.selected?"#0a0e14":"white"
                        }
                    }
                }
            }
        }
        Column {
            visible:photo.status===Image.Error||photo.source.toString()===""
            anchors.centerIn:parent;spacing:28
            Symbol {name:"gamepad-2";size:94;anchors.horizontalCenter:parent.horizontalCenter}
            ConsoleText {text:"Foto indisponível";px:30}
        }
    }
    Row {
        visible:!!map.anchor;anchors.horizontalCenter:parent.horizontalCenter
        y:727;spacing:19
        ConsoleText {text:map.anchor?.key[1]||"";px:22;color:"#d0d5df"}
        Symbol {name:"arrow-right";size:22;anchors.verticalCenter:parent.verticalCenter}
        ConsoleText {text:map.anchor?.key[2]||"";px:22;weight:Font.DemiBold}
    }
    ConsoleFooter {
        ui:map.ui
        extra:[[map.legends[2],"Detectar entrada"],[map.legends[3],"Testar"]]
        actions:[[map.legends[1],"Voltar"],[map.legends[0],"Configurar"]]
    }
}

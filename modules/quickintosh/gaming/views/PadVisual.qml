pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Shapes
import "PadPages.js" as Pads

Item {
    id:view
    required property var ui
    required property string kind
    property bool center:false
    property string product:"dualsense"
    property int countdown:15
    readonly property bool axes:["axes","circles","compare","zones"].includes(kind)
    readonly property bool triggers:kind==="triggers"||kind==="motors"
    readonly property bool graph:kind==="curve"||kind==="sensor"
    readonly property bool single:kind==="button"||kind==="combo"
    readonly property var colors:["#78b7ff","#b1a4ff","#ffa9da","#ff9080","#ffc76b","#73e2b0","#f4f6fa"]
    readonly property color tone:colors[ui.itemIndex%colors.length]||colors[0]
    Image {
        visible:view.kind==="product"||view.kind==="light"
        x:view.center?(parent.width-width)/2:0
        width:view.height*1.52;height:view.height
        fillMode:Image.PreserveAspectFit
        source:visible?view.ui.resourcesModel.pads[view.product]||"":""
        mipmap:true
        Row {
            visible:view.kind==="light"
            anchors.horizontalCenter:parent.horizontalCenter;y:parent.height*.31;spacing:6
            Repeater {
                model:5
                Rectangle {
                    required property int index
                    width:6;height:4;radius:2
                    color:index===2?view.tone:"#55505965"
                }
            }
        }
    }
    Row {
        visible:view.kind==="pair"
        spacing:43;x:view.center?(parent.width-width)/2:0
        Repeater {
            model:["dualsense","xbox"]
            Image {
                required property string modelData
                width:256;height:176;fillMode:Image.PreserveAspectFit;mipmap:true
                source:view.kind==="pair"?view.ui.resourcesModel.pads[modelData]:""
            }
        }
    }
    Cover {
        visible:view.kind==="game"
        file:visible?view.ui.art["1551360"].capsule:""
        width:407;height:190;corner:20
        x:view.center?(parent.width-width)/2:0
    }
    Row {
        visible:view.axes
        x:view.center?(parent.width-width)/2:0;spacing:61
        Repeater {
            model:view.axes?2:0
            Column {
                id:axis
                required property int index
                readonly property bool centerTest:["calibCenter","drift"].includes(view.ui.page)
                readonly property bool compare:view.kind==="compare"
                spacing:17
                Rectangle {
                    width:168;height:168;radius:84;color:"#28050c16"
                    border.color:"#99e0e7f6";border.width:2
                    Rectangle {anchors.centerIn:parent;width:parent.width-6;height:1;color:"#36d7e9fe"}
                    Rectangle {anchors.centerIn:parent;height:parent.height-6;width:1;color:"#36d7e9fe"}
                    Rectangle {
                        anchors.centerIn:parent;width:view.kind==="zones"?46:29;height:width;radius:width/2
                        color:"#1ebfe7ff";border.color:"#6ec8ddec"
                    }
                    Repeater {
                        model:view.kind==="circles"?32:0
                        Rectangle {
                            required property int index
                            width:10;height:10;radius:5
                            x:79+Math.cos(index*Math.PI/16)*(74+Math.sin(index*14)*2)
                            y:79+Math.sin(index*Math.PI/16)*(74+Math.sin(index*14)*2)
                            color:index<(axis.index?25:30)?"#7ee8c6":"#435265"
                        }
                    }
                    Rectangle {
                        width:18;height:18;radius:9;color:axis.index?"#92dfd0":"white"
                        x:75+(axis.centerTest?axis.index?-2:2:view.kind==="circles"?62:axis.index?axis.compare?34:-20:40)
                        y:75+(axis.centerTest?0:view.kind==="circles"?-39:axis.index?axis.compare?-29:19:-33)
                    }
                }
                ConsoleText {
                    anchors.horizontalCenter:parent.horizontalCenter;px:19;color:"#dce5f3"
                    text:axis.compare?axis.index?"Processado":"Bruto":axis.index?"Direito":"Esquerdo"
                }
            }
        }
    }
    Column {
        width:473;visible:view.triggers;spacing:23
        x:view.center?(parent.width-width)/2:0
        Repeater {
            model:view.triggers?["L2","R2"]:[]
            Item {
                required property string modelData
                required property int index
                width:473;height:57
                ConsoleText {text:view.kind==="motors"?parent.index?"Agudo":"Grave":parent.modelData;px:20}
                ConsoleText {text:parent.index?"35%":"68%";anchors.right:parent.right;px:19}
                PlayBar {width:parent.width;progress:parent.index?.35:.68;numbers:false;y:32;tone:"#bbe5ff"}
            }
        }
    }
    MetricTrace {
        visible:view.kind==="sensor";width:451;height:177
        x:view.center?(parent.width-width)/2:0
        samples:[10,11,10,9,10,16,18,21,17,16,12,6,7,8,10,10,13,10,12,14,13,11,9,9,11,11];maxValue:30
    }
    Item {
        visible:view.kind==="curve";width:396;height:166
        Repeater {
            model:5
            Item {
                required property int index
                Rectangle {x:parent.index*99;width:1;height:166;color:"#3cffffff"}
                Rectangle {y:parent.index*41.5;width:396;height:1;color:"#3cffffff"}
            }
        }
        Shape {
            anchors.fill:parent
            preferredRendererType:Shape.CurveRenderer
            ShapePath {
                startX:0;startY:166;fillColor:"transparent";strokeWidth:1.5;strokeColor:"#b8ccdaed"
                strokeStyle:ShapePath.DashLine
                PathLine {x:396;y:0}
            }
            ShapePath {
                startX:0;startY:166;fillColor:"transparent";strokeWidth:4;strokeColor:"#8de2fb"
                PathCubic {control1X:133;control1Y:158;control2X:280;control2Y:74;x:396;y:0}
            }
        }
        Repeater {
            model:[.12,.34,.67]
            Rectangle {
                required property int index
                required property real modelData
                x:99*(index+1)-7;y:(1-modelData)*166-7;width:14;height:14;radius:7
            }
        }
    }
    Rectangle {
        visible:view.kind==="touch";width:427;height:171;radius:32
        color:"#25061021";border.color:"#8dffffff";border.width:2
        Repeater {
            model:2
            Rectangle {
                required property int index
                width:56;height:56;radius:28;x:index?215:133;y:index?57:69
                color:"#3787d9ff";border.color:"#91dfff"
                Rectangle {anchors.centerIn:parent;width:18;height:18;radius:9}
            }
        }
    }
    Row {
        visible:view.single;x:view.center?(parent.width-width)/2:0;spacing:21
        Repeater {
            model:view.single?view.kind==="combo"?["⌂","+","□"]:["×"]:[]
            Rectangle {
                required property string modelData
                width:modelData==="+"?40:102;height:102;radius:51
                color:modelData==="+"?"transparent":"#d90c101b"
                border.color:modelData==="+"?"transparent":"#a5bbd2eb";border.width:2
                ConsoleText {
                    text:parent.modelData;px:parent.modelData==="×"?69:42;weight:Font.Medium
                    color:parent.modelData==="×"?"#96ccff":parent.modelData==="□"?"#ffc6e5":"white";anchors.centerIn:parent
                }
            }
        }
    }
    ConsoleText {
        visible:view.kind==="countdown"
        text:view.countdown+" s";px:70;weight:Font.DemiBold
        x:view.center?(parent.width-width)/2:0
    }
    Symbol {
        name:({search:"radar",generic:"gamepad-2",unplug:"unplug",undo:"undo-2",lock:"shield-check",
            report:"file-check-2",history:"history"})[view.kind]||""
        visible:!!name
        x:view.center?(parent.width-width)/2:0
        size:70;color:"#cfe8ff"
        RotationAnimator on rotation {running:view.kind==="search"&&view.ui.motion;from:0;to:360;duration:2400;loops:Animation.Infinite}
    }
}

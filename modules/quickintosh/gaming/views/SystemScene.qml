pragma ComponentBehavior: Bound
import QtQuick
import "SystemPages.js" as Settings

Item {
    id:system
    readonly property var ui:parent.context
    readonly property string page:ui.page
    readonly property bool main:page==="settings"
    readonly property var spec:Settings.pages[page]
    readonly property var dialog:Settings.actions[page]
    readonly property var form:Settings.entry[page]
    readonly property var category:Settings.categories[ui.itemIndex]||Settings.categories[0]
    readonly property bool safe:page==="safeArea"
    readonly property bool test:page==="focusTest"
    readonly property bool preview:page==="appearance" || page==="motion"
    readonly property bool screen:["display","monitors","resolution","color","keepDisplay"].includes(page)
    readonly property bool graph:page==="performanceMode"||page==="micTest"
    readonly property bool keyboard:!!form
    readonly property bool leaf:page==="about"||page==="enterGaming"
    readonly property real side:ui.side
    readonly property string gameId:screen?"1977170":preview?"383870":keyboard?"683320":"384190"
    Atmosphere {
        picture:system.ui.art[system.gameId].banner;amount:system.page==="locked"?.2:.72
    }
    Rectangle {anchors.fill:parent;color:system.main?"#21101e2e":"#38050a13"}
    Component {
        id:product
        Image {
            source:system.ui.resourcesModel.pads.dualsense
            fillMode:Image.PreserveAspectFit;mipmap:true
            horizontalAlignment:Image.AlignLeft
        }
    }
    Component {
        id:logo
        Image {
            source:system.ui.resourcesModel.leaf
            fillMode:Image.PreserveAspectFit
            horizontalAlignment:system.dialog?Image.AlignHCenter:Image.AlignLeft
        }
    }
    Component {
        id:tv
        Item {
            Rectangle {
                width:403;height:230;radius:13;border.width:6;color:"#080b11";border.color:"#99a7afbc"
                x:system.dialog?(parent.width-width)/2:0
                Cover {file:system.ui.art[system.gameId].banner;x:7;y:7;width:parent.width-14;height:parent.height-14;corner:7}
                Rectangle {
                    anchors.centerIn:parent
                    visible:system.page==="monitors"
                    width:60;height:60;radius:30;color:"#c7070c11"
                    ConsoleText {text:"1";px:37;anchors.centerIn:parent}
                }
                Rectangle {
                    x:(parent.width-width)/2;y:parent.height;width:87;height:11
                    color:"#99a7afbc"
                    Rectangle {y:10;width:166;x:-40;height:5;radius:3;color:parent.color}
                }
            }
        }
    }
    Component {
        id:reading
        Item {
            Rectangle {
                width:425;height:95;radius:19
                color:"#080a10";border.color:"white";border.width:4
                Row {
                    x:32;spacing:24;anchors.verticalCenter:parent.verticalCenter
                    ConsoleText {text:"Aa";px:47;weight:Font.DemiBold}
                    ConsoleText {text:"Exemplo de foco";px:30;weight:Font.DemiBold;anchors.verticalCenter:parent.verticalCenter}
                }
            }
        }
    }
    Component {
        id:trace
        Item {
            MetricTrace {
                width:456;height:142;maxValue:32
                x:system.dialog?(parent.width-width)/2:0
                samples:system.page==="micTest"?[1,2,15,21,10,23,8,10,2,6,15,23,17,24,16,11,1,0]:
                    [15,17,18,19,16,16,14,17,16,18,18,17,17,16,15,13,16,17,18,16]
            }
        }
    }
    FeaturePage {
        visible:system.main||!!system.spec||!!system.dialog
        anchors.fill:parent;ui:system.ui
        parentTitle:system.main?"QuickGaming":"Ajustes"
        showHeader:system.page!=="locked"&&system.page!=="enterGaming"
        showFooter:system.page!=="locked"
        centered:!!system.dialog
        title:system.main?"Ajustes":system.spec?.[0]||system.dialog?.[1]||""
        icon:system.main?system.category[0]:system.spec?.[1]||system.dialog?.[0]||""
        description:system.main?system.category[3]:system.spec?.[2]||system.dialog?.[2]||""
        fields:system.main?Settings.categories.map(c=>[c[0],c[1],"",c[2]]):system.spec?.[3]||[]
        note:system.main?"Pedro":"QuickGaming"
        actions:system.dialog?.[3]?[[system.dialog[3]]].concat(system.dialog[5]?[[system.dialog[5]]]:[]):[]
        visual:system.main&&system.ui.itemIndex===0?product:system.screen||system.preview?tv:
            system.leaf?logo:system.graph?trace:system.page==="reading"||system.page==="accessibility"?reading:null
        visualHeight:system.main?269:system.screen||system.preview?267:system.graph?147:system.leaf?133:111
        extra:system.main?[["X","Perfil"],["Y","Buscar"]]:system.page==="originPriority"?[["X","Mover"]]:
            system.page==="display"?[["Y","Ajustar à TV"]]:[]
    }
    Column {
        visible:system.keyboard
        width:946;anchors.horizontalCenter:parent.horizontalCenter;y:119;spacing:31
        ConsoleText {text:system.form?.[0]||"";px:44;weight:Font.DemiBold}
        EntryBoard {
            width:parent.width
            icon:system.page==="wifiPassword"?"lock-keyhole":"text-cursor"
            value:system.form?.[1]||""
            accept:system.form?.[2]||""
            numeric:system.page==="typeNumber"
            accent:system.page==="typeAccent"
            selection:numeric?"3":accent?"Ã":"A"
        }
    }
    Item {
        visible:system.test
        anchors.fill:parent
        Column {
            anchors.centerIn:parent;spacing:42
            ConsoleText {text:"Mova o foco";px:47;weight:Font.DemiBold;anchors.horizontalCenter:parent.horizontalCenter}
            Grid {
                columns:4;spacing:28
                Repeater {
                    model:["gamepad-2","music","image","tv","volume-2","star","bell","user-round"]
                    Rectangle {
                        required property int index
                        required property string modelData
                        width:176;height:131;radius:20;color:"#1cffffff"
                        Symbol {anchors.centerIn:parent;name:parent.modelData;size:39}
                        FocusFrame {visible:parent.index===system.ui.itemIndex}
                    }
                }
            }
        }
    }
    Item {
        visible:system.safe;anchors.fill:parent
        readonly property real scaleValue:system.ui.preferences["safeArea.scale"]??96
        Rectangle {
            anchors.centerIn:parent
            width:parent.width*parent.scaleValue*.01;height:parent.height*parent.scaleValue*.01
            color:"transparent";border.width:2;border.color:"#a2ffffff"
            Repeater {
                model:4
                Item {
                    required property int index
                    x:index===0||index===3?0:parent.width-57;y:index>1?parent.height-57:0
                    rotation:index*90;width:57;height:57
                    Rectangle {width:57;height:7}
                    Rectangle {width:7;height:57}
                }
            }
        }
        Column {
            anchors.centerIn:parent;spacing:27
            ConsoleText {text:"Ajustar à TV";px:48;weight:Font.DemiBold;anchors.horizontalCenter:parent.horizontalCenter}
            ConsoleText {text:"Ajuste até enxergar os quatro cantos.";px:24}
            Row {
                anchors.horizontalCenter:parent.horizontalCenter;spacing:47
                Symbol {name:"chevron-left";anchors.verticalCenter:parent.verticalCenter}
                ConsoleText {text:parent.parent.parent.scaleValue+"%";px:62;weight:Font.DemiBold}
                Symbol {name:"chevron-right";anchors.verticalCenter:parent.verticalCenter}
            }
        }
    }
    ConsoleFooter {
        visible:system.keyboard||system.safe||system.test
        ui:system.ui
        extra:system.keyboard?[["X","Apagar"],["Y","Maiúsculas"],["LB","Acentos"],["RB","Símbolos"]]:[["X","Restaurar"]]
        actions:[["B","Voltar"],["A",system.keyboard?"Digitar":"Confirmar"]]
    }
}

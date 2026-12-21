pragma ComponentBehavior: Bound
import QtQuick
import "PadPages.js" as Pads
import "ControllerMaps.js" as Maps

Item {
    id:panel
    readonly property var ui:parent.context
    readonly property string page:ui.page
    readonly property var spec:Pads.pages[page]
    readonly property var dialog:Pads.actions[page]
    readonly property var entry:Pads.entry[page]
    readonly property string type:spec?.[2]||dialog?.[2]||""
    readonly property bool main:["controllers","padOrder","padDriver"].includes(page)
    readonly property bool setup:!!Pads.setup(page)
    readonly property bool light:page==="padColor"
    readonly property bool radial:page==="radial"
    readonly property bool models:page==="padModels"
    readonly property var photos:Object.keys(Maps.devices)
    readonly property real side:ui.side
    readonly property int tab:Pads.sections.indexOf(page)
    readonly property int start:Math.floor(ui.itemIndex/8)*8
    Atmosphere {picture:panel.ui.art[panel.type==="game"?"1551360":"1977170"].banner;amount:.55}
    Rectangle {anchors.fill:parent;color:"#36060912"}
    Component {
        id:visual
        PadVisual {ui:panel.ui;kind:panel.type;center:!!panel.dialog;product:panel.setup?"xbox":"dualsense"}
    }
    FeaturePage {
        anchors.fill:parent;visible:!!panel.spec||!!panel.dialog
        ui:panel.ui
        visual:panel.type?visual:null
        visualHeight:Pads.visualHeight(panel.type)
        compact:panel.type==="product"&&!panel.dialog
        title:panel.spec?.[0]||panel.dialog?.[0]||""
        description:panel.spec?.[1]||panel.dialog?.[1]||""
        fields:panel.spec?.[3]||[]
        actions:panel.dialog?[[panel.dialog[3]]].concat(panel.dialog[5]?[[panel.dialog[5]]]:[]):[]
        centered:!!panel.dialog
        parentTitle:panel.page==="padDetail"?"Controles e jogadores":"Controles"
        showHeader:panel.tab<0
        note:panel.page==="noPads"?"QuickGaming":"Jogador 1"
        extra:panel.page==="padDetail"?[["X","Identificar"],["Y","Formato"]]:
              panel.page==="remap"?[["X","Detectar"],["Y","Restaurar"]]:
              panel.page==="padVibration"||panel.page==="rumbleTest"?[["X","Testar"],["Y","Parar"]]:[]
    }
    SectionHeader {
        visible:panel.tab>=0
        title:"Controles";tabs:Pads.tabs;selected:panel.tab;ui:panel.ui
        note:"Jogador 1";symbol:"gamepad-2"
    }
    Loader {anchors.fill:parent;active:panel.main;sourceComponent:Players {ui:panel.ui}}
    Loader {anchors.fill:parent;active:panel.setup;sourceComponent:SetupSteps {ui:panel.ui}}
    SectionHeader {
        visible:panel.models||panel.light||panel.radial||!!panel.entry
        title:"Controles";ui:panel.ui
        note:panel.models?Math.floor(panel.start/8+1)+" de 3":"Jogador 1"
    }
    Column {
        visible:!!panel.entry;spacing:24
        width:966;anchors.horizontalCenter:parent.horizontalCenter;y:146
        ConsoleText {text:panel.entry?.[0]||"";px:47;weight:Font.DemiBold}
        EntryBoard {
            width:parent.width;value:panel.entry?.[1]||""
            icon:"pencil";accept:panel.entry?.[2]||"";selection:"A"
        }
    }
    Item {
        visible:panel.models;anchors.fill:parent
        ConsoleText {x:panel.side;y:134;text:"Escolha o modelo";px:49;weight:Font.DemiBold}
        Grid {
            x:panel.side;y:238;spacing:26;columns:4
            Repeater {
                model:panel.models?panel.photos.slice(panel.start,panel.start+8):[]
                Rectangle {
                    required property int index
                    required property string modelData
                    readonly property var item:Maps.devices[modelData]
                    width:(panel.width-2*panel.side-78)/4;height:246;radius:23;color:"#12ffffff"
                    Image {
                        source:panel.ui.resourcesModel.pads[parent.item[0]]||""
                        y:23;width:parent.width-78;height:153
                        anchors.horizontalCenter:parent.horizontalCenter;mipmap:true
                        fillMode:Image.PreserveAspectFit
                    }
                    ConsoleText {
                        text:parent.item[1];px:19;weight:Font.DemiBold
                        width:parent.width-22;horizontalAlignment:Text.AlignHCenter
                        anchors.horizontalCenter:parent.horizontalCenter;y:199
                    }
                    FocusFrame {visible:parent.index+panel.start===panel.ui.itemIndex}
                    TapHandler {onTapped:panel.ui.command("row",parent.index+panel.start)}
                }
            }
        }
    }
    Column {
        visible:panel.light
        anchors.horizontalCenter:parent.horizontalCenter;y:155;spacing:32
        ConsoleText {text:"Cor de iluminação";px:44;weight:Font.DemiBold;anchors.horizontalCenter:parent.horizontalCenter}
        PadVisual {id:led;kind:panel.light?"light":"";center:true;ui:panel.ui;width:parent.width;height:310}
        Row {
            spacing:33;anchors.horizontalCenter:parent.horizontalCenter
            Repeater {
                model:led.colors
                Rectangle {
                    required property color modelData
                    required property int index
                    width:65;height:65;radius:33;color:modelData
                    FocusFrame {visible:parent.index===panel.ui.itemIndex;corner:33}
                    TapHandler {onTapped:panel.ui.command("row",parent.index)}
                }
            }
        }
        ConsoleText {
            text:["Azul","Lilás","Rosa","Coral","Âmbar","Verde","Branco"][panel.ui.itemIndex]||""
            anchors.horizontalCenter:parent.horizontalCenter;px:24;weight:Font.DemiBold
        }
    }
    Item {
        visible:panel.radial;anchors.centerIn:parent
        width:554;height:554
        readonly property var items:[["history","Salvar replay"],["camera","Captura"],["music","Música"],["mic","Microfone"],
                                     ["users-round","Amigos"],["download","Downloads"],["bell","Avisos"],["trophy","Conquistas"]]
        Rectangle {anchors.fill:parent;radius:277;color:"#22030711";border.color:"#1cffffff"}
        ConsoleText {
            anchors.centerIn:parent;px:30;weight:Font.DemiBold
            text:parent.items[panel.ui.itemIndex]?.[1]||""
        }
        Repeater {
            model:panel.radial?parent.items:[]
            Rectangle {
                required property var modelData
                required property int index
                readonly property bool chosen:index===panel.ui.itemIndex
                width:102;height:102;radius:51
                x:226+Math.sin(index*Math.PI/4)*211;y:226-Math.cos(index*Math.PI/4)*211
                color:chosen?"white":"#1cffffff"
                Symbol {anchors.centerIn:parent;name:parent.modelData[0];size:36;color:parent.chosen?"#10131f":"white"}
                FocusFrame {visible:parent.chosen;corner:51}
                TapHandler {onTapped:panel.ui.command("row",parent.index)}
            }
        }
    }
    ConsoleFooter {
        visible:panel.light||panel.models||panel.radial||!!panel.entry
        ui:panel.ui
        extra:panel.models?[["LB","Anterior"],["RB","Próxima"]]:panel.entry?[["X","Apagar"],["Y","Maiúsculas"]]:[]
        actions:[["B","Voltar"],["A",panel.light?"Aplicar":panel.radial?"Executar":panel.entry?"Digitar":"Selecionar"]]
    }
}

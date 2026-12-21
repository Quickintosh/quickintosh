pragma ComponentBehavior: Bound
import QtQuick
import "PadPages.js" as Pads

Item {
    id:setup
    required property var ui
    readonly property int step:Pads.setup(ui.page)
    readonly property var info:Pads.steps[step-1]||[]
    readonly property string type:["product","product","button","axes","triggers","motors","product","product","product"][step-1]||"product"
    readonly property var choices:step===2?["Assimétrico","Simétrico"]:step===7?["Padrão","Corrida","Uma mão"]:step===8?["Somente no QuickGaming","Também no desktop"]:[]
    SectionHeader {ui:setup.ui;title:"Configurar controle";showSession:false;note:setup.step+" de 9"}
    Row {
        x:setup.ui.side;y:137;spacing:10
        Repeater {
            model:9
            Rectangle {
                required property int index
                width:(setup.width-2*setup.ui.side-80)/9;height:5;radius:3
                color:index<setup.step?"white":"#35ffffff"
            }
        }
    }
    PadVisual {
        ui:setup.ui;kind:setup.type;center:true
        width:parent.width
        height:kind==="product"?254:Pads.visualHeight(kind)
        y:324-height/2
        product:setup.step===2&&setup.ui.itemIndex===1?"dualsense":"xbox"
    }
    Column {
        anchors.horizontalCenter:parent.horizontalCenter
        y:483;spacing:16
        ConsoleText {
            text:setup.info[0]||"";px:47;weight:Font.DemiBold
            anchors.horizontalCenter:parent.horizontalCenter
        }
        ConsoleText {
            width:752;text:setup.info[1]||"";px:22;color:"#d4dfeb"
            wrapMode:Text.WordWrap;horizontalAlignment:Text.AlignHCenter;lineHeight:1.24
        }
        Row {
            visible:setup.choices.length>0;spacing:16
            anchors.horizontalCenter:parent.horizontalCenter
            Repeater {
                model:setup.choices
                ConsoleAction {
                    required property int index
                    required property string modelData
                    title:modelData;primary:setup.ui.itemIndex===index;ring:primary;mini:true
                    TapHandler {onTapped:setup.ui.command("row",parent.index)}
                }
            }
        }
        ConsoleText {
            visible:!setup.choices.length
            text:setup.info[2]||"";px:20;weight:Font.DemiBold
            anchors.horizontalCenter:parent.horizontalCenter
        }
    }
    ConsoleFooter {
        ui:setup.ui
        extra:setup.step===9?[["X","Recomeçar"],["Y","Cancelar"]]:
            [["X",setup.step===6?"Testar vibração":"Recomeçar"],["Y","Pular"],["☰","Cancelar"]]
        actions:[["B","Voltar"],["A",setup.step===9?"Salvar":"Continuar"]]
    }
}

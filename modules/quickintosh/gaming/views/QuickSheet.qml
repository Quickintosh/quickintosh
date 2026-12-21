pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: root
    readonly property var ui: parent.context
    readonly property string page: ui.page
    readonly property bool downloads: page==="inGameDownloads"
    readonly property bool sound: page==="mix"
    readonly property bool settings: page==="quickSettings"
    readonly property bool controls: page==="pads"
    readonly property string heading: downloads?"Downloads":sound?"Áudio":controls?"Controles":"Ajustes rápidos"
    readonly property real margin:ui.side
    Item {
        x:parent.width-root.margin-543
        y:152;width:543
        ConsoleText {text:root.heading;px:44;weight:Font.DemiBold}
        Row {
            visible:root.downloads
            y:14;spacing:10;anchors.right:parent.right
            Symbol {name:"download";size:21;anchors.verticalCenter:parent.verticalCenter}
            ConsoleText {text:"26,4 MB/s";px:20}
        }
        GameJobs {visible:root.downloads;y:98;ui:root.ui;small:true;width:parent.width}
        Row {
            visible:root.downloads;y:593;spacing:12
            Symbol {name:"gamepad-2";size:25;color:"#80e5b0";anchors.verticalCenter:parent.verticalCenter}
            ConsoleText {text:"Downloads durante a partida ativados";px:18;color:"#ccded9"}
        }
        Column {
            visible:root.sound;width:parent.width;y:82;spacing:25
            Repeater {
                model:[["volume-2","Volume geral",72],["gamepad-2",root.ui.label,86],["music-2","Música",42],["mic","Conversa de voz",76]]
                Item {
                    id:level
                    required property var modelData
                    required property int index
                    height:62;width:543
                    Row {
                        spacing:13
                        Symbol {name:level.modelData[0];size:24;anchors.verticalCenter:parent.verticalCenter}
                        ConsoleText {text:level.modelData[1];px:22}
                    }
                    ConsoleText {text:level.modelData[2]+"%";anchors.right:parent.right;px:21;color:level.index===2?"white":"#d2d7df"}
                    PlayBar {
                        y:38;width:parent.width;progress:level.modelData[2]*.01;numbers:false
                        tone:level.index===2?"white":"#b3bbc9";focused:level.index===2
                    }
                    Rectangle {visible:level.index===2;anchors.fill:parent;anchors.margins:-18;radius:17;color:"#0cffffff";border.color:"white";border.width:2}
                }
            }
            StreamList {
                width:543;compact:true;selected:-1;lineHeight:56
                rows:[["headphones","Saída","Fones USB"],["sliders-vertical","Equalizador","Pessoal"],["mic-off","Silenciar microfone","-"]]
            }
        }
        Column {
            visible:root.settings
            spacing:24
            y:93;width:543
            Item {
                width:parent.width;height:64
                Row {spacing:13;Symbol {name:"sun";size:27} ConsoleText {text:"Brilho";px:22}}
                ConsoleText {text:"68%";px:20;anchors.right:parent.right}
                PlayBar {width:parent.width;y:38;progress:.68;numbers:false;focused:true}
            }
            StreamList {
                width:parent.width;selected:-1;compact:true;lineHeight:56
                rows:[["gamepad-2","Controles","1 conectado"],["volume-2","Áudio","72%"],["wifi","Wi-Fi","Casa"],["bluetooth","Bluetooth","DualSense"],
                    ["chart-no-axes-combined","Desempenho","Equilibrado"],["moon","Não Perturbe","-"],["settings","Todos os ajustes",""]]
            }
        }
        Column {
            visible:root.controls
            y:77;width:543;spacing:17
            Image {width:282;height:176;anchors.horizontalCenter:parent.horizontalCenter;fillMode:Image.PreserveAspectFit;source:root.ui.resourcesModel.pads.dualsense}
            ConsoleText {text:"DualSense";px:30;weight:Font.DemiBold;anchors.horizontalCenter:parent.horizontalCenter}
            Row {
                spacing:12;anchors.horizontalCenter:parent.horizontalCenter
                Symbol {name:"battery-full";size:22;color:"#8ce7bd"}
                ConsoleText {text:"84%   ·   Bluetooth   ·   Jogador 1";px:18;color:"#c9cfd9"}
            }
            Item {width:1;height:3}
            StreamList {
                width:parent.width;compact:true;lineHeight:58
                rows:[["layers","Perfil deste jogo","Padrão"],["vibrate","Vibração","+"],["users-round","Ordem dos jogadores",""],["plus","Conectar outro controle",""]]
            }
        }
    }
    ConsoleFooter {
        ui:root.ui
        extra:root.downloads?[["X","Pausar"],["Y","Gerenciar fila"]]:root.sound?[["X","Silenciar"],["Y","Equalizador"]]:root.controls?[["Y","Configurar controle"]]:[["Y","Personalizar"]]
        actions:[["B","Voltar"],["A",root.downloads?"Detalhes":root.sound?"Ajustar":"Selecionar"]]
    }
}

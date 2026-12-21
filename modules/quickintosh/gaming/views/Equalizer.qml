pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: eq
    readonly property var library:parent.context
    readonly property var ui:library.ui
    readonly property bool device:library.page==="audioOutputs"
    readonly property bool advanced:library.page==="customEq"
    readonly property var gains:[3,4,2,0,-2,-1,1,3,2,1]
    readonly property var frequencies:["31","62","125","250","500","1k","2k","4k","8k","16k"]
    property int chosen:2
    MusicHeader {library:eq.library;section:"Áudio"}
    Item {
        width:eq.library.span
        x:eq.library.margin
        y:161
        ConsoleText {
            text:eq.device?"Saída de áudio":"Equalizador"
            px:52;weight:Font.DemiBold
        }
        Row {
            visible:!eq.device
            anchors.right:parent.right
            spacing:17;y:12
            Symbol {name:"headphones";size:24;anchors.verticalCenter:parent.verticalCenter}
            ConsoleText {text:"Fones USB";px:21;anchors.verticalCenter:parent.verticalCenter}
            ConsoleAction {icon:"chevron-down";mini:true}
        }
        Column {
            width:394;y:112;spacing:29
            ConsoleText {text:eq.device?"Dispositivo ativo":eq.advanced?"Perfil pessoal":"Perfis";px:25;weight:Font.DemiBold}
            StreamList {
                width:parent.width;compact:true;selected:eq.device?0:eq.advanced?1:-1;lineHeight:58
                rows:eq.device?[
                    ["headphones","Fones USB","Em uso","","#8febcc",false,false],
                    ["monitor-speaker","Monitor","HDMI"],["speaker","Alto-falantes","Estéreo"],["bluetooth","Conectar dispositivo",""]
                ]:eq.advanced?[
                    ["badge-check","Ativar para esta saída","+"],["pencil-line","Nome","Estrada"],
                    ["music-2","Apenas para música","+"],["shield-check","Evitar distorção","+"],
                    ["sliders-horizontal","Pré-amplificação","−4 dB"],["rotate-ccw","Restaurar padrão",""]
                ]:[
                    ["minus","Neutro","","","",false,false],["headphones","Pessoal","Ativo","","#8febcc",false,false],
                    ["music-2","Graves","","","",false,false],["mic","Voz","","","",false,false],
                    ["radio","Acústico","","","",false,false],["gamepad-2","Jogo","","","",false,false]
                ]
            }
        }
        Item {
            x:527;y:114;width:parent.width-x;visible:!eq.device
            ConsoleText {text:"Pessoal";px:25;weight:Font.DemiBold}
            ConsoleText {text:"Música   ·   Estéreo";px:19;anchors.right:parent.right;y:4;color:"#c6c9d3"}
            Item {
                id: board
                y:100;width:parent.width;height:305
                Repeater {
                    model:5
                    Item {
                        id: mark
                        required property int index
                        y:index*board.height/4
                        width:board.width
                        Rectangle {
                            width:parent.width-78;height:1
                            color:mark.index===2?"#60ffffff":"#20ffffff"
                        }
                        ConsoleText {
                            text:["+12","+6","0","−6","−12"][mark.index]+" dB"
                            y:-height/2;px:16;color:"#c8ced8"
                            anchors.right:parent.right
                        }
                    }
                }
                Row {
                    Repeater {
                        model:eq.gains
                        Item {
                            id: band
                            required property int index
                            required property int modelData
                            readonly property bool chosen: !eq.advanced&&eq.chosen===index
                            readonly property real position:height*(12-modelData)/24
                            width:(board.width-80)/10;height:board.height
                            Rectangle {
                                visible:band.chosen
                                x:8;y:-46;width:parent.width-16;height:parent.height+106
                                color:"#24ffffff";radius:24;border.width:2;border.color:"#f1f3fa"
                            }
                            Rectangle {
                                width:7;height:parent.height;radius:4
                                color:"#36ffffff";anchors.horizontalCenter:parent.horizontalCenter
                            }
                            Rectangle {
                                width:7;height:parent.height-band.position;y:band.position;radius:4
                                color:band.chosen?"white":"#a7bada";anchors.horizontalCenter:parent.horizontalCenter
                            }
                            Rectangle {
                                y:band.position-height/2
                                width:band.chosen?29:23;height:width;radius:width/2
                                color:"#fbfcff";anchors.horizontalCenter:parent.horizontalCenter
                            }
                            ConsoleText {
                                text:eq.frequencies[band.index]
                                y:band.height+18;anchors.horizontalCenter:parent.horizontalCenter
                                px:18;color:band.chosen?"#ffffff":"#d7dce6"
                            }
                            ConsoleText {
                                text:(band.modelData>0?"+":"")+band.modelData
                                y:-34;anchors.horizontalCenter:parent.horizontalCenter
                                px:17;color:band.chosen?"#ffffff":"#d7dce6"
                            }
                        }
                    }
                }
            }
            ConsoleText {
                text:eq.advanced?"Perfil salvo apenas para seus fones USB":"125 Hz   ·   +2 dB"
                y:501;px:20;weight:Font.DemiBold
            }
            ConsoleText {text:"Pré-amplificação   −4 dB";px:18;y:503;color:"#d7dae5";anchors.right:parent.right}
        }
        Column {
            x:589;y:117;width:parent.width-x-18;visible:eq.device;spacing:30
            ConsoleText {text:"Fones USB";px:35;weight:Font.DemiBold}
            Row {
                spacing:16
                Symbol {name:"volume-2";size:26}
                PlayBar {width:640;progress:.72;numbers:false;focused:true;anchors.verticalCenter:parent.verticalCenter}
                ConsoleText {text:"72%";px:20}
            }
            StreamList {
                width:parent.width;selected:-1;compact:true
                rows:[["sliders-vertical","Equalizador","Pessoal"],["audio-lines","Balanço","Centralizado"],
                    ["volume-1","Limite de volume","85%"],["mic","Entrada de áudio","Microfone USB"],["music-2","Testar som",""]]
            }
        }
    }
    ConsoleFooter {
        ui:eq.ui
        extra:eq.device?[["Y","Testar som"]]:[["X","Restaurar"],["Y","Perfis"]]
        actions:[["B","Voltar"],["A",eq.device?"Escolher saída":eq.advanced?"Salvar perfil":"Ajustar"]]
    }
}

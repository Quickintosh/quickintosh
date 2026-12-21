pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: page
    readonly property var hub:parent.context
    readonly property var ui:hub.ui
    readonly property string route:hub.page
    readonly property bool drive:hub.drive
    readonly property bool detail:route==="storageGames"
    readonly property bool move:route==="moveGame"
    readonly property bool schedule:route==="schedule"
    readonly property bool limit:route==="limits"
    readonly property var disks:[
        ["hard-drive","SSD interno","218 GB livres","Principal  ·  1 TB"],
        ["usb","SSD externo","402 GB livres","USB  ·  1 TB"],
        ["folder-plus","Adicionar pasta"]
    ]
    readonly property var sizes:[["Jogos",554,"#c0cdea"],["Capturas",38,"#e6bd91"],["Downloads",15,"#8ad9c4"],["Outros",175,"#83889b"],["Livre",218,"#424b61"]]
    readonly property var games:[["1551360","Forza Horizon 5","136 GB"],["1977170","Jusant","15 GB"],["1382070","Viewfinder","6 GB"],["384190","ABZÛ","6 GB"]]
    readonly property var limits:[
        ["gamepad-2","Durante a partida","30 MB/s"],["arrow-down-to-line","Fora do jogo","Sem limite"],
        ["arrow-up","Envio entre pares","128 KB/s"],["wifi","Somente em Wi-Fi ou cabo","+"],
        ["clock","Programar downloads","Desativado"],["network","Downloads simultâneos","2"],["split","Conexões por arquivo","8"]
    ]
    Item {
        x:page.hub.side;y:155;width:page.hub.span
        ConsoleText {
            px:49;weight:Font.DemiBold
            text:page.move?"Mover jogo":page.detail?"Jogos instalados":page.drive?"Armazenamento":page.schedule?"Agendar downloads":page.limit?"Velocidade durante a partida":"Rede e downloads"
        }
        Column {
            y:118;width:545;spacing:32
            visible:page.drive
            StreamList {
                visible:!page.move&&!page.detail
                width:parent.width;rows:page.disks
            }
            Column {
                spacing:26;visible:page.move
                Cover {width:433;height:242;file:page.ui.art["1551360"].capsule;corner:21}
                ConsoleText {text:"Forza Horizon 5";px:30;weight:Font.DemiBold}
                ConsoleText {text:"SSD interno   ·   136 GB";px:20;color:"#cbd1da"}
            }
            Column {
                spacing:23;visible:page.detail
                Repeater {
                    model:page.games
                    Item {
                        id: game
                        required property int index
                        required property var modelData
                        width:545;height:91
                        Rectangle {
                            visible:game.index===0;anchors.fill:parent;anchors.margins:-9;radius:21
                            anchors.leftMargin:-16;anchors.rightMargin:-16
                            color:"#1bffffff";border.color:"white";border.width:2
                        }
                        Cover {file:page.ui.art[game.modelData[0]].capsule;width:135;height:76;corner:13;anchors.verticalCenter:parent.verticalCenter}
                        ConsoleText {text:game.modelData[1];x:156;px:22;weight:Font.DemiBold;anchors.verticalCenter:parent.verticalCenter}
                        ConsoleText {text:game.modelData[2];anchors.right:parent.right;px:19;color:"#cdd1db";anchors.verticalCenter:parent.verticalCenter}
                    }
                }
            }
        }
        Item {
            x:666;y:112;width:parent.width-x-10
            visible:page.drive
            ConsoleText {text:page.move?"Destino":page.detail?"Forza Horizon 5":"SSD interno";px:34;weight:Font.DemiBold}
            ConsoleText {text:page.move?"266 GB permanecerão livres após mover o jogo":page.detail?"Steam   ·   SSD interno   ·   136 GB":"782 GB de 1 TB usados";y:56;px:20;color:"#ced3de"}
            StreamList {
                visible:page.move||page.detail
                width:parent.width;y:142;selected:page.move?0:-1
                rows:page.move?[page.disks[1],page.disks[2]]:[["folder","Mover para outra unidade"],["shield-check","Verificar arquivos"],["folder-open","Dados salvos"],["trash-2","Desinstalar","","","#ffad9a"]]
            }
            Row {
                visible:!page.move&&!page.detail;y:127;spacing:4
                Repeater {
                    model:page.sizes
                    Rectangle {
                        required property var modelData
                        width:(page.hub.span-692)*modelData[1]/1000
                        height:32;color:modelData[2];radius:6
                    }
                }
            }
            Column {
                visible:!page.move&&!page.detail;y:196;spacing:23
                Repeater {
                    model:page.sizes
                    Item {
                        id: space
                        required property var modelData
                        width:page.hub.span-676;height:25
                        Rectangle {width:14;height:14;radius:7;color:space.modelData[2];anchors.verticalCenter:parent.verticalCenter}
                        ConsoleText {x:33;text:space.modelData[0];px:21}
                        ConsoleText {text:space.modelData[1]+" GB";anchors.right:parent.right;px:21}
                    }
                }
            }
            ConsoleAction {
                visible:!page.detail;y:454
                title:page.move?"Mover para o SSD externo":"Gerenciar jogos";icon:page.move?"folder":"gamepad-2"
            }
        }
        Column {
            y:117;width:670;spacing:22
            visible:!page.drive
            StreamList {
                width:parent.width;compact:true;lineHeight:66;selected:page.limit?-1:0
                rows:page.schedule?[["timer","Usar horário programado","+"],["clock-3","Início","00:00"],["clock","Fim","06:00"],["calendar-days","Repetir","Todos os dias"],["gamepad-2","Continuar durante a partida","+"]]:page.limits
            }
        }
        Item {
            visible:!page.drive
            x:794;width:parent.width-x;y:114
            Symbol {name:page.schedule?"calendar-clock":"gamepad-2";size:42;color:"#c1d6f4"}
            ConsoleText {y:67;text:page.schedule?"Todos os dias":"Durante a partida";px:32;weight:Font.DemiBold}
            ConsoleText {
                y:135;width:parent.width;lineHeight:1.28
                text:page.schedule?"Novos downloads entrarão na fila e começarão à meia-noite. Você pode antecipar qualquer jogo na fila.":
                    "Mantenha a fila ativa enquanto joga. Ajuste o limite para reservar mais conexão para o jogo."
                wrapMode:Text.WordWrap;px:22;color:"#d8dce7"
            }
            Column {
                visible:!page.schedule;y:278;spacing:27
                Row {
                    spacing:15
                    ConsoleText {text:"30 MB/s";px:42;weight:Font.DemiBold}
                    ConsoleText {text:"240 Mbps";px:20;anchors.verticalCenter:parent.verticalCenter;color:"#c4cbd6"}
                }
                PlayBar {width:570;progress:.6;focused:true;elapsed:"1 MB/s";total:"50 MB/s"}
                StreamList {width:570;selected:-1;compact:true;rows:[["download","Baixar enquanto jogo","+"]]}
            }
            ConsoleAction {visible:page.schedule;title:"Salvar horário";y:333;primary:true}
        }
    }
    ConsoleFooter {
        ui:page.ui
        extra:page.move||page.schedule?[]:page.drive?[["X","Mover"],["Y","Gerenciar jogos"]]:[["X","Pausar durante o jogo"],["Y","Agendar"]]
        actions:[["B","Voltar"],["A",page.limit?"Salvar limite":"Selecionar"]]
    }
}

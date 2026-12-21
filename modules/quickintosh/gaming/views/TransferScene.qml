pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: hub
    readonly property var ui:parent.context
    readonly property var art:ui.art
    readonly property real side:ui.side
    readonly property real span:width-side*2
    readonly property string page:ui.page
    readonly property bool queue:["downloads","downloadOrder","queueEmpty","queueHistory"].includes(page)
    readonly property bool detail:["downloadInfo","queuedGame","pausedJob","failedJob","downloadReady","verifying","cancelDownload","install","peerWarning","sourceWarning","diskFull","storeInstall"].includes(page)
    readonly property bool origin:["sources","addSource","sourcePreview","sourceDetails","removeSource","sourceError"].includes(page)
    readonly property bool account:["storeAccount","storeConnect"].includes(page)
    readonly property bool drive:["storage","storageGames","moveGame"].includes(page)
    readonly property bool bandwidth:!detail&&!origin&&!account&&!drive&&!queue
    readonly property bool editing:["addSource","sourcePreview","storeConnect","sourceError","moveGame","removeSource","limits","schedule"].includes(page)
    readonly property int tab:queue||detail?0:origin?1:account?2:drive?3:4
    readonly property bool archive:page==="queueHistory"
    readonly property bool empty:page==="queueEmpty"
    readonly property bool order:page==="downloadOrder"
    readonly property bool direct:["queuedGame","sourceWarning","install","downloadReady","peerWarning","failedJob","verifying","cancelDownload"].includes(page)
    readonly property var title:art[direct||order?"383870":page==="pausedJob"?"1382070":archive?"638230":"1977170"]
    readonly property var speeds:[6,9,11,16,14,12,15,14,17,18,21,20,22,22,23,24,21,25,27,26,25,28,28,28,27,31,29,26,28,25,26,25,24,23,19,18,13,17,19,17,20,24,22,26,27,25,30,29,31,28,28,29,33,31,30,28,29,26,28,27,26.4]
    Cinema {
        picture:hub.title.banner;leftEdge:.83;rightEdge:true;end:1;mass:1
    }
    Rectangle {anchors.fill:parent;color:hub.queue?"#92050912":hub.detail?"#48050912":"#ae050912"}
    ConsoleNav {
        ui:hub.ui;current:hub.tab
        options:["Fila","Fontes","Contas","Espaço","Rede"]
        visible:!hub.detail&&!hub.editing
        search:false
    }
    Row {
        visible:hub.detail||hub.editing
        x:hub.side;y:52;spacing:11
        Symbol {name:"chevron-left";size:25;anchors.verticalCenter:parent.verticalCenter}
        ConsoleText {text:hub.detail?"Downloads":hub.account?"Contas":hub.drive?"Espaço":hub.bandwidth?"Rede":"Fontes";px:24;weight:Font.DemiBold}
    }
    Item {
        visible:hub.queue
        x:hub.side;width:hub.span
        y:159
        ConsoleText {text:hub.order?"Ordenar fila":hub.archive?"Histórico de downloads":"Downloads";px:48;weight:Font.DemiBold}
        Row {
            visible:!hub.empty
            anchors.right:parent.right
            spacing:12
            y:17
            Symbol {name:"hard-drive";size:23;anchors.verticalCenter:parent.verticalCenter}
            ConsoleText {text:"SSD interno   ·   218 GB livres";px:19;color:"#d4d9e6"}
        }
        GameJobs {
            visible:!hub.archive&&!hub.empty
            ui:hub.ui;width:700;y:113
            current:hub.ui.itemIndex
        }
        GameJobs {
            visible:hub.archive;ui:hub.ui;current:hub.ui.itemIndex;width:700;y:113
            transfers:[["638230","Journey","Steam","Pronto para jogar",1,"",0],["384190","ABZÛ","Steam","Pronto para jogar",1,"",0],
                ["683320","GRIS","Epic Games","Pronto para jogar",1,"",0]]
        }
        Column {
            visible:hub.archive;x:840;y:115;spacing:23
            Cover {file:hub.art["638230"].still1;width:538;height:247;corner:18}
            ConsoleText {text:"Journey";px:35;weight:Font.DemiBold}
            ConsoleText {text:"Instalado hoje às 18:43   ·   4 GB";color:"#cdd2de";px:20}
            ConsoleAction {title:"Jogar";icon:"play";primary:true}
        }
        Column {
            visible:hub.empty;spacing:21;y:138
            Symbol {name:"circle-check";size:48;color:"#a3e6c2"}
            ConsoleText {text:"Tudo em dia";px:44;weight:Font.DemiBold}
            ConsoleText {text:"Novos downloads e atualizações aparecerão aqui.";px:22;color:"#cbd1da"}
            Item {width:1;height:13}
            ConsoleAction {title:"Explorar a loja";icon:"arrow-right";primary:true}
        }
        Item {
            x:870;y:112;width:parent.width-x
            visible:!hub.empty&&!hub.archive
            Row {
                spacing:62
                Repeater {
                    model:[["Velocidade","26,4 MB/s"],["Tempo restante","3 min"]]
                    Column {
                        id: metric
                        required property var modelData
                        spacing:6
                        ConsoleText {text:metric.modelData[0];px:19;color:"#cbd0dc"}
                        ConsoleText {text:metric.modelData[1];px:37;weight:Font.DemiBold}
                    }
                }
            }
            MetricTrace {y:105;width:parent.width;height:197;samples:hub.speeds}
            Row {
                y:348;spacing:12
                Symbol {name:"gamepad-2";size:25;anchors.verticalCenter:parent.verticalCenter;color:"#81dfae"}
                ConsoleText {text:"Continuar baixando durante o jogo";px:20}
            }
            ConsoleText {y:392;px:18;color:"#cbd0dc";text:"Até 30 MB/s durante a partida"}
        }
    }
    ConsoleFooter {
        visible:hub.queue;ui:hub.ui
        extra:hub.empty||hub.archive?[]:hub.order?[["↑↓","Mover"],["X","Colocar no topo"]]:[["X","Pausar"],["Y","Reordenar"],["☰","Histórico"]]
        actions:[["B","Voltar"],["A",hub.empty?"Loja":hub.order?"Concluir":hub.archive?"Jogar":"Detalhes"]]
    }
    Loader {
        anchors.fill:parent
        property var context:hub
        active:!hub.queue
        source:active ? hub.detail?"JobScene.qml":hub.origin||hub.account?"OriginSettings.qml":"TransferSettings.qml":""
    }
}

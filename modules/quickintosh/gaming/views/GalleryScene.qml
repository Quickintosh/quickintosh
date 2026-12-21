pragma ComponentBehavior: Bound
import QtQuick
import "CaptureFlow.js" as Capture

Item {
    id: view
    readonly property var feature:parent.context
    readonly property var ui:feature.ui
    readonly property string page:ui.page
    readonly property var game:feature.game
    readonly property bool captured:feature.captured
    readonly property bool listing:page==="artGallery" || page==="captureGallery"
    readonly property bool editing:page==="trim"
    readonly property bool delivery:page==="shareCapture"
    readonly property bool remove:page==="deleteCapture"
    readonly property bool playback:page==="trailer" || page==="captureFull"
    readonly property var recent:(ui.captureState.recent||[]).map(rec=>{
        const image=ui.art[rec.game]?.still0||game.still0
        const label=rec.kind==="clip"?"Replay":rec.kind==="stop"?"Gravação":"Captura de tela"
        return [image,label,"Agora",rec.kind==="shot"?"":Capture.time(rec.seconds)]
    })
    readonly property var content:captured?recent.concat([
        [game.still1,"Salto no deserto","Hoje, 21:36","0:42"],[game.still0,"Na garagem","Hoje, 21:12"],
        [game.still2,"Na estrada","Ontem, 18:28"],[game.banner,"Festival Horizon","Ontem, 17:47","1:14"]
    ]).slice(0,4):[
        [game.still1,"Trailer oficial","","1:58"],[game.still0,"Imagem 1"],[game.still2,"Imagem 2"],[game.banner,"Imagem 3"]
    ]
    readonly property int selected:Math.min(content.length-1,Math.max(0,ui.itemIndex))
    readonly property var pick:content[selected]
    readonly property string heading:editing?"Recortar clipe":remove?"Apagar clipe?":delivery?"Compartilhar clipe":captured?"Minhas capturas":"Galeria"
    readonly property real margin:ui.side
    readonly property real span:width-2*margin
    Image {
        anchors.fill:parent;fillMode:Image.PreserveAspectCrop;sourceSize.width:1920
        source:view.page==="imageFull"?view.game.still0:view.pick[0]
    }
    Rectangle {
        anchors.fill:parent
        gradient:Gradient {
            GradientStop {position:0;color:"#dd030711"}
            GradientStop {position:.24;color:"#0c030711"}
            GradientStop {position:view.listing?.38:.53;color:"#02030711"}
            GradientStop {position:view.listing?.58:.73;color:view.listing?"#e6070a11":"#90040713"}
            GradientStop {position:1;color:"#ff050711"}
        }
    }
    Rectangle {visible:view.remove||view.delivery;anchors.fill:parent;color:"#ce040711"}
    Row {
        x:view.margin;y:54;spacing:14
        Symbol {name:"chevron-left";size:25;anchors.verticalCenter:parent.verticalCenter}
        ConsoleText {text:view.captured?"Capturas":"Firewatch";px:24;weight:Font.DemiBold}
    }
    ConsoleText {
        anchors.right:parent.right;anchors.rightMargin:view.margin;y:58
        text:view.listing?view.captured?"Hoje e ontem":"1 vídeo   ·   3 imagens":view.page==="imageFull"?"1 de 3":
            view.captured?"Forza Horizon 5":"Trailer oficial"
        px:20;color:"#eef2f7"
    }
    Item {
        visible:view.listing
        x:view.margin;width:view.span;y:parent.height-496
        ConsoleText {text:view.captured?view.game.title:view.heading;px:50;weight:Font.DemiBold}
        Row {
            anchors.right:parent.right;y:9;spacing:12
            ConsoleAction {title:view.captured?"Todos os tipos":"Fotos e vídeos";icon:"list-filter";mini:true}
            ConsoleAction {title:"Mais recentes";icon:"arrow-down-wide-narrow";mini:true;visible:view.captured}
        }
        MediaRail {
            y:102;width:parent.width;ui:view.ui;items:view.content;selected:view.selected;detail:view.captured
        }
    }
    Item {
        visible:view.playback
        x:view.margin;width:view.span;y:parent.height-294
        ConsoleText {text:view.captured?view.pick[1]:view.game.title;px:44;weight:Font.DemiBold}
        Row {
            spacing:20;y:83;width:parent.width
            ConsoleAction {icon:"pause";primary:true;ring:true;anchors.verticalCenter:parent.verticalCenter}
            ConsoleText {text:view.captured?"0:16":"0:44";px:19;anchors.verticalCenter:parent.verticalCenter}
            PlayBar {width:parent.width-384;numbers:false;progress:.38;anchors.verticalCenter:parent.verticalCenter;anchors.verticalCenterOffset:-6}
            ConsoleText {text:view.captured?"0:42":"1:58";px:19;anchors.verticalCenter:parent.verticalCenter}
            ConsoleAction {icon:"volume-2"}
            ConsoleAction {icon:"settings-2"}
        }
    }
    Item {
        visible:view.editing
        x:view.margin;width:view.span;y:parent.height-375
        ConsoleText {text:view.heading;px:43;weight:Font.DemiBold}
        ConsoleText {text:"0:26 selecionados";px:21;y:22;anchors.right:parent.right}
        Item {
            width:parent.width;height:106;y:95
            Row {
                Repeater {
                    model:10
                    Cover {
                        required property int index
                        width:view.span/10;height:106;corner:0
                        file:view.content[[3,3,0,0,0,0,0,2,2,2][index]][0]
                    }
                }
            }
            Rectangle {width:parent.width*.17;height:parent.height;color:"#ae030714"}
            Rectangle {width:parent.width*.21;anchors.right:parent.right;height:parent.height;color:"#ae030714"}
            Rectangle {
                x:parent.width*.17;width:parent.width*.62;height:parent.height+8;y:-4
                color:"transparent";border.width:4;border.color:"white";radius:10
                Repeater {
                    model:2
                    Rectangle {
                        required property int index
                        width:24;height:parent.height;x:index?parent.width-12:-12;radius:9;color:"white"
                        Rectangle {width:4;height:27;radius:2;color:"#222633";anchors.centerIn:parent}
                    }
                }
            }
        }
        ConsoleText {text:"0:07";x:parent.width*.17-width/2;y:219;px:20}
        ConsoleText {text:"0:33";x:parent.width*.79-width/2;y:219;px:20}
    }
    Item {
        visible:view.delivery||view.remove
        x:view.margin;y:182;width:view.span
        ConsoleText {text:view.heading;px:49;weight:Font.DemiBold}
        Cover {y:117;width:588;height:326;file:view.game.still1;corner:22}
        ConsoleText {y:480;text:"Salto no deserto";px:29;weight:Font.DemiBold}
        ConsoleText {y:525;text:"Hoje, 21:36   ·   0:42   ·   1080p   ·   42 MB";px:20;color:"#c9d2dd"}
        Column {
            x:736;y:130;spacing:24
            ConsoleText {text:view.remove?"Mover para a lixeira":"Enviar para";px:30;weight:Font.DemiBold}
            StreamList {
                visible:view.delivery;width:593;lineHeight:83
                rows:[["message-circle","Lia Martins","","Mensagem privada"],["users-round","Amigos da corrida","","Grupo com 4 pessoas"],
                    ["folder-down","Salvar uma cópia","","Escolher pasta"]]
            }
            ConsoleText {
                visible:view.remove;px:24;width:595;wrapMode:Text.WordWrap;color:"#e3e7f0"
                text:"O clipe sairá das suas capturas. As cópias que você já enviou continuarão disponíveis para quem recebeu."
                lineHeight:1.26
            }
            Row {
                visible:view.remove;spacing:15
                ConsoleAction {title:"Cancelar";primary:true;ring:true}
                ConsoleAction {icon:"trash-2";title:"Mover para a lixeira"}
            }
        }
    }
    ConsoleFooter {
        ui:view.ui
        extra:view.editing?[["LB","Início"],["RB","Fim"],["X","Prévia"]]:view.delivery||view.remove?[]:
            view.captured?[["X","Recortar"],["Y","Compartilhar"],["☰","Opções"]]:
            view.playback?[["LT","Voltar 10 s"],["RT","Avançar 10 s"]]:[["LB","Anterior"],["RB","Próxima"]]
        actions:[["B","Voltar"],["A",view.editing?"Salvar cópia":view.delivery?"Revisar envio":view.remove?"Selecionar":
            view.playback?"Pausar":view.listing&&view.pick[3]?"Reproduzir":view.listing?"Ampliar":"Ocultar controles"]]
    }
}

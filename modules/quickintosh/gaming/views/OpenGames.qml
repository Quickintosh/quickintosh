pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: hub
    readonly property var ui:parent.context
    readonly property bool warning:ui.page==="anotherGame"
    readonly property bool trying:ui.page==="closingGame"
    readonly property bool failed:ui.page==="closeFailed"
    readonly property var games:ui.runningGames
    readonly property int selected:Math.max(0,Math.min(ui.itemIndex,games.length-1))
    readonly property var game:games[selected] || null
    readonly property var target:ui.art[ui.targetId]
    readonly property bool empty:!game
    readonly property bool manage:ui.page==="openGames" && !empty
    readonly property bool stop:!manage && !warning && !empty
    readonly property real span:width-ui.side*2
    readonly property real baselineY:height-160
    readonly property int visibleCards:warning?2:3
    readonly property int first:Math.max(0,Math.min(selected-1,games.length-visibleCards))
    readonly property bool group:games.length>1
    readonly property string heading:group?"Jogos abertos":"Jogo aberto"

    Cinema {
        id:scenery
        transform:Cue {ui:hub.ui;subject:scenery;part:"art"}
        motion:hub.ui.motion
        picture:hub.warning?hub.target.banner:hub.empty?hub.target.still0:hub.game.still0
        mass:hub.warning?.57:.9;end:1
        leftEdge:hub.warning?.86:.82
        rightEdge:hub.stop
    }
    Rectangle {
        id:edge
        transform:Cue {ui:hub.ui;subject:edge;part:"shade"}
        anchors.fill:parent;visible:hub.warning
        gradient:Gradient {
            orientation:Gradient.Horizontal
            GradientStop {position:0;color:"#46030712"}
            GradientStop {position:.45;color:"#08060911"}
            GradientStop {position:.77;color:"#7f060910"}
            GradientStop {position:1;color:"#dc080a10"}
        }
    }
    ConsoleStatus {
        x:hub.ui.side;y:38;width:hub.span
        ui:hub.ui;mode:"quick"
    }
    component Snapshot: Item {
        id:photo
        transform:Cue {ui:hub.ui;subject:photo;part:"cover";match:"card-"+photo.record.token}
        required property var record
        property bool ring:false
        height:hub.warning?197:201
        width:hub.warning?470:(hub.span-56)/3
        scale:ring?1:hub.manage?.978:1
        Behavior on scale {NumberAnimation {duration:hub.ui.motion?315:0;easing.type:Easing.BezierSpline;easing.bezierCurve:[.23,1,.32,1,1,1]}}
        Accessible.name:record.title+". Em execução. "+record.elapsed
        Accessible.role:Accessible.Button
        Accessible.focused:ring
        Cover {file:photo.record.still1;width:parent.width;height:parent.height;corner:19}
        Rectangle {
            anchors.fill:parent;radius:19
            gradient:Gradient {
                GradientStop {position:0;color:"#04030609"}
                GradientStop {position:.36;color:"#10050a12"}
                GradientStop {position:.8;color:"#d5070911"}
                GradientStop {position:1;color:"#f7090b13"}
            }
            border.color:"#30ffffff"
        }
        Column {
            x:24;y:parent.height-84;spacing:6
            ConsoleText {text:photo.record.title;px:26;weight:Font.DemiBold;width:photo.width-48}
            Row {
                spacing:9
                Rectangle {width:10;height:10;radius:5;color:"#88f1b3";anchors.verticalCenter:parent.verticalCenter}
                ConsoleText {text:"Em execução"+(photo.record.elapsed==="Agora"?"":"   ·   "+photo.record.elapsed);px:18;color:"#ebeff6"}
            }
        }
        FocusFrame {visible:photo.ring;corner:19;space:7}
        TapHandler {onTapped:hub.ui.command("selectGame",hub.games.indexOf(photo.record))}
    }
    Column {
        visible:hub.warning&&!hub.empty
        x:hub.ui.side;spacing:22
        anchors.verticalCenter:parent.verticalCenter
        anchors.verticalCenterOffset:-11
        Image {
            id:logo
            transform:Cue {ui:hub.ui;subject:logo;part:"headingLogo";match:"logo-"+hub.ui.targetId}
            source:hub.target.logo
            visible:hub.ui.targetId!=="1551360"
            fillMode:Image.PreserveAspectFit;horizontalAlignment:Image.AlignLeft
            width:373;height:144;mipmap:true
        }
        ConsoleText {
            id:nameText
            transform:Cue {ui:hub.ui;subject:nameText;part:"headingLogo";match:"words-"+hub.ui.targetId}
            visible:hub.ui.targetId==="1551360"
            text:hub.target.title;px:56;weight:Font.Bold
        }
        Item {height:13;width:1}
        ConsoleText {
            id:question
            transform:Cue {ui:hub.ui;subject:question;part:"lead"}
            text:"Abrir mais um jogo?";px:60;weight:Font.DemiBold;font.letterSpacing:-1.6
        }
        ConsoleText {
            id:notice
            transform:Cue {ui:hub.ui;subject:notice;part:"lead"}
            text:hub.target.title+" vai abrir sem fechar "+(hub.group?"os outros jogos.":(hub.game?.title || "o jogo atual")+".")+
                 " Isso pode reduzir o desempenho."
            px:25;lineHeight:1.25;color:"#eceef4";width:596;wrapMode:Text.WordWrap
        }
        Item {height:12;width:1}
        Row {
            id:choices
            transform:Cue {ui:hub.ui;subject:choices;part:"buttons"}
            spacing:18
            ConsoleAction {
                title:hub.group?"Gerenciar jogos":"Ver partida"
                icon:"layers";primary:hub.ui.actionIndex===0;ring:primary
                TapHandler {onTapped:hub.ui.command("manage")}
            }
            ConsoleAction {
                title:"Abrir mesmo assim";icon:"play";primary:hub.ui.actionIndex===1;ring:primary
                TapHandler {onTapped:hub.ui.command("allow")}
            }
        }
    }
    Column {
        x:parent.width-hub.ui.side-470
        spacing:20;visible:hub.warning&&!hub.empty
        anchors.verticalCenter:parent.verticalCenter
        anchors.verticalCenterOffset:-6
        Row {
            id:countLabel
            transform:Cue {ui:hub.ui;subject:countLabel;part:"heading"}
            spacing:12
            ConsoleText {text:hub.heading;px:28;weight:Font.DemiBold}
            Rectangle {
                visible:hub.group
                anchors.verticalCenter:parent.verticalCenter
                width:Math.max(32,counter.implicitWidth+16);height:32;radius:16
                color:"#26ffffff";border.color:"#25ffffff"
                ConsoleText {id:counter;text:String(hub.games.length);px:19;anchors.centerIn:parent}
            }
        }
        Repeater {
            model:hub.warning?hub.games.slice(0,2):[]
            Snapshot {required property var modelData;record:modelData}
        }
        ConsoleText {
            id:remaining
            transform:Cue {ui:hub.ui;subject:remaining;part:"detail"}
            text:"Mais "+(hub.games.length-2)+" em Gerenciar jogos";px:19;visible:hub.games.length>2}
    }
    Item {
        visible:hub.manage
        x:hub.ui.side;width:hub.span;height:parent.height
        Row {
            id:lineTitle
            transform:Cue {ui:hub.ui;subject:lineTitle;part:"lead"}
            y:175;spacing:13
            Symbol {name:"layers";size:25;anchors.verticalCenter:parent.verticalCenter}
            ConsoleText {text:hub.heading+"   ·   "+hub.games.length;px:22;weight:Font.DemiBold}
        }
        ConsoleText {
            id:gameTitle
            transform:Cue {ui:hub.ui;subject:gameTitle;part:"heading"}
            y:232;width:parent.width*.83;px:75;font.letterSpacing:-2
            weight:Font.Bold;text:hub.game?.title || ""
        }
        ConsoleText {
            id:duration
            transform:Cue {ui:hub.ui;subject:duration;part:"detail"}
            y:339;px:23;color:"#ebeef5"
            text:(hub.game?.source || "")+"   ·   "+(hub.game?.elapsed==="Agora"?"Aberto agora":"Sessão atual de "+(hub.game?.elapsed || ""))
        }
        Row {
            id:manageButtons
            transform:Cue {ui:hub.ui;subject:manageButtons;part:"buttons"}
            y:412;spacing:15
            ConsoleAction {
                icon:"play";title:"Retomar";primary:true
                TapHandler {onTapped:hub.ui.command("resume")}
            }
            ConsoleAction {
                icon:"circle-stop";title:"Encerrar jogo"
                TapHandler {onTapped:hub.ui.command("stop")}
            }
        }
        Row {
            y:hub.baselineY-194;spacing:28
            Repeater {
                model:hub.manage?hub.games.slice(hub.first,hub.first+hub.visibleCards):[]
                Snapshot {
                    required property var modelData
                    required property int index
                    record:modelData;ring:index+hub.first===hub.selected
                }
            }
        }
        ConsoleText {
            id:pageInfo
            transform:Cue {ui:hub.ui;subject:pageInfo;part:"detail"}
            visible:hub.games.length>3;anchors.right:parent.right
            y:hub.baselineY-260;text:(hub.selected+1)+" de "+hub.games.length;px:20
        }
    }
    Column {
        x:hub.ui.side
        id:decision
        transform:Cue {ui:hub.ui;subject:decision;part:"lead"}
        visible:hub.stop||hub.empty
        spacing:20
        anchors.verticalCenter:parent.verticalCenter
        anchors.verticalCenterOffset:-10
        ActiveGame {game:hub.game;duration:hub.game?.elapsed==="Agora"?"":hub.game?.elapsed||"";visible:!hub.empty}
        Item {height:7;width:1}
        ConsoleText {
            width:870;px:54;font.letterSpacing:-1.3;weight:Font.DemiBold;wrapMode:Text.WordWrap
            text:hub.empty?"Nenhum jogo aberto":hub.trying?"Encerrando o jogo…":hub.failed?"O jogo continua aberto":"Encerrar este jogo?"
        }
        ConsoleText {
            text:hub.empty?"Escolha um jogo no Início ou na Biblioteca.":hub.trying?"Aguardando o jogo fechar.":
                hub.failed?"Volte ao jogo, salve sua partida e saia pelo menu do jogo.":
                "Você pode perder o progresso que ainda não salvou."+(hub.group?" Os outros jogos continuarão abertos.":"")
            px:24;width:610;wrapMode:Text.WordWrap;lineHeight:1.25;color:"#e0e4ed"
        }
        Item {height:15;width:1}
        Row {
            spacing:18
            ConsoleAction {
                title:hub.empty?"Voltar ao Início":hub.trying?"Voltar à lista":hub.failed?"Retomar":"Voltar"
                primary:hub.ui.actionIndex===0;ring:primary
                TapHandler {onTapped:hub.ui.command("safe")}
            }
            ConsoleAction {
                visible:!hub.empty&&!hub.trying
                icon:hub.failed?"rotate-cw":"circle-stop"
                title:hub.failed?"Tentar de novo":"Encerrar jogo"
                primary:hub.ui.actionIndex===1;ring:primary
                TapHandler {onTapped:hub.ui.command("confirmStop")}
            }
        }
    }
    ConsoleFooter {
        ui:hub.ui
        extra:hub.manage?[["X","Encerrar jogo"]]:[]
        actions:[["B","Voltar"],["A",hub.manage?"Retomar":"Selecionar"]]
    }
}

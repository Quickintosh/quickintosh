pragma ComponentBehavior: Bound
import QtQuick
import "GameOptions.js" as Data

Item {
    id: options
    readonly property var ui:parent.context
    readonly property string page:ui.page
    readonly property var spec:Data.pages[page]
    readonly property var editing:Data.edit[page]
    readonly property var confirm:Data.actions[page]
    readonly property bool art:page==="artPicker"
    readonly property bool epic:page==="epicOptions"||page==="launcherOptions"
    readonly property string gameId:epic?"1977170":ui.targetId
    readonly property var game:ui.art[gameId]
    readonly property real side:ui.side
    readonly property real span:width-side*2
    readonly property string heading:spec?.[0]||editing?.[0]||confirm?.[1]||"Imagem de fundo"
    readonly property string desc:spec?.[1]||""
    readonly property var fields:spec?.[2] || []
    readonly property int rowIndex:Math.min(Math.max(ui.itemIndex,0),Math.max(0,fields.length-1))
    readonly property var rows:fields.map(row=>[row[0],row[1],row[2],"",row[0]==="trash-2"?"#ffbea8":"",false,
        !!row[3]||!["fingerprint","package","hard-drive","database","calendar","shield-check"].includes(row[0])])
    readonly property bool install:page.startsWith("proton")||page==="runnerUnavailable"
    readonly property bool graphs:page==="gamePerformance"||page==="metrics"||page==="gamescope"
    readonly property bool controls:page==="gameControls"
    readonly property bool main:page==="gameOptions"
    Cinema {
        picture:options.art?options.game.still1:options.epic?options.game.banner:options.graphs?options.game.still0:
                options.controls?options.game.still2:options.game.banner
        leftEdge:options.art?.45:.71;rightEdge:!options.art;end:options.art?.8:1;mass:.91
    }
    Rectangle {
        anchors.fill:parent
        color:options.art?"#08050810":options.confirm?"#54080a10":"#7107080e"
    }
    SectionHeader {
        ui:options.ui
        title:options.main?"Biblioteca":"Ajustes do jogo"
        note:options.main?"Neste dispositivo":options.game.title
        symbol:options.main?"hard-drive":"gamepad-2"
    }
    Column {
        visible:!options.confirm&&!options.art
        x:options.side
        y:options.main?193:177;spacing:23
        Image {
            visible:!options.controls&&!options.graphs&&!options.install
            source:options.game.logo
            width:options.main?465:377;height:options.main?201:139
            fillMode:Image.PreserveAspectFit;horizontalAlignment:Image.AlignLeft;mipmap:true
        }
        Image {
            visible:options.controls;source:options.ui.resourcesModel.pads.dualsense
            width:422;height:256;fillMode:Image.PreserveAspectFit;mipmap:true
            horizontalAlignment:Image.AlignLeft
        }
        Item {
            width:436;height:196;visible:options.graphs
            ConsoleText {text:"60 FPS";px:43;weight:Font.DemiBold}
            ConsoleText {text:"16,7 ms";px:22;anchors.right:parent.right;y:17;color:"#d1dce5"}
            MetricTrace {y:82;width:parent.width;height:124;maxValue:28;samples:[15,17,16,16,18,15,16,21,17,16,15,15,16,17,16,16,16,18,15,17,16.7]}
        }
        Cover {visible:options.install;file:options.game.cover;width:154;height:223;corner:18}
        Item {width:1;height:options.main?12:3}
        ConsoleText {text:options.heading;px:options.main?53:48;weight:Font.DemiBold;width:574;wrapMode:Text.WordWrap;lineHeight:1.03}
        ConsoleText {
            text:options.desc;width:500;wrapMode:Text.WordWrap;lineHeight:1.25;px:22;color:"#e3e5eb";visible:!!text
        }
        Row {
            visible:options.main;spacing:14
            Symbol {name:"clock";size:22}
            ConsoleText {text:"6 h 08 min";px:19;color:"#d6d9df"}
            Item {width:9;height:1}
            Symbol {name:"trophy";size:22}
            ConsoleText {text:"6 de 10";px:19;color:"#d6d9df"}
        }
    }
    StreamList {
        visible:!!options.spec
        width:748;anchors.right:parent.right;anchors.rightMargin:options.side+24
        anchors.verticalCenter:parent.verticalCenter;anchors.verticalCenterOffset:8
        compact:true;lineHeight:options.fields.length===7?77:options.fields.length===6?87:97
        textSize:24;rows:options.rows;selected:options.rowIndex
        onChosen:index=>options.ui.command("row",index)
    }
    EntryBoard {
        visible:!!options.editing
        anchors.right:parent.right;anchors.rightMargin:options.side
        anchors.verticalCenter:parent.verticalCenter
        width:762;value:options.editing?.[1]||"";icon:options.editing?.[2]||""
        accept:options.page==="artSearch"?"Buscar":"Salvar";selection:accept
    }
    Column {
        x:options.side;visible:!!options.confirm;spacing:22
        anchors.verticalCenter:parent.verticalCenter
        Symbol {name:options.confirm?.[0]||"";size:52}
        Item {height:4;width:1}
        ConsoleText {text:options.heading;px:56;weight:Font.DemiBold;width:885;wrapMode:Text.WordWrap}
        ConsoleText {text:options.confirm?.[2]||"";color:"#e9eaf1";px:24;width:656;wrapMode:Text.WordWrap;lineHeight:1.28}
        PlayBar {visible:!!options.confirm?.[5];width:675;progress:options.confirm?.[5]||0;numbers:false}
        Item {height:8;width:1}
        SceneActions {ui:options.ui;items:options.confirm?.slice(3,5).map(label=>[label])||[]}
    }
    Item {
        visible:options.art
        x:options.side;width:options.span;y:146
        ConsoleText {text:"Escolha o fundo";px:50;weight:Font.DemiBold}
        ConsoleText {text:"Firewatch   ·   Prévia na Biblioteca";px:21;y:76}
        MediaRail {
            ui:options.ui;width:options.span;y:328;selected:options.ui.itemIndex;heading:"Imagens do jogo"
            items:[[options.game.still1,"Selecionada"],[options.game.banner,"Arte original"],
                [options.game.still0,"Captura 1"],[options.game.still2,"Captura 2"]]
        }
    }
    ConsoleFooter {
        ui:options.ui
        extra:options.confirm?[]:options.art?[["X","Arquivo local"],["Y","Buscar online"]]:options.editing?[["X","Apagar"],["Y","Espaço"]]:
            options.install?[["Y","Downloads"]]:options.main?[["X","Testar jogo"],["Y","Salvar"]]:[["X","Restaurar"],["Y","Salvar"]]
        actions:[["B","Voltar"],["A",options.art?"Usar imagem":options.editing?"Confirmar":"Selecionar"]]
    }
}

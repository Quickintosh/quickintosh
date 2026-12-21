pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: player
    readonly property var library:parent.context
    readonly property var ui:library.ui
    readonly property bool lyrics:library.synthetic
    readonly property bool options:library.page==="lyricSettings"
    readonly property bool videoPage:library.page==="musicVideo"
    readonly property real margin:ui.side
    readonly property real span:library.span
    readonly property var lines: [
        "A noite acende a cidade",
        "E eu sigo sem saber",
        "Se essa estrada ainda lembra",
        "O caminho até você",
        "Entre os faróis, o céu se abre",
        "O mar respira devagar",
        "E na janela do teu carro",
        "O sol ensaia voltar"
    ]
    Row {
        x:player.margin;y:57
        spacing:14
        Symbol {name:"chevron-left";size:25;anchors.verticalCenter:parent.verticalCenter}
        ConsoleText {text:"Música";px:24;weight:Font.DemiBold;anchors.verticalCenter:parent.verticalCenter}
    }
    ConsoleTabs {
        options:["Agora","Letra","Vídeo","Fila"]
        current:player.videoPage?2:player.lyrics?1:0
        anchors.horizontalCenter:parent.horizontalCenter
        y:43
    }
    Row {
        anchors.right:parent.right;anchors.rightMargin:player.margin;y:59
        spacing:13
        Symbol {name:"headphones";size:22}
        ConsoleText {text:"Fones USB";px:18}
        Symbol {name:"volume-2";size:23}
        ConsoleText {text:"42%";px:18}
    }
    Item {
        visible:!player.lyrics&&!player.videoPage
        x:player.margin+38
        y:(parent.height-486)/2-9
        Cover {
            file:player.library.artwork
            width:486;corner:28
        }
        Column {
            x:579;y:29
            width:player.span-x-92
            spacing:0
            Row {
                spacing:10
                Symbol {name:"list-music";size:22;anchors.verticalCenter:parent.verticalCenter}
                ConsoleText {text:"Tocando de  ·  Noite na estrada";px:19;color:"#dadce6"}
            }
            Item {height:29;width:1}
            Item {
                width:parent.width;height:heading.implicitHeight
                ConsoleText {id:heading;text:player.library.song[0];weight:Font.DemiBold;px:70;font.letterSpacing:-2;width:parent.width-68}
                Symbol {name:"heart";size:32;anchors.verticalCenter:parent.verticalCenter;anchors.right:parent.right;anchors.rightMargin:8}
            }
            ConsoleText {text:"M83   ·   Hurry Up, We’re Dreaming";px:25;color:"#e3e1e9";topPadding:8}
            Item {height:49;width:1}
            PlayBar {width:parent.width}
            Item {height:16;width:1}
            PlayerKeys {anchors.horizontalCenter:parent.horizontalCenter}
            Item {height:42;width:1}
            Row {
                spacing:13
                Cover {file:player.library.covers.currents;width:54;corner:10}
                Column {
                    anchors.verticalCenter:parent.verticalCenter;spacing:3
                    ConsoleText {text:"A seguir";px:16;color:"#c9c7d5"}
                    ConsoleText {text:"The Less I Know the Better  ·  Tame Impala";px:19}
                }
            }
        }
    }
    Item {
        visible:player.lyrics
        x:player.margin+42
        width:452;y:159
        Cover {
            width:332;corner:23
            anchors.horizontalCenter:parent.horizontalCenter
            file:player.library.artwork
        }
        ConsoleText {
            text:"F A R Ó I S";weight:Font.Medium;px:26;y:67
            font.letterSpacing:5;anchors.horizontalCenter:parent.horizontalCenter
        }
        ConsoleText {y:356;anchors.horizontalCenter:parent.horizontalCenter;px:38;weight:Font.DemiBold;text:player.library.song[0]}
        ConsoleText {y:411;anchors.horizontalCenter:parent.horizontalCenter;px:22;text:player.library.song[1];color:"#d2dae3"}
        PlayBar {width:418;anchors.horizontalCenter:parent.horizontalCenter;y:460;elapsed:"1:34";total:"3:42";progress:.424}
        PlayerKeys {dense:true;anchors.horizontalCenter:parent.horizontalCenter;y:519;focused:false}
    }
    Column {
        visible:player.lyrics&&!player.options
        x:player.margin+651;y:162;spacing:25
        Repeater {
            model:player.lines
            ConsoleText {
                required property string modelData
                required property int index
                text:modelData;weight:Font.DemiBold;px:42
                opacity:[.14,.3,.5,1,.63,.47,.3,.12][index]
                width:player.span-667
                horizontalAlignment:Text.AlignLeft
            }
        }
    }
    Item {
        visible:player.options
        x:player.margin+622;y:206;width:player.span-693
        ConsoleText {text:"Sincronizar letra";px:41;weight:Font.DemiBold}
        ConsoleText {text:"O caminho até você";px:29;y:91;color:"#e0ecf5"}
        Row {
            y:172;spacing:23
            ConsoleAction {icon:"minus";mini:true}
            ConsoleText {text:"+0,25 s";px:31;weight:Font.DemiBold;anchors.verticalCenter:parent.verticalCenter}
            ConsoleAction {icon:"plus";mini:true}
        }
        StreamList {
            y:276;width:parent.width;compact:true;selected:-1
            rows:[["captions","Origem","Arquivo .lrc local"],["type","Tamanho da letra","Grande"],["rotate-ccw","Restaurar sincronização",""]]
        }
    }
    Item {
        visible:player.videoPage
        x:player.margin
        y:141;width:player.span;height:609
        Cover {file:player.library.covers.m831;corner:24;width:parent.width;height:parent.height;outline:false}
        Rectangle {
            anchors.fill:parent;radius:24
            gradient:Gradient {
                GradientStop {position:.43;color:"#00080a11"}
                GradientStop {position:.75;color:"#9c080a11"}
                GradientStop {position:1;color:"#f6080a11"}
            }
        }
        ConsoleText {text:"M83 em Katowice";x:51;y:397;px:42;weight:Font.DemiBold}
        ConsoleText {text:"Ao vivo   ·   Vídeo local";x:52;y:454;px:20;color:"#dfe2e8"}
        PlayBar {x:51;y:493;width:parent.width-102;elapsed:"1:23";total:"4:58";progress:.279}
        PlayerKeys {dense:true;anchors.horizontalCenter:parent.horizontalCenter;y:526;icons:["skip-back","pause","skip-forward"];selected:1}
        Row {spacing:23;anchors.right:parent.right;anchors.rightMargin:52;y:536;Symbol{name:"captions"} Symbol{name:"expand"}}
    }
    ConsoleFooter {
        ui:player.ui
        extra:player.videoPage?[["X","Legendas"],["Y","Tela cheia"]]:player.options?[["X","Restaurar"]]:player.lyrics?[["X","Sincronizar"],["Y","Tamanho da letra"]]:[["X","Salvar"],["Y","Equalizador"],["☰","Opções"]]
        actions:[["B","Voltar"],["A",player.options?"Aplicar":player.lyrics?"Ouvir este trecho":"Pausar"]]
    }
}

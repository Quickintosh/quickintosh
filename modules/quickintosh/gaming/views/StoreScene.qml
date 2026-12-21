pragma ComponentBehavior: Bound
import QtQuick
import "SessionFlow.js" as Flow

Item {
    id: store
    readonly property var ui: parent.context
    readonly property string page: ui.page
    readonly property bool shop: ["shop","library","quickHome"].includes(page)
    readonly property bool library: page==="library"
    readonly property bool home: page==="quickHome"
    readonly property bool owned: !["unowned","source"].includes(page)
    readonly property bool choice: ["origin","source"].includes(page)
    readonly property bool game: ["owned","unowned","origin","source"].includes(page)
    readonly property var options: Flow.lists[page] || []
    readonly property int first:library && ui.selectedGame>=6?6:0
    readonly property string key: options[ui.selectedGame] || (owned?"1977170":"383870")
    readonly property var playing:ui.openGame(key)
    readonly property string verb:playing?"Retomar":"Jogar"
    readonly property var title: ui.art[key]
    readonly property string info: playing?"Em execução"+(playing.elapsed==="Agora"?"":"  ·  "+playing.elapsed):
        library?title.studio+"  ·  "+(key==="1977170"?"Epic Games":"Steam")+"  ·  Instalado":home?"Continuar jogando":
        owned?"DON’T NOD  ·  Aventura  ·  2023":"Campo Santo  ·  Aventura  ·  2016"
    readonly property real margin: ui.side
    readonly property real space: width-margin*2
    Cinema {
        id: scenery
        transform:Cue {ui:store.ui;subject:scenery;part:"art"}
        motion:store.ui.motion
        picture:store.key==="1551360"?store.title.still0:store.library?store.title.still2:store.title.banner
        mass:store.home?.72:.85
        end:store.game?1:store.library?.62:.805
        leftEdge:store.home?.57:.76
    }
    ConsoleNav {
        visible: store.shop
        ui: store.ui
        current: store.home?0:store.library?1:2
    }
    Item {
        id:heading
        transform:Cue {ui:store.ui;subject:heading;part:"bar"}
        visible:store.game
        x:store.margin
        y:52
        width:store.space;height:40
        Row {
            spacing:12
            Symbol {name:"chevron-left";size:25;anchors.verticalCenter:parent.verticalCenter}
            ConsoleText {text:"Loja";px:24;weight:Font.DemiBold}
        }
        ConsoleText {text:"21:48";px:23;anchors.right:parent.right}
    }
    Item {
        visible:store.shop || store.game
        x:store.margin
        y:store.game?166:store.library?137:176
        width:store.space
        Row {
            id:tagline
            transform:Cue {ui:store.ui;subject:tagline;part:"lead"}
            visible:!store.home&&!store.library
            spacing:12
            Symbol {name:store.owned?"library-big":"download";size:24;anchors.verticalCenter:parent.verticalCenter}
            ConsoleText {text:store.owned?"Na sua biblioteca Steam":"Disponível nas suas fontes";px:19;weight:Font.DemiBold}
        }
        Image {
            id: emblem
            transform:Cue {ui:store.ui;subject:emblem;part:"headingLogo";match:"logo-"+store.key}
            y:store.library?0:store.home?26:46
            width:store.library?326:store.home?472:store.game?456:392
            height:store.library?115:store.home?183:store.game?188:159
            visible:store.key!=="1551360"
            source:store.title.logo
            fillMode:Image.PreserveAspectFit
            horizontalAlignment:Image.AlignLeft
            verticalAlignment:Image.AlignVCenter
            mipmap:true
        }
        ConsoleText {
            id:words
            transform:Cue {ui:store.ui;subject:words;part:"headingLogo";match:"words-"+store.key}
            visible:!emblem.visible
            y:emblem.y;height:emblem.height;width:store.space*.6;text:store.title.title
            px:store.library?52:76;font.letterSpacing:-2;weight:Font.Bold
        }
        ConsoleText {
            id: meta
            transform:Cue {ui:store.ui;subject:meta;part:"detail"}
            y:emblem.y+emblem.height+(store.library?13:25)
            text:store.info;px:store.library?19:21;color:"#ecedf1"
        }
        ConsoleText {
            id: synopsis
            transform:Cue {ui:store.ui;subject:synopsis;part:"detail"}
            visible:store.game
            y:meta.y+52
            text:store.owned?"Escale uma torre colossal com seu pequeno companheiro e descubra os segredos de uma civilização perdida.":
                "No verão de 1989, Henry troca a vida na cidade por uma torre de vigia nas florestas do Wyoming."
            width:604;wrapMode:Text.WordWrap;lineHeight:1.18;weight:Font.Normal;px:23
        }
        Row {
            id:buttons
            transform:Cue {ui:store.ui;subject:buttons;part:"buttons"}
            y:(store.game?synopsis.y+synopsis.implicitHeight+38:meta.y+56)
            visible:!store.library
            spacing:15
            ConsoleAction {
                primary:true
                icon:store.home?"play":store.game?"download":"arrow-right"
                TapHandler {onTapped:store.ui.command("play")}
                title:store.home?store.verb:store.game?store.owned?"Baixar pela Steam":"Escolher fonte":"Ver jogo"
                ring:store.game&&!store.choice&&store.ui.actionIndex===0
            }
            ConsoleAction {
                visible:store.game && store.owned
                title:"Outras fontes";ring:store.ui.actionIndex===1
                TapHandler {onTapped:store.ui.command("choice",1)}
            }
            ConsoleAction {
                icon:store.home?"ellipsis":"heart";ring:store.game && store.ui.actionIndex===(store.owned?2:1)
                TapHandler {onTapped:store.ui.command(store.home?"menu":"x")}
            }
        }
    }
    Item {
        id:strip
        transform:Cue {ui:store.ui;subject:strip;part:"rail"}
        visible:store.shop
        x:store.margin;y:store.library?335:548;width:store.space
        ConsoleText {
            text:store.home?"Jogos recentes":store.library?"Minha biblioteca":"Escolhas para você"
            px:28;weight:Font.DemiBold
        }
        Row {
            anchors.right:parent.right
            spacing:22
            anchors.top:parent.top;anchors.topMargin:6
            ConsoleText {text:store.home?"Favoritos":store.library?"Todos os jogos":"Todos os catálogos";px:19;color:"#e3e5ef"}
            Symbol {name:store.home?"arrow-down":"chevron-down";size:23}
        }
        Grid {
            id: covers
            width:parent.width
            y:58
            columns:store.library?6:5
            columnSpacing:25;rowSpacing:27
            Repeater {
                model:store.options.slice(store.first,store.first+(store.library?6:5))
                Item {
                    id: card
                    required property string modelData
                    required property int index
                    readonly property var title: store.ui.art[modelData]
                    width:(covers.width-(covers.columns-1)*covers.columnSpacing)/covers.columns
                    height:width*(store.library?1.5:.567)
                    Cover {file:store.library?card.title.cover:card.title.capsule;width:parent.width;height:parent.height;corner:17}
                    Rectangle {
                        visible:!!store.ui.openGame(card.modelData)
                        x:12;y:parent.height-height-12
                        height:34;width:badge.implicitWidth+23;radius:17
                        color:"#ee090e14";border.color:"#35ffffff"
                        Row {
                            id:badge
                            spacing:8;anchors.centerIn:parent
                            Rectangle {width:9;height:9;radius:5;color:"#8af1b8";anchors.verticalCenter:parent.verticalCenter}
                            ConsoleText {text:"Em execução";px:16;weight:Font.DemiBold}
                        }
                    }
                    readonly property bool selected:store.first+index===store.ui.selectedGame && !store.ui.headerFocus
                    scale:selected?1:.987
                    Behavior on scale {NumberAnimation {duration:store.ui.motion?310:0;easing.type:Easing.BezierSpline;easing.bezierCurve:[.23,1,.32,1,1,1]}}
                    FocusFrame {visible:card.selected}
                    TapHandler {onTapped:store.ui.command("tile",store.first+card.index)}
                    Accessible.name:card.title.title+(store.ui.openGame(card.modelData)?". Em execução":"")
                    Accessible.role:Accessible.Button
                    Accessible.focused:card.selected
                    Accessible.onPressAction:store.ui.command("tile",store.first+card.index)
                    Row {
                        visible:!store.home && !store.library
                        y:parent.height+17
                        spacing:9
                        Symbol {name:card.index===2?"download":"library-big";size:18;color:"#cfd6e1";anchors.verticalCenter:parent.verticalCenter}
                        ConsoleText {
                            text:["Steam","Epic Games","2 fontes","Steam","Epic Games"][card.index] || ""
                            px:17;color:"#dbdfe7"
                        }
                    }
                }
            }
        }
    }
    Row {
        id:tags
        transform:Cue {ui:store.ui;subject:tags;part:"footer"}
        visible:store.game && !store.choice
        x:store.margin
        y:store.height-200
        spacing:30
        Repeater {
            model:[["gamepad-2","Suporte a controle"],["hard-drive",store.owned?"15 GB":"4 GB"],["user-round","Um jogador"],["captions",store.owned?"Português do Brasil":"Inglês"]]
            Row {
                id: tag
                required property var modelData
                spacing:10
                Symbol {name:tag.modelData[0];size:22;anchors.verticalCenter:parent.verticalCenter;color:"#d2d7df"}
                ConsoleText {text:tag.modelData[1];px:18;color:"#d2d7df"}
            }
        }
    }
    ConsoleFooter {
        ui:store.ui
        visible:!store.choice && (store.shop||store.game)
        extra:store.game?[["X","Lista de desejos"],["Y","Trailer"]]:store.library?[["X","Filtros"],["Y","Buscar"],["☰","Organizar"]]:
            store.home?(store.ui.activeGame?[["X","Favorito"],["Y",store.ui.runningGames.length>1?"Jogos abertos":"Ver partida"],["☰","Opções do jogo"]]:[["X","Favorito"],["☰","Opções do jogo"]]):[["X","Lista de desejos"],["Y","Buscar"],["☰","Filtros"]]
        actions:[["B","Voltar"],["A",store.ui.headerFocus?"Ver jogos":store.home||store.library?store.verb:store.game?store.owned?"Baixar":"Ver fontes":"Ver jogo"]]
    }
    Loader {
        active:store.choice
        anchors.fill:parent
        property var context: store
        source:active?"StoreOrigins.qml":""
    }
}

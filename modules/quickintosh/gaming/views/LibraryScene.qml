pragma ComponentBehavior: Bound
import QtQuick
import "LibraryData.js" as Data

Item {
    id: lib
    readonly property var ui:parent.context
    readonly property string page:ui.page
    readonly property var group:Data.groups[page]
    readonly property var menu:Data.menus[page]
    readonly property var form:Data.forms[page]
    readonly property var notice:Data.notices[page]
    readonly property var keys:group?.[1] || []
    readonly property int selected:Math.min(Math.max(0,ui.itemIndex),Math.max(0,keys.length-1))
    readonly property string gameId:keys[selected] || (page==="mergeGames"?"1551360":page==="storeFilters"?"1977170":page==="organize"?"384190":"383870")
    readonly property var title:ui.art[gameId]
    readonly property bool source:page==="editions"
    readonly property bool generic:["welcomeLibrary","noResults","libraryError","newGame","pickApp","pickFile","pickDirectory","emulator","noFavorites","noArt","refresh","refreshed"].includes(page)
    readonly property bool shop:["storeFilters","stores","recommended","wishlist","storeOffline"].includes(page)
    readonly property bool posters:!!group&&page!=="recent"&&!source
    readonly property int focusRow:Math.max(0,Math.min(ui.itemIndex,(menu?.[1].length||1)-1))
    readonly property string verb:ui.openGame(gameId)?"Retomar":shop?"Ver jogo":"Jogar"
    readonly property real margin:ui.side
    readonly property real span:width-2*margin
    Cinema {
        motion:lib.ui.motion
        picture:lib.generic?lib.ui.resourcesModel.music.aurora:lib.gameId==="1551360"?lib.title.still0:lib.title.banner
        end:lib.posters?.7:lib.group?.85:1;leftEdge:lib.group?.71:.83;rightEdge:!!lib.menu||!!lib.form
        mass:lib.group?.85:1
    }
    Rectangle {
        visible:!lib.group
        anchors.fill:parent;color:lib.generic?"#91090d19":lib.form?"#a8090b15":"#3906070e"
    }
    SectionHeader {ui:lib.ui;title:lib.shop?"Loja":lib.page==="favorites"||lib.page==="recent"?"Início":"Biblioteca"}
    Item {
        visible:!!lib.group;x:lib.margin;y:147;width:lib.span
        Row {
            spacing:13
            Symbol {name:lib.page==="favorites"?"heart":lib.source?"layers":lib.shop?"shopping-bag":"library-big";size:24;anchors.verticalCenter:parent.verticalCenter}
            ConsoleText {text:lib.group?.[0]||"";px:24;weight:Font.DemiBold}
            ConsoleText {text:" ·  "+(lib.group?.[2]||"");px:19;color:"#dbe2ef";anchors.verticalCenter:parent.verticalCenter}
        }
        ConsoleText {
            text:lib.title.title;px:lib.posters?59:71;weight:Font.Bold;font.letterSpacing:-1.6;y:lib.posters?51:91;width:lib.span*.7
        }
        ConsoleText {
            text:(lib.title.studio||"")+"   ·   "+(lib.shop?"Disponível na loja":lib.source?"Instalado em dois locais":"Instalado neste dispositivo")
            px:20;color:"#e9ecf3";y:lib.posters?142:197
        }
        Row {
            y:lib.posters?225:355;spacing:26
            Repeater {
                model:lib.keys
                Item {
                    id:entry
                    required property int index
                    required property string modelData
                    readonly property var game:lib.ui.art[modelData]
                    readonly property bool current:lib.selected===index
                    width:lib.source?410:(lib.span-4*26)/5
                    height:lib.posters?width*1.47:width*.56
                    Cover {file:lib.posters?entry.game.cover:entry.game.capsule;width:parent.width;height:parent.height;corner:17}
                    FocusFrame {visible:entry.current}
                    ConsoleText {
                        visible:lib.source
                        y:parent.height+19;px:21
                        text:entry.index?"Local   ·   Jogos SSD":"Steam   ·   SSD interno"
                    }
                    TapHandler {onTapped:lib.ui.command("row",entry.index)}
                }
            }
        }
    }
    Item {
        visible:!!lib.menu
        x:lib.margin;y:154;width:lib.span
        Column {
            spacing:20;width:540;y:54
            Image {
                visible:!lib.generic
                width:427;height:156
                fillMode:Image.PreserveAspectFit;horizontalAlignment:Image.AlignLeft;mipmap:true
                source:lib.title.logo
            }
            Symbol {name:lib.menu?.[1][lib.focusRow]?.[0] || "gamepad-2";visible:lib.generic;size:52}
            ConsoleText {text:lib.menu?.[0] || "";px:50;weight:Font.DemiBold;width:parent.width;wrapMode:Text.WordWrap}
            ConsoleText {
                text:lib.page==="gameMenu"?"Steam   ·   6 h 08 min":lib.page==="pickFile"?"Escolha o arquivo que inicia o jogo.":
                    lib.page==="importReview"?"Confira o local e a versão antes de adicionar o jogo.":
                    lib.page==="filter"?"5 jogos correspondem aos filtros.":lib.page==="organize"?"8 jogos   ·   3 coleções":
                    lib.page==="newGame"?"Adicione um jogo das suas contas ou procure um arquivo neste dispositivo.":
                    lib.page==="emulator"?"Use jogos e núcleos disponíveis neste dispositivo.":lib.title.title
                width:453;px:22;wrapMode:Text.WordWrap;lineHeight:1.26;color:"#e3e6f0"
            }
        }
        StreamList {
            width:673;anchors.right:parent.right;anchors.rightMargin:29
            y:Math.max(19,(593-implicitHeight)/2)
            compact:true;lineHeight:(lib.menu?.[1].length||0)>6?73:89
            textSize:24
            rows:lib.menu?.[1] || [];selected:lib.focusRow
            onChosen:index=>lib.ui.command("row",index)
        }
    }
    Item {
        visible:!!lib.form
        x:lib.margin;y:163;width:lib.span
        ConsoleText {text:lib.form?.[0]||"";px:49;weight:Font.DemiBold}
        EntryBoard {y:105;width:725;value:lib.form?.[1]||"";accept:lib.form?.[2]||"OK";selection:accept;icon:lib.page==="newCollection"?"folder":"search"}
        Column {
            x:841;y:94;spacing:26
            ConsoleText {text:lib.page==="newCollection"?"Jogos selecionados":"Na sua biblioteca";px:27;weight:Font.DemiBold}
            Repeater {
                model:lib.page==="newCollection"?["1551360","1977170"]:["383870","1382070"]
                Row {
                    id:result
                    required property string modelData
                    readonly property var game:lib.ui.art[modelData]
                    spacing:21
                    Cover {file:result.game.capsule;width:170;height:94;corner:13}
                    Column {
                        anchors.verticalCenter:parent.verticalCenter;spacing:6
                        ConsoleText {text:result.game.title;px:25;weight:Font.DemiBold}
                        ConsoleText {text:result.modelData==="1977170"?"Epic Games":"Steam";px:19;color:"#d3daeb"}
                    }
                }
            }
        }
    }
    Column {
        visible:!!lib.notice
        x:lib.margin;spacing:21;anchors.verticalCenter:parent.verticalCenter
        Symbol {name:lib.notice?.[0] || "";size:53}
        Item {width:1;height:6}
        ConsoleText {text:lib.notice?.[1] || "";px:57;weight:Font.Bold;width:879;wrapMode:Text.WordWrap}
        ConsoleText {text:lib.notice?.[2] || "";px:25;lineHeight:1.24;wrapMode:Text.WordWrap;width:693;color:"#edf0f8"}
        PlayBar {visible:lib.page==="refresh";width:577;progress:.67;numbers:false}
        Item {width:1;height:12}
        SceneActions {ui:lib.ui;items:lib.notice?.slice(3).map(name=>[name])||[]}
    }
    ConsoleFooter {
        ui:lib.ui
        extra:lib.form?[["X","Apagar"],["Y","Espaço"]]:lib.group?[["X",lib.page==="hidden"?"Reexibir":"Favorito"],["☰","Opções"]]:
            lib.page==="filter"||lib.page==="storeFilters"?[["X","Limpar"],["Y","Aplicar filtros"]]:lib.page==="collections"?[["X","Renomear"],["Y","Criar coleção"]]:[]
        actions:[["B","Voltar"],["A",lib.form?lib.form[2]:lib.group?lib.verb:"Selecionar"]]
    }
}

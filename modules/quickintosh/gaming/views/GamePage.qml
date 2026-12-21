pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: feature
    readonly property var ui:parent.context
    readonly property var art:ui.art
    readonly property string page:ui.page
    readonly property bool saves:["saveGame","backup","restoreSave","savesEmpty","saveConflict"].includes(page)
    readonly property bool achievements:["awards","awardView","playtime"].includes(page)
    readonly property bool gallery:["artGallery","imageFull","trailer","captureGallery","captureFull","trim","shareCapture","deleteCapture"].includes(page)
    readonly property bool start:["opening","startDelay","startError"].includes(page)
    readonly property bool resume:page==="resumeHome"
    readonly property bool captured:["captureGallery","captureFull","trim","shareCapture","deleteCapture"].includes(page)
    readonly property real margin:ui.side
    readonly property real span:width-2*margin
    readonly property var game:resume && ui.activeGame?ui.activeGame:art[start?ui.targetId:resume||captured?"1551360":"383870"]
    readonly property var shot:resume?game.still0:gallery?game.still1:game.banner
    Cinema {
        visible:!feature.start && !feature.gallery
        picture:feature.shot
        end:feature.saves||feature.achievements?1:.86
        mass:.94;rightEdge:feature.saves||feature.achievements
        leftEdge:feature.saves?.87:.69
    }
    Rectangle {
        anchors.fill:parent
        visible:feature.saves||feature.achievements
        color:feature.saves?"#88070811":"#73070912"
    }
    ConsoleNav {
        visible:feature.resume
        ui:feature.ui;current:0
    }
    Row {
        x:feature.margin;y:56;spacing:13
        visible:!feature.resume&&!feature.start&&!feature.gallery
        Symbol {name:"chevron-left";size:26;anchors.verticalCenter:parent.verticalCenter}
        ConsoleText {text:feature.page==="detail"?"Biblioteca":"Firewatch";px:24;weight:Font.DemiBold}
    }
    Item {
        visible:feature.page==="detail"||feature.resume
        x:feature.margin;y:feature.resume?175:141
        width:feature.span
        Row {
            spacing:11
            Symbol {name:feature.resume?"clock-3":"library-big";size:23;anchors.verticalCenter:parent.verticalCenter}
            ConsoleText {text:feature.resume?feature.game.elapsed==="Agora"?"Aberto agora":"Sessão atual  ·  "+(feature.game.elapsed || "1 h 24 min"):"Steam  ·  Instalado";px:19}
        }
        Image {
            visible:!feature.resume
            y:49;width:feature.resume?550:468;height:feature.resume?139:165
            fillMode:Image.PreserveAspectFit;horizontalAlignment:Image.AlignLeft
            source:feature.game.logo;mipmap:true
        }
        ConsoleText {
            visible:feature.resume
            text:feature.game.title
            y:72;px:76;weight:Font.Bold;font.letterSpacing:-2
        }
        Row {
            y:feature.resume?219:249;spacing:25
            Repeater {
                model:feature.resume?[["clock-3","24 h 18 min"],["trophy","57 de 89"],["gamepad-2","Corrida"]]:
                [["clock-3","6 h 08 min"],["trophy","6 de 10"],["gamepad-2","Controle compatível"]]
                Row {
                    id: stat
                    required property var modelData
                    spacing:11
                    Symbol {name:stat.modelData[0];size:23;anchors.verticalCenter:parent.verticalCenter}
                    ConsoleText {text:stat.modelData[1];px:21}
                }
            }
        }
        Row {
            y:feature.resume?295:323;spacing:16
            ConsoleAction {title:feature.resume?"Retomar":"Jogar";icon:"play";primary:true;ring:feature.ui.actionIndex===0
                TapHandler {onTapped:feature.ui.command(feature.resume?"resume":"play")}
            }
            ConsoleAction {visible:feature.resume;title:"Encerrar jogo";icon:"circle-stop";ring:feature.ui.actionIndex===1
                TapHandler {onTapped:feature.ui.command("stop")}
            }
            ConsoleAction {icon:"ellipsis";ring:feature.ui.actionIndex===2
                TapHandler {onTapped:feature.ui.command("menu")}
            }
        }
        Item {
            width:parent.width;y:feature.resume?401:442
            ConsoleText {text:feature.resume?"Atalhos da partida":"Atividade do jogo";px:28;weight:Font.DemiBold}
            Row {
                y:58;spacing:25
                Repeater {
                    model:feature.resume?
                        [["download","Downloads","Jusant   ·   64%",feature.art["1977170"].banner],["trophy","Conquistas","57 desbloqueadas",feature.game.still1],
                         ["users-round","Amigos","3 disponíveis",feature.game.still2],["camera","Capturas","Últimas da partida",feature.game.still0]]:
                        [["trophy","Conquistas","6 de 10",feature.game.still1],["chart-no-axes-combined","Tempo de jogo","6 h 08 min",feature.game.still0],
                         ["archive","Dados salvos","Hoje às 18:42",feature.game.still2],["image","Galeria","Fotos e trailer",feature.game.banner]]
                    Item {
                        id: tile
                        required property var modelData
                        width:(feature.span-75)/4;height:151
                        Cover {width:parent.width;height:parent.height;file:tile.modelData[3];corner:18}
                        Rectangle {
                            anchors.fill:parent;radius:18
                            gradient:Gradient {
                                GradientStop {position:0;color:"#34070c17"}
                                GradientStop {position:1;color:"#fa0b0e14"}
                            }
                        }
                        Symbol {x:22;y:21;size:25;name:tile.modelData[0]}
                        ConsoleText {x:22;y:72;weight:Font.DemiBold;text:tile.modelData[1];px:23}
                        ConsoleText {x:22;y:107;text:tile.modelData[2];px:18;color:"#e2e5ef"}
                    }
                }
            }
        }
    }
    ConsoleFooter {
        visible:feature.page==="detail"||feature.resume
        ui:feature.ui
        extra:feature.resume?[["X","Encerrar jogo"],["☰","Opções do jogo"]]:[["X","Favorito"],["Y","Ajustes do jogo"]]
        actions:[["B","Voltar"],["A",feature.resume?["Retomar","Encerrar jogo","Opções"][feature.ui.actionIndex]:"Jogar"]]
    }
    Loader {
        property var context:feature
        anchors.fill:parent
        active:feature.start||feature.achievements||feature.saves||feature.gallery
        source:active?feature.start?"OpeningScene.qml":feature.achievements?"AchievementScene.qml":feature.saves?"SaveScene.qml":"GalleryScene.qml":""
    }
}

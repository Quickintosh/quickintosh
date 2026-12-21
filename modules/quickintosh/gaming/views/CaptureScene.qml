pragma ComponentBehavior: Bound
import QtQuick
import "CaptureFlow.js" as Capture

Item {
    id:panel
    readonly property var ui:parent.context
    readonly property string page:ui.page
    readonly property var c:ui.captureState
    readonly property bool main:page==="capture"
    readonly property bool editing:page==="replayEnable"||page==="replayDuration"
    readonly property bool stop:page==="recordStop"||page==="recordSwitch"
    readonly property var prompt:({
        recordStop:["square","Parar e salvar?","A gravação vai para a galeria. O tempo em pausa fica fora do vídeo.",[["Parar e salvar","check"],["Voltar"]]],
        recordSwitch:["layers","Trocar de jogo?","Salve a gravação de "+ui.label+" antes de trocar. A próxima partida começa sem gravação manual.",[["Salvar e trocar"],["Voltar"]]],
        recordDiscard:["trash-2","Descartar gravação?","Os "+Capture.time(Capture.duration(c))+" desta gravação serão apagados. Seus outros clipes continuam na galeria.",[["Manter"],["Descartar"]]],
        replayWaiting:["history","Preparando replay",available?"Já há "+Capture.label(available)+" de jogo para salvar.":"O replay acabou de começar. Continue jogando para guardar os primeiros segundos.",available?[["Salvar agora"],["Continuar"]]:[["Continuar jogando","play"]]],
        captureSpace:["hard-drive","Espaço insuficiente","Não foi possível salvar o vídeo na pasta atual. Escolha outra unidade ou libere espaço e tente novamente.",[["Trocar destino"],["Tentar de novo"]]],
        captureDevice:["unplug","Unidade desconectada","Conecte o disco de capturas novamente ou selecione outro destino para salvar este trecho.",[["Trocar destino"],["Tentar de novo"]]],
        captureError:["triangle-alert",["clip","stop","shot"].includes(c.failed?.op)?"Falha ao salvar":"Captura indisponível",c.failedReason,[["Tentar de novo","rotate-cw"],["Voltar"]]],
        replayOff:["history","Desativar replay?","O trecho ainda não salvo será apagado. Os clipes da galeria e a gravação manual serão mantidos.",[["Desativar"],["Cancelar"]]]
    })[page]||[]
    readonly property var entries:Capture.rows(page,c)
    readonly property int available:Capture.available(c)
    readonly property string action:prompt[3]?.[ui.actionIndex]?.[0] || (main && !ui.itemIndex ? c.enabled?"Salvar":"Ativar":editing?page==="replayDuration"?"Aplicar":"Ativar":stop?"Parar e salvar":"Selecionar")
    readonly property var notice:({
        replayReady:["history","Replay ativado","A partir de agora  ·  "+Capture.label(c.seconds)],
        replayDisabled:["history","Replay desativado","Seus clipes foram mantidos"],
        recordDiscarded:["trash-2","Gravação descartada",ui.label],
        recordStarted:["circle-dot","Gravação iniciada",c.mic?"Com microfone":"Microfone desligado","#ff9d97"],
        recordPaused:["pause","Gravação pausada",Capture.time(Capture.duration(c))+" gravados","#ffda99"],
        recordResumed:["video","Gravação retomada",ui.label],
        captureSaving:["loader","Salvando…",ui.label],
        clipSaved:["check","Clipe salvo",ui.label+"  ·  "+Capture.time(c.clip)],
        shotSaved:["check","Captura salva",ui.label],
        recordSaved:["check","Gravação salva",ui.label+"  ·  "+Capture.time(c.clip)]
    })[page]||[]
    readonly property bool saved:["shotSaved","clipSaved","recordSaved"].includes(page)
    Rectangle {
        id:toast
        visible:panel.ui.popup
        width:panel.saved?473:425;height:110;radius:29
        x:parent.width-width-52;y:43;color:"#f00a0c13"
        border.color:"#28ffffff"
        Accessible.role:Accessible.AlertMessage
        Accessible.name:(panel.notice[1]||"")+" "+(panel.notice[2]||"")
        Cover {
            visible:panel.saved
            x:15;y:15
            width:141;height:80;corner:17
            file:panel.saved?panel.ui.background:""
        }
        Rectangle {
            x:panel.saved?131:23;y:panel.saved?67:25
            width:panel.saved?34:60;height:width;radius:width/2
            color:panel.notice[3]||"#afeccc"
            border.width:panel.saved?3:0;border.color:"#0e1016"
            Symbol {
                anchors.centerIn:parent
                name:panel.notice[0]||"";size:panel.saved?18:28;color:"#101b1c"
                RotationAnimator on rotation {
                    running:toast.visible&&panel.page==="captureSaving"&&panel.ui.motion
                    from:0;to:360;duration:1300;loops:Animation.Infinite
                }
            }
        }
        Column {
            x:panel.saved?187:106
            anchors.verticalCenter:parent.verticalCenter
            spacing:5
            width:parent.width-x-19
            ConsoleText {text:panel.notice[1]||"";px:25;weight:Font.DemiBold;width:parent.width}
            ConsoleText {text:panel.notice[2]||"";px:18;color:"#c8cdd6";width:parent.width}
        }
    }
    Item {
        id:rail
        visible:!panel.ui.popup
        x:parent.width-panel.ui.side-width;y:142;width:543;height:620
        ConsoleText {
            id:heading
            visible:panel.entries.length>0
            text:({capture:"Capturas",captureOptions:"Ajustes de captura",captureVideo:"Vídeo e imagem",
                   captureAudio:"Áudio da captura",captureDest:"Salvar em"})[panel.page]||""
            px:42;weight:Font.DemiBold
        }
        Row {
            visible:panel.main && panel.c.record!=="off"
            anchors.right:parent.right;y:14;spacing:10
            Rectangle {y:7;width:11;height:11;radius:6;color:panel.c.record==="paused"?"#ffd492":"#ff6e70"}
            ConsoleText {text:panel.c.record==="paused"?"Em pausa":"Gravando";px:18}
        }
        StreamList {
            id:list
            visible:heading.visible
            y:83;width:parent.width;compact:true
            lineHeight:panel.main?panel.entries.length>5?59:65:68
            textSize:21;rows:panel.entries
            selected:panel.ui.itemIndex
            onChosen:index=>panel.ui.command("row",index)
        }
        Column {
            visible:panel.main
            width:parent.width
            y:list.y+list.height+17;spacing:14
            Item {
                width:parent.width;height:28
                ConsoleText {text:"Recentes";px:22;weight:Font.DemiBold}
                ConsoleText {text:"128 GB livres";px:17;color:panel.ui.secondary;anchors.right:parent.right}
            }
            Row {
                spacing:13
                Repeater {
                    model:panel.main?[panel.ui.title.still2,panel.ui.title.still1,panel.ui.art["1977170"].still2]:[]
                    Cover {
                        required property int index
                        required property string modelData
                        file:modelData;width:172;height:97;corner:13
                        Rectangle {
                            visible:parent.index!==1
                            anchors.right:parent.right
                            anchors.bottom:parent.bottom
                            anchors.margins:7
                            width:54;height:24;radius:6;color:"#d5080c13"
                            ConsoleText {text:parent.parent.index===0?"0:30":"2:15";anchors.centerIn:parent;px:15}
                        }
                        TapHandler {onTapped:panel.ui.command("y")}
                    }
                }
            }
        }
        Column {
            id:editor
            visible:panel.editing
            y:33;width:parent.width;spacing:21
            Symbol {name:"history";size:45;color:"#e3edf9"}
            ConsoleText {
                text:panel.page==="replayEnable"?"Ativar replay?":"Duração do replay"
                px:44;weight:Font.DemiBold
            }
            ConsoleText {
                text:panel.page==="replayEnable"?
                    "O QuickGaming guarda os últimos instantes da partida a partir de agora. Só os clipes que você salvar vão para a galeria.":
                    "Escolha quanto da partida guardar. Se o trecho for mais curto, você salva o que já estiver disponível."
                px:22;lineHeight:1.22;width:parent.width;wrapMode:Text.WordWrap;color:"#d4d9e1"
            }
            Item {width:1;height:4}
            Rectangle {
                width:parent.width;height:100;radius:23
                color:"#1cffffff";border.color:"#faffffff";border.width:2
                Accessible.role:Accessible.SpinBox
                Accessible.name:"Duração do replay, "+Capture.label(panel.c.draft)
                Accessible.focused:true
                Accessible.onIncreaseAction:panel.ui.command("right")
                Accessible.onDecreaseAction:panel.ui.command("left")
                Row {
                    anchors.centerIn:parent;spacing:18
                    ConsoleText {text:Capture.time(panel.c.draft);px:48;weight:Font.DemiBold;font.features:({"tnum":1})}
                    ConsoleText {text:"min / s";px:17;color:"#bac3d2";anchors.bottom:parent.bottom;anchors.bottomMargin:8}
                }
                Repeater {
                    model:["left","right"]
                    Item {
                        required property int index
                        required property string modelData
                        width:84;height:100
                        x:index?parent.width-width:0
                        Symbol {anchors.centerIn:parent;name:"chevron-"+parent.modelData;size:28}
                        TapHandler {onTapped:panel.ui.command(parent.modelData)}
                    }
                }
            }
            Row {
                anchors.horizontalCenter:parent.horizontalCenter
                spacing:28
                Repeater {
                    model:[15,30,60,120,300,600,900]
                    ConsoleText {
                        required property int modelData
                        text:Capture.label(modelData)
                        px:17;weight:Font.DemiBold
                        color:panel.c.draft===modelData?"white":"#acb5c3"
                        Rectangle {
                            visible:panel.c.draft===parent.modelData
                            y:parent.height+8;width:parent.width;height:3;radius:2;color:"white"
                        }
                        TapHandler {onTapped:panel.ui.command("preset",parent.modelData)}
                    }
                }
            }
            Item {width:1;height:15}
            ConsoleText {text:panel.c.mic?"Áudio com microfone":"Microfone desligado";px:18;color:"#c1c8d3"}
            ConsoleAction {
                title:panel.page==="replayEnable"?"Ativar replay":"Aplicar duração"
                icon:"check";primary:true
                TapHandler {onTapped:panel.ui.command("ok")}
            }
        }
        Column {
            visible:!panel.editing && !heading.visible
            y:55;spacing:25;width:parent.width
            Symbol {
                name:panel.prompt[0]||""
                size:43;color:"#ffbfaa"
            }
            ConsoleText {
                text:panel.prompt[1]||""
                px:42;weight:Font.DemiBold;width:parent.width;wrapMode:Text.WordWrap
            }
            Item {
                visible:panel.stop
                width:parent.width;height:133
                Cover {file:panel.stop?panel.ui.title.still0:"";width:210;height:121;corner:18}
                Column {
                    x:237;y:16;spacing:6
                    ConsoleText {text:panel.ui.label;px:23;width:299}
                    ConsoleText {text:Capture.time(Capture.duration(panel.c));px:38;weight:Font.DemiBold;font.features:({"tnum":1})}
                }
            }
            ConsoleText {
                text:panel.prompt[2]||""
                px:23;lineHeight:1.25;width:parent.width;wrapMode:Text.WordWrap;color:"#d3d8e0"
            }
            Item {width:1;height:9}
            SceneActions {
                ui:panel.ui
                items:panel.prompt[3]||[]
            }
        }
    }
    ConsoleFooter {
        visible:!panel.ui.popup
        ui:panel.ui
        extra:panel.editing?[["LB","Menos"],["RB","Mais"],["↔","Segundos"],["↕","Minutos"]]:
            panel.page==="recordStop"?[["X","Descartar"]]:panel.main?[["X",panel.c.enabled?"Salvar replay":"Ativar replay"],["Y","Galeria"]]:[]
        actions:[["B","Voltar"],["A",panel.action]]
    }
}

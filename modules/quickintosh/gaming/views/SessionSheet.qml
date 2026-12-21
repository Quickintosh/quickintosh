pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: panel
    readonly property var ui:parent.context
    readonly property string page:ui.page
    readonly property bool trophies:page==="achieve"||page==="achievementPin"
    readonly property bool perf:page==="performance"
    readonly property bool confirmation:["quickStop","confirmPower","returnDesktop","gameBlocked"].includes(page)
    readonly property bool lightLevel:page==="brightness"
    readonly property bool windows:page==="gameWindows"||page==="gameSwitch"
    readonly property var actions:({
        sessionMenu:["Jogo atual",[
            ["play","Retomar jogo"],["house","Ir para o Início"],
            ...(ui.runningGames.length>1?[["layers","Jogos abertos",String(ui.runningGames.length)]]:[]),
            ["panels-top-left","Janelas do jogo","2"],
            ["gamepad-2","Perfil do controle","Corrida"],["settings-2","Ajustes do jogo"],["circle-stop","Encerrar jogo","","","#ffbca8"]]],
        power:["Energia",[
            ["house","Voltar ao Início"],["monitor","Ir para a área de trabalho"],["lock-keyhole","Bloquear sessão"],
            ["moon","Suspender"],["rotate-cw","Reiniciar"],["power","Desligar","","","#ffbdaa"]]],
        customStrip:["Personalizar central",[
            ["trophy","Conquistas","+"],["camera","Capturas","+"],["users-round","Amigos","+"],["bell","Notificações","+"],
            ["music-2","Música","+"],["download","Downloads","+"],["volume-2","Áudio","+"],["sliders-horizontal","Ajustes","+"]]],
        quickBluetooth:["Bluetooth",[
            ["bluetooth","Bluetooth","+"],["gamepad-2","DualSense","Conectado","Bateria em 84%"],["headphones","Fones de Pedro","Conectar"],
            ["gamepad-2","Controle Xbox","Conectar"],["plus","Parear dispositivo"]]],
        quickWifi:["Wi-Fi",[
            ["wifi","Wi-Fi","+"],["shield-check","Casa","Conectada","5 GHz"],["lock-keyhole","Sala","Salva"],
            ["lock-keyhole","Visitantes",""],["plus","Outra rede"]]],
        notificationOptions:["Notificações",[
            ["moon","Não Perturbe","-"],["message-circle","Mensagens","+"],["eye-off","Mostrar prévia do texto","-"],
            ["trophy","Conquistas","+"],["download","Downloads","+"],["users-round","Convites","+"],
            ["timer","Tempo na tela","4 segundos"],["panel-top","Posição","Superior direita"]]],
        switchAudio:["Saída de áudio",[
            ["headphones","Fones USB","Em uso","","#9ee9bc"],["monitor","Monitor","HDMI"],["speaker","Alto-falantes","Estéreo"],
            ["bluetooth","Conectar fones"],["sliders-vertical","Equalizador","Pessoal"]]],
        switchProfile:["Perfil do controle",[
            ["gamepad-2","Padrão"],["gauge","Corrida","Em uso","","#a5ebc3"],["crosshair","Precisão"],["hand","Uma mão"],
            ["plus","Novo perfil"]]],
        layoutMenu:["Ordem dos atalhos",[
            ["trophy","Conquistas","1"],["camera","Capturas","2"],["users-round","Amigos","3"],["bell","Notificações","4"],
            ["music-2","Música","5"],["download","Downloads","6"],["volume-2","Áudio","7"],["sliders-horizontal","Ajustes","8"]]],
        sessions:["Partida em andamento",[["play","Retomar "+ui.label],["house","Início"],["library-big","Biblioteca"],["circle-stop","Encerrar jogo"]]]
    })
    readonly property var checks:({
        quickStop:["circle-stop","Encerrar o jogo?","Você pode perder o progresso que ainda não salvou em "+ui.label+".","Continuar jogando","Encerrar"],
        confirmPower:["power","Desligar agora?","Salve sua partida. Os downloads serão interrompidos e a sessão será encerrada.","Voltar","Desligar"],
        returnDesktop:["monitor","Ir para o desktop?","A interface do QuickGaming será fechada. "+(ui.runningGames.length>1?"Os "+ui.runningGames.length+" jogos continuarão em execução.":ui.label+" continuará em execução."),"Ficar no jogo","Ir para o desktop"],
        gameBlocked:["shield-check","Controle em uso","O jogo está recebendo seus comandos. Use o teclado para voltar ou configure uma troca de controle compatível.","Retomar jogo","Ver opções"]
    })
    readonly property var option:actions[page]||["",[]]
    readonly property var check:checks[page]||[]
    readonly property string title:trophies?"Conquistas":perf?"Desempenho":windows?"Janelas do jogo":lightLevel?"Tela":option[0]
    Item {
        id: rail
        x:parent.width-panel.ui.side-543;y:144;width:543
        ConsoleText {text:panel.title;px:41;weight:Font.DemiBold;visible:!panel.confirmation&&!activeTitle.visible}
        ActiveGame {
            id:activeTitle
            visible:panel.page==="sessionMenu"||panel.page==="sessions"
            game:panel.ui.activeGame||panel.ui.title
            duration:game?.elapsed==="Agora"?"":game?.elapsed || "1 h 24 min"
            rest:panel.ui.runningGames.slice(1)
        }
        StreamList {
            visible:!!panel.actions[panel.page]
            y:activeTitle.visible?126:91;width:parent.width;compact:true
            textSize:22;lineHeight:panel.option[1].length>=8?59:panel.option[1].length===7?65:76
            rows:panel.option[1]
            selected:panel.ui.itemIndex
            onChosen:index=>panel.ui.command("row",index)
        }
        Column {
            y:60;spacing:25;visible:panel.confirmation
            Symbol {name:panel.check[0]||"";size:47;color:"#e0e6ef"}
            ConsoleText {text:panel.check[1]||"";px:42;weight:Font.DemiBold;width:539;wrapMode:Text.WordWrap}
            ConsoleText {text:panel.check[2]||"";px:23;lineHeight:1.3;wrapMode:Text.WordWrap;width:528;color:"#dae1ec"}
            Item {width:1;height:9}
            ConsoleAction {title:panel.check[3]||"";primary:true;ring:true}
            ConsoleAction {title:panel.check[4]||""}
        }
        Column {
            visible:panel.trophies
            width:parent.width;y:91;spacing:22
            Item {
                height:32;width:parent.width
                ConsoleText {text:"Firewatch";px:24;weight:Font.DemiBold}
                ConsoleText {text:"6 de 10";px:21;anchors.right:parent.right}
            }
            PlayBar {progress:.6;width:parent.width;numbers:false;tone:"#ffe1a9"}
            Item {height:3;width:1}
            ProgressRows {ui:panel.ui;small:true;width:parent.width;selected:panel.page==="achievementPin"?3:0}
            Row {
                visible:panel.page==="achievementPin"
                spacing:12
                Symbol {name:"pin";size:23}
                ConsoleText {text:"Acompanhar nesta partida";px:19}
            }
        }
        Column {
            visible:panel.perf;y:95;spacing:22
            Row {
                spacing:48
                Repeater {
                    model:[["60","FPS"],["16,7 ms","Quadro"],["64 °C","GPU"]]
                    Column {
                        id: metric
                        required property var modelData
                        spacing:6
                        ConsoleText {text:metric.modelData[0];px:32;weight:Font.DemiBold}
                        ConsoleText {text:metric.modelData[1];px:17;color:panel.ui.secondary}
                    }
                }
            }
            MetricTrace {
                width:543;height:143;maxValue:26;samples:[15,16,16,16,17,16,15,16,18,16,21,16,15,15,16,16,16,15,16,17,15,15,16,16,18,16,16,17,16.7]
            }
            StreamList {
                width:543;compact:true;lineHeight:61;selected:panel.ui.itemIndex
                rows:[["gauge","Perfil","Equilibrado"],["activity","Contador de FPS","-"],["monitor","Limite","60 FPS"],["zap","GameMode","Ativo"]]
            }
        }
        Column {
            visible:panel.lightLevel;y:100;spacing:28
            Row {
                spacing:14
                Symbol {name:"sun";size:27}
                ConsoleText {text:"Brilho";px:23;width:437}
                ConsoleText {text:"68%";px:19}
            }
            PlayBar {width:543;progress:.68;focused:true;elapsed:"0%";total:"100%"}
            Item {height:7;width:1}
            StreamList {
                width:543;compact:true;selected:-1;lineHeight:74
                rows:[["monitor","Tela principal","Monitor interno"],["expand","Resolução","1920 × 1080"],["activity","Taxa de atualização","120 Hz"],
                     ["moon","Luz noturna","-"],["settings-2","Mais ajustes"]]
            }
        }
        Column {
            visible:panel.windows;y:90;spacing:23;width:parent.width
            ConsoleText {text:panel.page==="gameSwitch"?"Qual é a janela da partida?":panel.ui.label;px:23}
            Cover {width:522;height:230;corner:18;file:panel.ui.title.still0}
            StreamList {
                width:543;compact:true;lineHeight:71;selected:panel.ui.itemIndex
                rows:[["gamepad-2",panel.ui.label,"Jogo"],["settings-2","Opções gráficas","Janela do jogo"]]
            }
            ConsoleText {text:"Apenas janelas da partida ficam visíveis.";width:522;wrapMode:Text.WordWrap;px:19;color:"#d2d7e4"}
        }
    }
    ConsoleFooter {
        ui:panel.ui
        extra:panel.trophies?[["X","Acompanhar"],["Y","Ver todas"]]:
            panel.perf?[["Y","Detalhes"]]:panel.page==="customStrip"?[["X","Mover"],["Y","Restaurar"]]:[]
        actions:[["B","Voltar"],["A","Selecionar"]]
    }
}

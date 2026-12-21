pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: job
    readonly property var hub:parent.context
    readonly property var ui:hub.ui
    readonly property string page:ui.page
    readonly property bool confirming: ["cancelDownload","peerWarning","sourceWarning","storeInstall","install"].includes(page)
    readonly property bool failed:["failedJob","diskFull"].includes(page)
    readonly property bool checking:page==="verifying"
    readonly property bool ready:page==="downloadReady"
    readonly property bool waiting:page==="queuedGame"
    readonly property bool paused:page==="pausedJob"
    readonly property bool playing:page==="downloadInfo"
    readonly property bool stopping:page==="cancelDownload"
    readonly property bool review:page==="install"
    readonly property bool peer:page==="peerWarning"
    readonly property bool empty:page==="diskFull"
    readonly property bool byClient:page==="storeInstall"
    readonly property string verb: failed?empty?"Liberar espaço":"Tentar de novo":checking?"Ver arquivos":ready?"Revisar arquivos":waiting?"Baixar agora":paused?"Retomar":"Pausar"
    readonly property string origin: hub.direct?"Acervo pessoal":paused?"Epic Games":"Steam"
    readonly property int percent:waiting?0:ready?100:checking?83:paused?37:failed?42:64
    readonly property string stateTitle:failed?empty?"Espaço insuficiente":"Conexão interrompida":waiting?"Na fila":ready?"Download concluído":paused?"Download pausado":checking?"Verificando arquivos":"Baixando"
    readonly property string measure:failed?empty?"Faltam 8 GB no SSD interno.":"1,55 GB salvos. A retomada preserva o progresso.":checking?"SHA-256   ·   3 de 4 arquivos":waiting?"Depois de Jusant   ·   3,7 GB":ready?"Arquivos verificados   ·   3,7 GB":paused?"2,22 de 6 GB":"9,6 de 15 GB   ·   26,4 MB/s   ·   3 min"
    Item {
        x:job.hub.side;width:job.hub.span;y:206
        Image {
            source:job.hub.title.logo
            width:458;height:182
            horizontalAlignment:Image.AlignLeft
            fillMode:Image.PreserveAspectFit
            mipmap:true
        }
        ConsoleText {y:212;text:job.origin+"   ·   "+(job.hub.direct?"3,7 GB":job.paused?"6 GB":"15 GB");px:23}
        Row {
            y:265;spacing:12
            Symbol {name:"hard-drive";size:23}
            ConsoleText {text:"SSD interno";color:"#d2d7df";px:19}
        }
    }
    Item {
        visible:!job.confirming
        width:631
        x:parent.width-job.hub.side-width
        y:187
        ConsoleText {text:job.stateTitle;px:42;weight:Font.DemiBold}
        ConsoleText {text:job.percent+"%";anchors.right:parent.right;px:34;y:6;weight:Font.DemiBold}
        PlayBar {width:parent.width;y:87;numbers:false;progress:job.percent/100;tone:job.failed?"#ffb293":"#ffffff"}
        ConsoleText {text:job.measure;y:126;px:21;color:"#d3dae4"}
        Row {
            y:207;spacing:15
            ConsoleAction {
                title:job.verb;primary:true;ring:true
                icon:job.failed?"rotate-cw":job.ready||job.checking?"folder-open":job.paused||job.waiting?"play":"pause"
            }
            ConsoleAction {title:job.ready?"Adicionar à biblioteca":"Cancelar";visible:!job.checking}
        }
        StreamList {
            y:335;width:parent.width;compact:true;selected:-1
            rows:job.hub.direct?[
                ["file-archive","Arquivos","4 itens"],["shield-check","Verificação","SHA-256"],["folder","Destino","Jogos / Firewatch"]
            ]:[
                ["folder","Destino",job.paused?"Jogos / Viewfinder":"Steam Library"],
                ["external-link","Gerenciar pela loja",job.origin],["settings-2","Preferências de download",""]
            ]
        }
    }
    Item {
        visible:job.confirming
        width:644
        x:parent.width-job.hub.side-width
        y:184
        Symbol {
            name:job.stopping?"circle-alert":job.peer?"network":job.review?"package-check":job.byClient?"external-link":"file-down"
            size:42;color:job.stopping?"#ffb494":"#f2f5fa"
        }
        ConsoleText {
            text:job.stopping?"Cancelar download?":job.review?"Arquivos baixados":job.peer?"Transferência entre pares":job.byClient?"Continuar na Steam":"Baixar desta fonte?"
            px:44;y:74;weight:Font.DemiBold
        }
        ConsoleText {
            y:164;width:parent.width;wrapMode:Text.WordWrap;px:23;lineHeight:1.24;color:"#e0e4ed"
            text:job.stopping?"O jogo sai da fila. Os arquivos parciais serão mantidos para que você possa retomar depois.":
                 job.review?"Escolha o arquivo do jogo para criar o atalho. Confira a origem antes de executar qualquer instalador.":
                 job.peer?"Outros participantes podem ver seu endereço IP. Durante a transferência, você também envia partes do arquivo.":
                 job.byClient?"A Steam pede confirmação no aplicativo. Salve o jogo antes de voltar à área de trabalho. Os outros downloads continuam na fila.":
                 "Esta cópia vem de uma fonte que você adicionou. Verifique se confia na origem e se tem permissão para usar os arquivos."
        }
        StreamList {
            width:parent.width;y:316;compact:true;selected:job.review?0:-1
            visible:!job.byClient
            rows:job.review?[["file-input","Firewatch.exe","Aplicativo"],["folder","Ver todos os arquivos","4 itens"]]:
                job.stopping?[["trash-2","Apagar arquivos parciais","-"]]:
                job.peer?[["arrow-up","Limite de envio","128 KB/s"],["clock-3","Compartilhar ao terminar","-"]]:
                [["globe","Acervo pessoal","HTTPS"],["hard-drive","SSD interno","218 GB livres"]]
        }
        Row {
            y:job.byClient?337:497;spacing:15
            ConsoleAction {title:job.stopping?"Manter na fila":job.byClient?"Voltar":job.review?"Adicionar à biblioteca":"Baixar";primary:true;ring:!job.review}
            ConsoleAction {title:job.stopping?"Cancelar download":job.byClient?"Ir para a Steam":"Voltar"}
        }
    }
    ConsoleFooter {
        ui:job.ui
        extra:job.confirming?[]:[["Y","Ver fila"]]
        actions:[["B","Voltar"],["A",job.confirming?"Selecionar":job.verb]]
    }
}

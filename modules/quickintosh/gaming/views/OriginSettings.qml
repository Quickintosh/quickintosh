pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: screen
    readonly property var hub:parent.context
    readonly property var ui:hub.ui
    readonly property string page:hub.page
    readonly property bool account:hub.account
    readonly property bool add:page==="addSource"
    readonly property bool preview:page==="sourcePreview"
    readonly property bool remove:page==="removeSource"
    readonly property bool error:page==="sourceError"
    readonly property bool connect:page==="storeConnect"
    readonly property bool info:page==="sourceDetails"
    readonly property var catalog:[
        ["file-json","Acervo pessoal","24 jogos","Arquivo local"],["globe","Arquivo de jogos","12 jogos","HTTPS"],
        ["plus","Adicionar fonte",""]
    ]
    readonly property var accounts:[
        ["library-big","Steam","Conectada","42 jogos","#a5ecc9"],["gamepad-2","Epic Games","Conectada","18 jogos","#a5ecc9"],
        ["disc-3","GOG","Conectar"],["boxes","Amazon Games","Conectar"],["folder","Bibliotecas locais","3 pastas"]
    ]
    readonly property var games:account?["1977170","384190","638230"]:["383870","1977170","753640"]
    Item {
        x:screen.hub.side;y:158;width:screen.hub.span
        visible:!screen.hub.editing
        ConsoleText {text:screen.account?"Contas e bibliotecas":screen.info?"Acervo pessoal":"Fontes de download";px:48;weight:Font.DemiBold}
        Column {
            y:128;width:521;spacing:39
            StreamList {
                visible:!screen.info;width:parent.width
                rows:screen.account?screen.accounts:screen.catalog
                lineHeight:screen.account?75:82
            }
            StreamList {
                visible:screen.info;width:parent.width
                rows:[["eye","Mostrar na loja","+"],["rotate-cw","Atualizar agora"],["file-json","Substituir arquivo"],
                    ["folder-open","Ver arquivo local"],["trash-2","Remover fonte","","","#ffad9e"]]
                lineHeight:71
            }
        }
        Item {
            x:688;y:116;width:parent.width-x
            ConsoleText {text:screen.account?"Steam":screen.info?"Jogos desta fonte":"Acervo pessoal";px:34;weight:Font.DemiBold}
            ConsoleText {y:57;text:screen.account?"42 jogos   ·   Atualizada hoje às 21:43":"24 jogos   ·   Atualizada há 5 min";px:20;color:"#c8cfd9"}
            Row {
                y:122;spacing:18
                Repeater {
                    model:screen.games
                    Cover {
                        required property string modelData
                        file:screen.ui.art[modelData].capsule;width:222;height:125;corner:13
                    }
                }
            }
            StreamList {
                visible:!screen.info
                y:291;width:parent.width-24;compact:true;selected:-1
                rows:screen.account?[["badge-check","Preferir cópias da conta","+"],["rotate-cw","Atualizar biblioteca"],["unplug","Desconectar conta"]]:
                    [["eye","Mostrar na loja","+"],["folder","Origem","acervo.json"],["shield-check","Verificar antes de abrir","+"]]
            }
            ConsoleText {
                y:294;visible:screen.info
                width:parent.width-21;wrapMode:Text.WordWrap;px:22;lineHeight:1.28;color:"#d3dbe4"
                text:"O catálogo é lido de acervo.json. A atualização preserva os jogos que já estão instalados e os downloads em andamento."
            }
        }
    }
    Item {
        x:screen.hub.side;y:165;width:screen.hub.span;visible:screen.add
        ConsoleText {text:"Adicionar fonte";px:49;weight:Font.DemiBold}
        EntryBoard {
            y:109;width:694;numeric:true;selection:"Continuar";icon:"link";accept:"Continuar"
            value:"https://exemplo.org/jogos.json"
        }
        Column {
            x:850;y:114;width:parent.width-x-20;spacing:22
            ConsoleText {text:"Outras opções";px:31;weight:Font.DemiBold}
            StreamList {
                width:parent.width;selected:-1
                rows:[["file-json","Selecionar arquivo JSON"],["clipboard","Colar endereço"],["folder-down","Baixar um único arquivo"]]
            }
            ConsoleText {
                text:"Antes de adicionar uma fonte, você poderá conferir o nome, a quantidade de jogos e os tipos de link."
                wrapMode:Text.WordWrap;lineHeight:1.27;width:parent.width;px:20;color:"#cdd1d9"
            }
        }
    }
    Item {
        x:screen.hub.side;y:172;width:screen.hub.span;visible:screen.hub.editing&&!screen.add
        Column {
            spacing:21;width:649
            Symbol {
                name:screen.error?"circle-alert":screen.connect?"library-big":screen.remove?"trash-2":"file-json"
                size:53;color:screen.remove||screen.error?"#ffaf92":"#c5e8f5"
            }
            ConsoleText {
                text:screen.error?"Fonte indisponível":screen.connect?"Conectar a Steam":screen.remove?"Remover fonte?":"Arquivo de jogos"
                px:49;weight:Font.DemiBold;wrapMode:Text.WordWrap;width:parent.width
            }
            ConsoleText {
                text:screen.error?"O arquivo recebido não contém um catálogo válido. Sua lista atual continua disponível.":
                    screen.connect?"Use a conta conectada ao aplicativo oficial ou escolha um arquivo da biblioteca. O QuickGaming não pede sua senha.":
                    screen.remove?"O acervo sai dos resultados da loja. Os jogos instalados, os downloads e o arquivo original permanecem no dispositivo.":
                    "exemplo.org   ·   12 jogos encontrados"
                px:22;color:"#d0d6e1";width:parent.width-20;lineHeight:1.28;wrapMode:Text.WordWrap
            }
            Item {width:1;height:16}
            Row {
                spacing:17
                ConsoleAction {
                    primary:true;ring:true
                    title:screen.error?"Corrigir endereço":screen.connect?"Continuar":screen.remove?"Manter fonte":"Adicionar fonte"
                }
                ConsoleAction {title:screen.remove?"Remover":"Voltar"}
            }
        }
        Column {
            y:51;x:799;width:parent.width-x-11;spacing:29
            ConsoleText {text:screen.connect?"Dados da biblioteca":screen.remove?"Acervo pessoal":screen.error?"Como corrigir":"Prévia";px:31;weight:Font.DemiBold}
            Row {
                visible:screen.preview||screen.remove;spacing:14
                Repeater {
                    model:screen.games
                    Cover {
                        required property string modelData
                        file:screen.ui.art[modelData].capsule;width:193;height:109;corner:14
                    }
                }
            }
            StreamList {
                width:parent.width;selected:-1;compact:true;lineHeight:69
                rows:screen.connect?[["library-big","Jogos da biblioteca","+"],["clock","Tempo de jogo","-"],["trophy","Conquistas","-"],["file-json","Escolher arquivo local"]]:
                    screen.error?[["link","Verifique o endereço"],["file-json","Escolha outro arquivo"],["rotate-cw","Tente atualizar mais tarde"]]:
                    screen.remove?[["file-json","acervo.json","24 jogos"],["hard-drive","Instalados","6 jogos"]]:
                    [["download","Links diretos","10"],["network","Transferências entre pares","2"],["refresh-cw","Atualizar automaticamente","-"]]
            }
        }
    }
    ConsoleFooter {
        ui:screen.ui
        extra:screen.hub.editing?[]:screen.account?[["X","Atualizar"]]:[["X","Atualizar"],["Y","Adicionar fonte"]]
        actions:[["B","Voltar"],["A",screen.add?"Continuar":screen.preview?"Adicionar":"Selecionar"]]
    }
}

pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: saves
    readonly property var feature:parent.context
    readonly property var ui:feature.ui
    readonly property string page:feature.page
    readonly property bool noFiles:page==="savesEmpty"
    readonly property bool restore:page==="restoreSave"
    readonly property bool conflict:page==="saveConflict"
    readonly property bool backup:page==="backup"
    readonly property string heading:restore?"Restaurar cópia?":backup?"Criar cópia local":conflict?"Escolher versão":"Cópias locais"
    readonly property var entries:[
        ["archive","Hoje às 18:42","32 MB","Automática  ·  Ao sair do jogo"],
        ["archive","Ontem às 21:16","31 MB","Manual"],
        ["archive","Domingo às 16:52","27 MB","Automática  ·  Antes de restaurar"]
    ]
    Item {
        x:saves.feature.margin
        width:saves.feature.span
        y:154
        ConsoleText {text:saves.heading;px:47;weight:Font.DemiBold}
        Column {
            y:125;spacing:26
            Cover {width:467;height:247;file:saves.feature.game.still1;corner:21}
            ConsoleText {text:"Firewatch";px:35;weight:Font.DemiBold}
            Row {
                spacing:11
                Symbol {name:"hard-drive";size:23}
                ConsoleText {text:"Neste dispositivo   ·   "+(saves.noFiles?"Sem cópias":"90 MB");px:20;color:"#dde1e8"}
            }
            ConsoleText {
                visible:!saves.noFiles
                text:"Última cópia hoje às 18:42";px:19;color:"#c5ceda"
            }
        }
        Item {
            x:637;y:96;width:parent.width-x-35
            Column {
                spacing:25
                visible:saves.page==="saveGame"
                ConsoleText {text:"Cópias locais";px:30;weight:Font.DemiBold}
                StreamList {width:732;rows:saves.entries}
                Rectangle {width:732;height:1;color:"#30ffffff"}
                StreamList {
                    width:732;compact:true;selected:-1
                    rows:[["database-backup","Criar ao sair do jogo","+"],["folder","Pasta de dados salvos","Firewatch / Saves"]]
                }
            }
            Column {
                visible:saves.backup||saves.restore||saves.conflict||saves.noFiles
                width:parent.width;spacing:29
                ConsoleText {
                    text:saves.noFiles?"Nenhuma pasta selecionada":saves.conflict?"Duas versões encontradas":saves.restore?"Hoje às 18:42   ·   32 MB":"Nova cópia"
                    px:32;weight:Font.DemiBold
                }
                ConsoleText {
                    text:saves.noFiles?"Escolha a pasta onde o jogo mantém seu progresso para ativar cópias locais.":
                        saves.conflict?"As duas versões diferem. Escolha a que quer usar. A outra será preservada em uma cópia.":
                        saves.restore?"Feche o jogo antes de restaurar. O progresso atual será guardado em uma nova cópia antes de qualquer substituição.":
                        "Os arquivos da pasta escolhida serão copiados neste dispositivo."
                    px:22;width:parent.width-10;wrapMode:Text.WordWrap;lineHeight:1.25;color:"#d6dce3"
                }
                StreamList {
                    visible:saves.conflict||saves.backup
                    width:parent.width-10;compact:true;lineHeight:75
                    rows:saves.conflict?[["hard-drive","Jogo atual","32 MB","Hoje às 18:42"],["archive","Cópia importada","33 MB","Hoje às 19:03"]]:
                        [["folder","Destino","SSD interno"],["pencil-line","Nome","Firewatch  ·  Hoje"],["clock","Manter","Últimas 5 cópias"]]
                }
                Row {
                    spacing:17
                    ConsoleAction {title:saves.noFiles?"Escolher pasta":saves.restore?"Manter progresso":saves.conflict?"Usar selecionada":"Criar cópia";primary:true}
                    ConsoleAction {title:saves.restore?"Restaurar":"Voltar"}
                }
            }
        }
    }
    ConsoleFooter {
        ui:saves.ui
        extra:saves.page==="saveGame"?[["X","Criar cópia"],["Y","Importar"],["☰","Opções"]]:[]
        actions:[["B","Voltar"],["A",saves.page==="saveGame"?"Restaurar":"Selecionar"]]
    }
}

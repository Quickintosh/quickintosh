pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: record
    readonly property var lib:parent.context
    readonly property var ui:lib.ui
    readonly property bool playlist:lib.page==="playlist"
    MusicHeader {library:record.lib;section:record.playlist?"Playlists":"Álbuns"}
    Item {
        width:record.lib.span;x:record.lib.margin;y:158
        Cover {
            file:record.lib.artwork
            width:358;corner:23
        }
        ConsoleText {text:record.playlist?"Noite na estrada":"Hurry Up, We’re Dreaming";y:391;px:40;weight:Font.DemiBold;width:577}
        ConsoleText {text:record.playlist?"Pedro   ·   18 faixas   ·   1 h 11 min":"M83   ·   2011   ·   22 faixas";y:456;px:21;color:"#ccd0db"}
        Row {
            y:523;spacing:14
            ConsoleAction {title:"Ouvir";icon:"play";primary:true}
            ConsoleAction {icon:"shuffle"}
            ConsoleAction {icon:record.playlist?"pencil-line":"heart"}
            ConsoleAction {icon:"ellipsis"}
        }
        Item {
            x:620;width:parent.width-x
            ConsoleText {text:record.playlist?"Ordem da playlist":"Disco 1";px:29;weight:Font.DemiBold}
            Row {
                spacing:9;y:6;anchors.right:parent.right
                Symbol {name:"list-filter";size:22}
                ConsoleText {text:"Ordenar";px:18}
            }
            SongList {
                ui:record.ui;width:parent.width;y:66;menu:true
                current:record.ui.itemIndex;playing:record.playlist?0:1
                tracks:record.playlist?record.ui.songs:record.lib.recordTracks
                compact:!record.playlist;small:true;numbers:!record.playlist;album:!record.playlist
            }
        }
    }
    ConsoleFooter {
        ui:record.ui
        extra:record.playlist?[["X","Mover"],["Y","Adicionar músicas"],["☰","Opções"]]:[["X","Adicionar à fila"],["Y","Salvar álbum"],["☰","Opções"]]
        actions:[["B","Voltar"],["A","Ouvir"]]
    }
}

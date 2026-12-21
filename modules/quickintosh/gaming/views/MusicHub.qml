pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: hub
    readonly property var lib:parent.context
    readonly property var ui:lib.ui
    readonly property bool artist:["artist","artistRadio"].includes(lib.page)
    readonly property bool radio:lib.page==="artistRadio"
    readonly property bool saved:["musicShelf","musicHistory"].includes(lib.page)
    readonly property bool history:lib.page==="musicHistory"
    readonly property var picks:[
        ["Currents","Tame Impala","currents"],["Discovery","Daft Punk","discovery"],
        ["Depression Cherry","Beach House","depression"],["Fantasy","M83","fantasy"],["Saturdays = Youth","M83","youth"],
        ["Before the Dawn Heals Us","M83","dawn"]
    ]
    Cinema {
        visible:hub.artist
        picture:hub.lib.covers.m831
        mass:.91;end:.81;leftEdge:.66
    }
    ConsoleNav {
        visible:!hub.artist
        ui:hub.ui;current:3
    }
    MusicHeader {visible:hub.artist;library:hub.lib}
    Item {
        x:hub.lib.margin;y:157;width:hub.lib.span
        visible:!hub.artist&&!hub.saved
        Cover {width:225;file:hub.lib.covers.midnight;corner:20}
        Column {
            x:265;spacing:7;y:13
            Row {
                spacing:10
                Symbol {name:"audio-lines";size:22;anchors.verticalCenter:parent.verticalCenter}
                ConsoleText {text:"Tocando agora";px:19}
            }
            ConsoleText {text:"Midnight City";px:56;weight:Font.DemiBold}
            ConsoleText {text:"M83  ·  Hurry Up, We’re Dreaming";px:21;color:"#dddde7"}
            Item {width:1;height:11}
            Row {
                spacing:15
                ConsoleAction {icon:"pause";title:"Pausar";primary:true;mini:true}
                ConsoleAction {icon:"list-music";title:"Fila";mini:true}
                ConsoleAction {icon:"mic-vocal";title:"Letra";mini:true}
            }
        }
        StreamList {
            anchors.right:parent.right;width:381;y:8
            rows:[["search","Buscar música",""],["library-big","Sua coleção",""],["list-video","Vídeos e capturas",""]]
            compact:true;selected:-1
        }
    }
    AlbumRail {
        visible:!hub.artist&&!hub.saved
        library:hub.lib
        entries:hub.picks
        heading:"Ouvir de novo"
        width:hub.lib.span;x:hub.lib.margin;y:426
    }
    Item {
        x:hub.lib.margin;y:155;width:hub.lib.span
        visible:hub.artist
        Row {
            spacing:12
            Symbol {name:hub.radio?"radio":"music-2";size:22}
            ConsoleText {text:hub.radio?"Rádio do artista":"Artista";px:20}
        }
        ConsoleText {y:36;text:"M83";px:86;weight:Font.Bold;font.letterSpacing:-3}
        Row {
            spacing:15;y:164
            ConsoleAction {title:hub.radio?"Ouvir rádio":"Ouvir";primary:true;icon:"play"}
            ConsoleAction {title:hub.radio?"Salvar playlist":"Rádio";icon:hub.radio?"list-plus":"radio"}
            ConsoleAction {icon:"heart"}
        }
        Item {
            y:306;width:parent.width
            AlbumRail {width:789;library:hub.lib;entries:hub.lib.albums;heading:hub.radio?"Também na estação":"Álbuns";current:-1}
            Item {
                x:885;width:parent.width-x
                ConsoleText {text:hub.radio?"Próximas faixas":"Mais ouvidas";px:28;weight:Font.DemiBold}
                SongList {
                    ui:hub.ui;y:62;width:parent.width;small:true;compact:true
                    tracks:hub.radio?hub.ui.songs.slice(1,5):hub.lib.results.slice(0,4)
                }
            }
        }
    }
    Item {
        visible:hub.saved
        x:hub.lib.margin;width:hub.lib.span;y:156
        ConsoleText {text:"Sua coleção";px:49;weight:Font.DemiBold}
        StreamList {
            y:108;width:408;compact:true
            rows:[["heart","Curtidas","48"],["list-music","Playlists","7"],["disc-3","Álbuns","24"],
                ["users-round","Artistas","16"],["clock-3","Histórico",""],["hard-drive","Neste dispositivo","64"],["folder-down","Importar músicas",""]]
            selected:hub.history?4:1
        }
        Item {
            x:575;width:parent.width-x
            ConsoleText {text:hub.history?"Hoje":"Playlists";px:34;weight:Font.DemiBold;y:15}
            SongList {
                ui:hub.ui;y:103;width:parent.width;current:-1;menu:true;small:true
                tracks:hub.history?hub.ui.songs:[["Noite na estrada","18 músicas","midnight","1 h 11 min"],["Última volta","13 músicas","currents","52 min"],
                    ["Calma","24 músicas","depression","1 h 36 min"],["Para explorar","9 músicas","youth","42 min"],
                    ["Clássicos","16 músicas","discovery","1 h 04 min"],["Foco","12 músicas","dawn","57 min"]]
            }
        }
    }
    ConsoleFooter {
        ui:hub.ui
        extra:hub.saved?[["X","Nova playlist"],["Y","Importar"]]:[["X","Adicionar à fila"],["Y","Buscar"],["☰","Opções"]]
        actions:[["B","Voltar"],["A",hub.artist?"Ouvir":hub.saved?"Abrir":"Ver álbum"]]
    }
}

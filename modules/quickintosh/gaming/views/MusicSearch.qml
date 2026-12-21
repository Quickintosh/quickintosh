pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: view
    readonly property var lib:parent.context
    readonly property var ui:lib.ui
    readonly property bool editing:lib.page==="musicSearch"
    readonly property bool offline:lib.page==="musicOffline"
    readonly property bool unavailable:lib.page==="songMissing"
    MusicHeader {library:view.lib}
    Item {
        x:view.lib.margin;y:149
        width:view.lib.span
        ConsoleText {text:"Buscar";px:48;weight:Font.DemiBold;visible:view.editing}
        EntryBoard {
            visible:view.editing
            width:683;y:92
            value:"M83";selection:"Buscar"
        }
        Item {
            visible:!view.editing
            width:parent.width
            Row {
                spacing:17
                Symbol {name:"search";size:32;anchors.verticalCenter:parent.verticalCenter}
                ConsoleText {text:"M83";px:46;weight:Font.DemiBold}
            }
            Row {
                anchors.right:parent.right;spacing:9
                Repeater {
                    model:["Tudo","Faixas","Artistas","Álbuns","Playlists"]
                    ConsoleAction {
                        required property int index
                        required property string modelData
                        title:modelData;mini:true;active:index===0
                        color:index===0?"#33ffffff":"transparent";border.color:index===0?"#4cffffff":"transparent"
                    }
                }
            }
            Column {
                visible:!view.offline&&!view.unavailable
                y:106;spacing:39
                width:614
                Item {
                    width:parent.width;height:156
                    Avatar {photo:view.lib.covers.m831;size:156;status:false}
                    Column {
                        x:188;y:9;spacing:7
                        ConsoleText {text:"Artista";px:18;color:"#c4cbd4"}
                        ConsoleText {text:"M83";px:47;weight:Font.DemiBold}
                        Row {spacing:12;ConsoleAction {title:"Ver artista";mini:true} ConsoleAction {icon:"heart";mini:true} }
                    }
                }
                AlbumRail {
                    width:parent.width
                    heading:"Álbuns"
                    current:-1
                    entries:view.lib.albums.slice(0,3)
                    library:view.lib
                }
            }
            Column {
                visible:view.offline||view.unavailable
                y:184;spacing:17
                Symbol {name:view.offline?"wifi-off":"cloud-off";size:43}
                ConsoleText {text:view.offline?"Você está offline":"Faixa indisponível";px:39;weight:Font.DemiBold}
                ConsoleText {
                    text:view.offline?"Mostrando apenas as músicas deste dispositivo.":"Escolha outra versão ou um serviço conectado."
                    px:21;width:550;wrapMode:Text.WordWrap;color:"#d5d9e3"
                }
                Item {width:1;height:9}
                ConsoleAction {title:view.offline?"Verificar rede":"Outras versões";primary:true}
            }
        }
        Item {
            width:view.editing?561:650
            anchors.right:parent.right
            y:view.editing?31:88
            ConsoleText {text:view.editing?"Sugestões":view.offline?"Neste dispositivo":view.unavailable?"Outras músicas":"Músicas";px:28;weight:Font.DemiBold}
            SongList {
                y:64;ui:view.ui;width:parent.width
                current:view.editing||view.offline||view.unavailable?-1:0
                tracks:view.offline?view.lib.results.slice(0,3):view.unavailable?view.lib.results.slice(1):view.lib.results
                small:true;line:view.editing?69:67;menu:!view.editing
            }
        }
    }
    ConsoleFooter {
        ui:view.ui
        extra:view.editing?[["X","Apagar"],["Y","Espaço"]]:[["X","Adicionar à fila"],["Y","Editar busca"],["☰","Opções"]]
        actions:[["B","Voltar"],["A",view.editing?"Buscar":view.offline||view.unavailable?"Abrir":"Ouvir"]]
    }
}

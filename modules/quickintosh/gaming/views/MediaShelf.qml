pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: shelf
    readonly property var lib:parent.context
    readonly property var ui:lib.ui
    readonly property var art:ui.art
    readonly property bool clips:ui.page==="clips"
    readonly property bool apps:ui.page==="mediaApps"
    readonly property var collection:[
        [art["1551360"].still1,"Forza Horizon 5","Hoje, 21:36","0:42"],
        [art["683320"].still0,"GRIS","Ontem, 20:04"],
        [art["1977170"].still2,"Jusant","Domingo, 13:25","1:48"],
        [art["383870"].still1,"Firewatch","Sábado, 22:19"]
    ]
    Cinema {
        picture:shelf.clips?shelf.collection[0][0]:shelf.lib.covers.m831
        leftEdge:.76;mass:.8;rightEdge:shelf.apps;end:shelf.apps?1:.78
    }
    Rectangle {visible:shelf.apps;anchors.fill:parent;color:"#6d080a16"}
    ConsoleNav {visible:!shelf.apps;ui:shelf.ui;current:3}
    MusicHeader {visible:shelf.apps;library:shelf.lib;section:"Mídia"}
    Item {
        x:shelf.lib.margin;width:shelf.lib.span;y:174;visible:!shelf.apps
        Row {
            spacing:12
            Symbol {name:shelf.clips?"video":"music-2";size:23;anchors.verticalCenter:parent.verticalCenter}
            ConsoleText {text:shelf.clips?"Capturas recentes":"Vídeos de música";px:21}
        }
        ConsoleText {text:shelf.clips?"Salto no deserto":"Midnight City";px:68;y:45;font.letterSpacing:-1.7;weight:Font.Bold}
        ConsoleText {text:shelf.clips?"Forza Horizon 5   ·   0:42":"M83   ·   Videoclipe";px:22;y:142}
        Row {
            y:208;spacing:15
            ConsoleAction {title:"Reproduzir";icon:"play";primary:true}
            ConsoleAction {title:shelf.clips?"Todos os jogos":"Aplicativos";icon:shelf.clips?"gamepad-2":"layout-grid"}
            ConsoleAction {icon:"ellipsis"}
        }
    }
    MediaRail {
        visible:!shelf.apps;x:shelf.lib.margin;width:shelf.lib.span;y:491
        ui:shelf.ui;items:shelf.collection;detail:shelf.clips;heading:shelf.clips?"Minha galeria":"Capturas e clipes"
    }
    Item {
        visible:shelf.apps;x:shelf.lib.margin;width:shelf.lib.span;y:193
        ConsoleText {text:"Aplicativos de mídia";px:53;weight:Font.DemiBold}
        ConsoleText {text:"Escolha os aplicativos que aparecem na aba Mídia.";width:446;wrapMode:Text.WordWrap;lineHeight:1.28;y:103;px:24;color:"#e0e5ee"}
        StreamList {
            width:643;anchors.right:parent.right;anchors.rightMargin:20;lineHeight:74
            rows:[["play","VLC","+"],["music-2","Spotify","+"],["clapperboard","mpv","-"],["radio","Podcasts","-"],
                ["folder-open","Biblioteca de vídeos"],["plus","Adicionar aplicativo"]]
        }
    }
    ConsoleFooter {
        ui:shelf.ui
        extra:shelf.apps?[]:shelf.clips?[["X","Recortar"],["Y","Compartilhar"],["☰","Opções"]]:[["X","Aplicativos"],["Y","Pesquisar"],["☰","Opções"]]
        actions:[["B","Voltar"],["A",shelf.clips?"Reproduzir":shelf.apps?"Alterar":"Abrir galeria"]]
    }
}

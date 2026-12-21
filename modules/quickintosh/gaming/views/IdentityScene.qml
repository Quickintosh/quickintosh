pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: identity
    readonly property var social:parent.context
    readonly property var ui:social.ui
    readonly property string page:ui.page
    readonly property bool selectPlayer:page==="selectProfile"
    readonly property bool create:page==="newProfile"
    readonly property bool hide:page==="privacy"
    readonly property bool avatar:page==="profileAvatars"
    readonly property bool art:page==="profileArt"
    readonly property bool share:page==="shareProfile"
    readonly property bool statusPage:page==="status"
    readonly property bool remove:page==="profileRemove"
    readonly property string heading:hide?"Privacidade":avatar?"Escolher foto":art?"Fundo do perfil":share?"Compartilhar perfil":statusPage?"Definir status":remove?"Remover perfil?":create?"Criar perfil":"Editar perfil"
    readonly property var options:hide?[
        ["user-round","Perfil","Amigos"],["radio","Atividade atual","Amigos"],["clock-3","Tempo de jogo","Só eu"],
        ["trophy","Conquistas","Amigos"],["library-big","Biblioteca","Só eu"],["message-circle","Mensagens","Amigos"],
        ["eye-off","Exibir texto durante a partida","-"],["ban","Pessoas bloqueadas","0"]
    ]:statusPage?[
        ["circle-check","Disponível","","Amigos podem ver você online.","#90ebbc"],
        ["clock","Ausente","","Você continua recebendo mensagens."],
        ["moon","Não Perturbe","","Sem avisos durante a partida."],
        ["eye-off","Aparecer offline","","Sua atividade fica oculta."]
    ]:[
        ["user-round","Nome","Pedro"],["camera","Foto do perfil"],["image","Imagem de fundo"],["radio","Status","Disponível"],
        ["shield","Privacidade"],["users-round","Trocar perfil"],["trash-2","Remover deste dispositivo","","","#ffad99"]
    ]
    readonly property var available:[social.me,["Ana","@ana",ui.art["683320"].banner],["Visitante","Sessão local",ui.art["638230"].banner],["Adicionar perfil","",""]]
    readonly property var photos:[social.me[2],ui.art["383870"].banner,ui.art["1977170"].still2,ui.art["384190"].still2,ui.art["1551360"].still1,ui.art["683320"].still1,ui.art["753640"].still0,ui.art["1382070"].still2,ui.art["638230"].banner,ui.art["384190"].still1,ui.art["1977170"].still0,ui.art["383870"].still2]
    Item {
        visible:identity.selectPlayer
        anchors.fill:parent
        ConsoleText {y:209;anchors.horizontalCenter:parent.horizontalCenter;text:"Quem vai jogar?";px:52;weight:Font.DemiBold}
        Row {
            y:349;anchors.horizontalCenter:parent.horizontalCenter
            spacing:78
            Repeater {
                model:identity.available
                Item {
                    id: user
                    required property var modelData
                    required property int index
                    width:197;height:width
                    Avatar {visible:user.index!==3;size:user.width;photo:user.modelData[2];status:false}
                    Rectangle {
                        visible:user.index===3
                        anchors.fill:parent;radius:width/2;color:"#14ffffff";border.color:"#51ffffff"
                        Symbol {name:"plus";size:56;anchors.centerIn:parent}
                    }
                    FocusFrame {visible:user.index===0;corner:parent.width/2;space:10}
                    ConsoleText {text:user.modelData[0];anchors.horizontalCenter:parent.horizontalCenter;y:231;px:26;weight:Font.DemiBold}
                    ConsoleText {text:user.modelData[1];anchors.horizontalCenter:parent.horizontalCenter;y:276;px:19;color:"#c4cdd9"}
                }
            }
        }
    }
    Item {
        visible:!identity.selectPlayer
        x:identity.ui.side;width:parent.width-2*x;y:160
        ConsoleText {text:identity.heading;px:48;weight:Font.DemiBold}
        Column {
            y:125;spacing:13
            Avatar {photo:identity.create?identity.photos[5]:identity.social.me[2];size:192;status:!identity.create}
            Item {width:1;height:5}
            ConsoleText {text:identity.create?"Ana":identity.social.me[0];px:40;weight:Font.DemiBold}
            ConsoleText {text:identity.create?"Perfil local":identity.social.me[1];px:21;color:"#d6d9e6"}
            Item {width:1;height:8}
            ConsoleText {
                width:477;wrapMode:Text.WordWrap;lineHeight:1.22;color:"#cdd1df";px:20
                text:identity.create?"Você pode adicionar amigos depois.":identity.hide?"Escolha quem vê seu progresso e pode entrar em contato.":identity.remove?"Somente o perfil selecionado será removido. Os jogos permanecerão neste dispositivo.":
                    identity.share?"Compartilhe o convite apenas com quem você conhece.":"Seu nome e sua imagem aparecem para os amigos que você adicionar."
            }
        }
        Item {
            width:700;x:parent.width-width-15;y:76
            StreamList {
                visible:!identity.art&&!identity.avatar&&!identity.share&&!identity.remove&&!identity.create
                width:parent.width
                compact:!identity.statusPage
                lineHeight:identity.hide?61:identity.statusPage?89:69
                rows:identity.options
            }
            EntryBoard {visible:identity.create;y:53;width:parent.width;value:"Ana";icon:"user-round";selection:"Continuar";accept:"Continuar"}
            Column {
                visible:identity.avatar||identity.art;y:35;spacing:27
                Grid {
                    columns:identity.art?3:4;spacing:26
                    Repeater {
                        model:identity.photos.slice(0,identity.art?9:12)
                        Item {
                            id: image
                            required property int index
                            required property string modelData
                            width:identity.art?210:124;height:identity.art?117:124
                            Cover {file:image.modelData;width:parent.width;height:parent.height;corner:identity.art?15:width/2}
                            FocusFrame {visible:image.index===0;corner:identity.art?15:width/2}
                        }
                    }
                }
                ConsoleAction {title:"Escolher um arquivo";icon:"folder-open";mini:true}
            }
            Column {
                visible:identity.share;y:62;spacing:22
                ConsoleText {text:"Convite pessoal";px:34;weight:Font.DemiBold}
                ConsoleText {text:"Lima  ·  Lua  ·  Neve";px:41;weight:Font.DemiBold}
                ConsoleText {
                    text:"Copie o convite completo. Estas palavras servem para conferir sua identidade com a outra pessoa. O convite expira em 15 minutos."
                    width:634;wrapMode:Text.WordWrap;lineHeight:1.22;px:22;color:identity.ui.secondary
                }
                Item {width:1;height:16}
                Row {spacing:15;ConsoleAction {title:"Copiar convite";icon:"copy";primary:true} ConsoleAction {title:"Revogar"}}
            }
            Column {
                visible:identity.remove;y:105;spacing:27
                ConsoleText {text:"Remover Pedro deste dispositivo";px:32;weight:Font.DemiBold}
                ConsoleText {
                    width:595;wrapMode:Text.WordWrap;lineHeight:1.22
                    text:"Guarde uma cópia do perfil se quiser recuperar seus contatos e conversas depois."
                    px:22;color:identity.ui.secondary
                }
                Row {spacing:16;ConsoleAction {title:"Voltar";primary:true} ConsoleAction {title:"Fazer cópia"} ConsoleAction {title:"Remover"}}
            }
        }
    }
    ConsoleFooter {
        ui:identity.ui
        extra:identity.selectPlayer?[["X","Editar perfil"]]:identity.create?[["X","Apagar"],["Y","Espaço"]]:identity.page==="profileEdit"?[["X","Compartilhar"]]:[]
        actions:[["B","Voltar"],["A",identity.create?"Continuar":identity.share?"Copiar":"Selecionar"]]
    }
}

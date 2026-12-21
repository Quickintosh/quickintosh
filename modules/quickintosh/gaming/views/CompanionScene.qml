pragma ComponentBehavior: Bound
import QtQuick
import "CompanionPages.js" as Catalog

Item {
    id:screen
    readonly property var ui:parent.context
    readonly property string page:ui.page
    readonly property var spec:Catalog.pages[page]
    readonly property var dialog:Catalog.actions[page]
    readonly property var form:Catalog.entry[page]
    readonly property var info:spec||dialog||form
    readonly property string section:info?.[0]||""
    readonly property bool social:section==="Social"
    readonly property bool audio:section==="Música"
    readonly property bool record:section==="Capturas"
    readonly property bool library:section==="Bibliotecas"
    readonly property bool downloads:section==="Downloads"
    readonly property bool group:social&&["groupName","partyEdit","partyMembers","partyInvite","leaveGroup","confirmShare"].includes(page)
    readonly property bool playlist:page.startsWith("playlist")||page==="deleteList"||page==="exportList"
    readonly property bool activeNetwork:page==="peerInfo"||page==="downloadConsent"
    readonly property bool warning:!!dialog && ["badHash","sourceUnavailable","friendInvalid","saveError","downloadOffline","sourceExpired","playerGone","voiceLost","accountExpired"].includes(page)
    readonly property var game:ui.art[record?"1551360":social?"683320":library?"1977170":"383870"]
    readonly property var song:ui.resourcesModel.music
    readonly property url art:audio?song.midnight:game.banner
    Loader {
        active:screen.social||screen.record||screen.library||screen.downloads||screen.section==="Dados salvos"||screen.section==="Conquistas"
        anchors.fill:parent
        sourceComponent: Cinema {
            picture:screen.record?screen.game.still0:screen.social?screen.game.still1:screen.art
            end:1;mass:.95;rightEdge:true;leftEdge:screen.social?.89:.68
        }
    }
    Loader {
        active:screen.audio||!!screen.form;anchors.fill:parent
        sourceComponent:Atmosphere {picture:screen.art;amount:.78}
    }
    Rectangle {
        anchors.fill:parent
        color:screen.dialog?"#a6080a12":screen.social?"#5d090b14":screen.audio?"#14060915":"#74070a12"
    }
    Component {
        id:product
        Item {
            Image {
                anchors.fill:parent
                visible:!screen.audio&&!screen.social&&!screen.record&&!screen.activeNetwork
                source:visible?screen.game.logo:""
                horizontalAlignment:Image.AlignLeft;fillMode:Image.PreserveAspectFit;mipmap:true
            }
            Cover {
                visible:screen.record;file:visible?screen.game.still0:""
                height:parent.height;width:height*1.78;corner:20
                Rectangle {
                    anchors.bottom:parent.bottom;anchors.right:parent.right;anchors.margins:13
                    color:"#ce080f18";radius:8;width:77;height:37
                    ConsoleText {anchors.centerIn:parent;text:"00:30";px:19}
                }
            }
            Cover {
                visible:screen.audio&&!screen.playlist;file:visible?screen.art:""
                height:parent.height;width:height;corner:20
            }
            Grid {
                visible:screen.playlist
                columns:2;spacing:5
                Repeater {
                    model:screen.playlist?["midnight","currents","discovery","youth"]:[]
                    Cover {
                        required property string modelData
                        file:screen.song[modelData];width:121;corner:12
                    }
                }
            }
            Row {
                visible:screen.social
                spacing:-28
                Repeater {
                    model:screen.social?screen.group?["1977170","683320","638230"]:["683320"]:[]
                    Avatar {
                        required property string modelData
                        photo:screen.ui.art[modelData].banner;size:146
                        status:!screen.group && screen.page!=="blockedContacts"
                    }
                }
            }
            MetricTrace {
                visible:screen.activeNetwork
                width:469;height:198
                samples:[7,10,13,14,15,12,15,20,21,19,17,16,14,17,14,16,17,20,21,19,17,18];maxValue:25
            }
        }
    }
    FeaturePage {
        visible:!screen.form
        ui:screen.ui;anchors.fill:parent;parentTitle:screen.section
        note:screen.social?"Pedro":screen.audio?"Música":screen.record?"Galeria":"QuickGaming"
        title:screen.info?.[1]||""
        description:screen.info?.[2]||""
        centered:!!screen.dialog
        fields:screen.spec?.[3]||[]
        icon:screen.warning?"triangle-alert":screen.social?"users-round":screen.audio?"music-2":screen.record?"video":screen.library?"library-big":screen.downloads?"download":"archive"
        visual:screen.spec?product:null
        visualHeight:screen.audio?253:screen.record?231:screen.social?161:screen.activeNetwork?207:144
        actions:screen.dialog?[[screen.dialog[3]]].concat(screen.dialog[5]?[[screen.dialog[5]]]:[]):[]
        extra:screen.page==="playlistOrder"?[["X","Mover"]]:screen.page==="transferFiles"?[["X","Inverter seleção"]]:[]
    }
    SectionHeader {visible:!!screen.form;title:screen.section;ui:screen.ui}
    Column {
        visible:!!screen.form;anchors.horizontalCenter:parent.horizontalCenter
        width:964;y:147;spacing:26
        ConsoleText {text:screen.form?.[1]||"";px:45;weight:Font.DemiBold}
        EntryBoard {
            value:screen.form?.[2]||"";accept:screen.form?.[3]||""
            width:parent.width;selection:accept
            icon:screen.audio?"music-2":screen.social?"user-round":screen.downloads?"link":"pencil"
        }
    }
    ConsoleFooter {
        visible:!!screen.form;ui:screen.ui
        extra:[["X","Apagar"],["Y","Colar"]]
        actions:[["B","Voltar"],["A",screen.form?.[3]||"Confirmar"]]
    }
}

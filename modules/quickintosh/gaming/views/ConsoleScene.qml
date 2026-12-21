pragma ComponentBehavior: Bound
import QtQuick
import "LibraryData.js" as Library
import "GameOptions.js" as Options
import "CaptureFlow.js" as Capture
import "SystemPages.js" as Settings
import "ControllerMaps.js" as Maps
import "PadPages.js" as Pads
import "CompanionPages.js" as Companion

Item {
    id: scene
    required property var resourcesModel
    required property string page
    signal requested(string action, int index)
    function command(action,index=-1) {requested(action,index)}
    property var preferences: ({})
    readonly property bool companion:Companion.has(page)
    readonly property bool padPage:Pads.has(page)
    readonly property bool mapPage:!!Maps.devices[page]
    readonly property bool systemPage:Settings.has(page)
    property var captureState:Capture.fresh()
    readonly property bool captures:Capture.has(page)
    property bool motion: true
    property bool whiteTest: false
    // Session order is independent of library selection. Never count launcher windows.
    property var runningGames: []
    readonly property var activeGame: runningGames[0] || null
    readonly property string activeGameId: activeGame?.id || ""
    property string targetId: "383870"
    property int selectedGame: 0
    property int itemIndex: 0
    property int actionIndex: 0
    property string region:"cards"
    property bool headerFocus: false
    readonly property bool inGame:page==="inGame"
    function openGame(id) {return runningGames.find(game=>game.id===id) || null}
    readonly property bool switching: ["anotherGame","openGames","closeGame","closingGame","closeFailed","closedGames"].includes(page)
    readonly property var art: resourcesModel.art
    property real compactScale: Math.min(width / 1600, height / 900)
    readonly property bool transfer:["downloads","downloadInfo","downloadOrder","cancelDownload","queueEmpty","queuedGame","pausedJob","failedJob","downloadReady","verifying","storeInstall","install","sourceWarning","peerWarning","removeSource","sources","addSource","sourcePreview","storage","network","storeAccount","storeConnect","moveGame","diskFull","sourceDetails","sourceError","storageGames","schedule","limits","queueHistory"].includes(page)
    readonly property bool sessions:["power","confirmPower","achieve","achievementPin","performance","brightness","quickBluetooth","quickWifi","gameWindows","customStrip","quickStop","returnDesktop","gameBlocked","gameSwitch","sessionMenu","switchAudio","switchProfile","layoutMenu","notificationOptions","sessions"].includes(page)
    readonly property bool cinema:["detail","opening","startError","startDelay","resumeHome","saveGame","backup","restoreSave","savesEmpty","saveConflict","awards","awardView","playtime","artGallery","imageFull","trailer","captureGallery","captureFull","trim","shareCapture","deleteCapture"].includes(page)
    readonly property bool gameSettings:Options.has(page)
    readonly property bool browse:Library.has(page)
    readonly property bool store: ["shop","owned","unowned","origin","source","library","quickHome"].includes(page)
    readonly property bool social: ["social","friends","friendCard","chat","addFriend","profile","profileEdit","newProfile","selectProfile","shareProfile","requests","nearby","privacy","block","friendGames","friendAwards","group","chatWrite","voice","offline","friendInvite","quickReply","profileAvatars","profileArt","pending","status","messages","sendInvite","profileRemove","party","friendsEmpty"].includes(page)
    readonly property bool fullMusic: inMusic && !sheet && page!=="player"
    readonly property bool full: companion || padPage || mapPage || systemPage || gameSettings || browse || switching || cinema || transfer || store || (social && !sheet) || fullMusic
    readonly property bool inMusic: ["player","queue","song","lyrics","sound","musicFind","musicBrowse","record","artist","playlist","songActions","musicVideo","mix","trackSettings","musicImports","artistRadio","audioOutputs","musicShelf","addToPlaylist","sleep","musicOffline","lyricSettings","musicHistory","customEq","mediaVideo","clips","mediaApps","musicSearch","musicSources","songMissing"].includes(page)
    readonly property bool inAlerts: ["inbox","alert","trophy","message","installed","invite","nowPlaying","quiet"].includes(page)
    readonly property bool popup: Capture.isToast(page) || inAlerts && !["inbox","alert"].includes(page)
    readonly property bool quick: ["mix","quickSettings","pads","inGameDownloads"].includes(page)
    readonly property bool sheet: captures && !popup || sessions || ["friends","chat","voice","quickReply"].includes(page) || quick || ["queue","inbox","alert"].includes(page)
    readonly property string playing: activeGameId || ( ["trophy","alert","inbox","achieve","achievementPin"].includes(page) ? "383870" : "1551360" )
    readonly property var background: playing==="1551360" ? art[playing].still0 : art[playing].still2
    readonly property var title: art[playing]
    readonly property string label: title.title
    readonly property color secondary: "#c7cbd3"
    readonly property color muted: "#a6acb8"
    readonly property real frame: width / compactScale
    readonly property real shortEdge: height / compactScale
    readonly property real side: Math.max(82,(frame-1580)/2+80)
    readonly property string icon: page==="center" ? (["house","gamepad-2","trophy","camera","","users-round","bell","music-2","download","","volume-2","sliders-horizontal","power"][itemIndex]||"gamepad-2") : inMusic ? "music-2" : "bell"
    readonly property var songs: [
        ["Midnight City","M83","midnight","4:03"],
        ["The Less I Know the Better","Tame Impala","currents","3:36"],
        ["Space Song","Beach House","depression","5:20"],
        ["Something About Us","Daft Punk","discovery","3:52"],
        ["Outro","M83","midnight","4:07"],
        ["Let It Happen","Tame Impala","currents","7:47"]
    ]
    property real clockMs:1100
    property bool departing:false
    property bool backwards:false
    property string previousPage:""
    property var cues:[]
    readonly property bool zoomArt:full && (!previousPage || !["quickHome","anotherGame"].includes(previousPage) ||
                                          !["quickHome","anotherGame"].includes(page))
    readonly property bool customMotion:switching || store || startMotion || inGame || sheet || page==="center" || popup || page==="player"
    readonly property bool startMotion:page==="opening"||page==="startError"||page==="startDelay"
    function addCue(item) {cues.push(item)}
    function removeCue(item) {
        const pos=cues.indexOf(item)
        if(pos>=0)cues.splice(pos,1)
    }
    function startExit(returning) {
        for(const cue of cues)if(cue)cue.freeze()
        backwards=returning
        departing=true
    }
    function pair(from) {
        for(const cue of cues) {
            if(!cue?.match || !cue.subject.visible)continue
            const other=from.cues.find(old=>old?.match===cue.match && old.subject.visible && old.exitLevel>.4)
            if(other)cue.mapFrom(other)
        }
    }
    function endTransition() {
        for(const cue of cues)if(cue)cue.origin=null
    }
    Item {
        id: view
        width: scene.frame
        height: scene.shortEdge
        scale: scene.compactScale
        transformOrigin: Item.TopLeft
        clip: true
        Image {
            id: gameWorld
            transform:Cue {ui:scene;subject:gameWorld;part:"art"}
            anchors.fill: parent
            source: scene.whiteTest || scene.full ? "" : scene.background
            sourceSize.width: Math.min(scene.width,2304)
            fillMode: Image.PreserveAspectCrop
            smooth: true
        }
        Rectangle {
            id: white
            transform:Cue {ui:scene;subject:white;part:"art"}
            anchors.fill:parent;color:"white";visible:scene.whiteTest
        }
        Rectangle {
            id:shade
            transform:Cue {ui:scene;subject:shade;part:"shade"}
            anchors.fill: parent
            visible: !scene.inGame && !scene.popup && !scene.full
            gradient: Gradient {
                GradientStop {position: 0; color: "#d1060811"}
                GradientStop {position: .105; color: "#a5060910"}
                GradientStop {position: .27; color: "#02060910"}
                GradientStop {position: scene.inMusic ? .49:.57; color: "#b4090b14"}
                GradientStop {position: .728; color: "#de060810"}
                GradientStop {position: 1; color: "#fc07090e"}
            }
        }
        Rectangle {
            id:curtain
            transform:Cue {ui:scene;subject:curtain;part:"shade"}
            anchors.fill: parent
            visible: scene.sheet
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop {position: 0; color: "#0005080f"}
                GradientStop {position: .41; color: "#1705080f"}
                GradientStop {position: .613; color: "#db0b0d14"}
                GradientStop {position: 1; color: "#fc090b12"}
            }
        }
        RecordClock {
            stateModel:scene.captureState
            visible:(scene.inGame || scene.popup) && scene.captureState.record!=="off" && scene.captureState.indicator
            x:48;y:41
        }
        ConsoleStatus {
            anchors {left:parent.left;right:parent.right;leftMargin:scene.side;rightMargin:scene.side;top:parent.top;topMargin:44}
            visible: !scene.inGame && !scene.popup && !scene.full
            ui: scene
        }
        GameRibbon {
            id:ribbon
            transform:Cue {ui:scene;subject:ribbon;part:"buttons"}
            anchors.fill: parent
            visible: scene.page==="center"
            ui: scene
        }
        Loader {
            id: content
            transform:Cue {ui:scene;subject:content;part:scene.popup?"notice":scene.sheet?"panel":"rail"}
            anchors.fill: parent
            active: scene.captures || (scene.inMusic && !scene.fullMusic) || scene.inAlerts || scene.quick
            property var context: scene
            source: active ? scene.captures ? "CaptureScene.qml" : scene.quick ? "QuickSheet.qml" : scene.inMusic ? "PlayerScene.qml" : "AlertScene.qml" : ""
        }
        Loader {
            id: full
            transform:Cue {ui:scene;subject:full;part:scene.sheet?"panel":"idle"}
            anchors.fill: parent
            active: scene.full || scene.social || scene.sessions
            property var context: scene
            source: active ? scene.companion ? "CompanionScene.qml" : scene.padPage ? "PadScene.qml" : scene.mapPage ? "PadMapScene.qml" : scene.systemPage ? "SystemScene.qml" : scene.gameSettings ? "OptionsScene.qml" : scene.browse ? "LibraryScene.qml" : scene.switching ? "OpenGames.qml" : scene.sessions ? "SessionSheet.qml" : scene.cinema ? "GamePage.qml" : scene.transfer ? "TransferScene.qml" : scene.social ? "SocialScene.qml" : scene.fullMusic ? "MusicScene.qml" : "StoreScene.qml" : ""
        }
        ControlStrip {
            id:dock
            transform:Cue {ui:scene;subject:dock;part:"strip"}
            ui: scene
            x: scene.side
            width: parent.width - x*2
            y: parent.height-146
            visible: !scene.inGame && !scene.full && !scene.popup && !scene.sheet
        }
    }
}

pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import Quickshell
import qs.services

ColumnLayout {
    id: root
    readonly property var prefs: SettingsPreferences.accessibility
    readonly property var delays: [600,1000,1500,2500,4000,6000,10000]
    property int bytes: -1
    property int count: 0
    property bool failed: false
    property bool confirming: false
    signal refreshed()
    signal leave()
    property bool canExit:false
    Layout.fillWidth: true
    spacing: 18
    onVisibleChanged: if(!visible)confirming=false
    Component.onCompleted: cache.execute("stats",{action:"stats"})
    Timer {id:confirm;interval:7500;onTriggered:root.confirming=false}
    GameMedia {
        id: cache
        onResult: (context,request,data)=>{
            root.failed=false
            root.bytes=data.bytes
            root.count=data.count
            if(context==="clear")root.refreshed()
        }
        onFailure: root.failed=true
    }
    ControllerCard {
        title: "QuickGaming"
        ControllerRow {
            label: "Display"
            description: GameMode.quickGaming ? "Applies the next time you enter QuickGaming." : ""
            visible: Quickshell.screens.length>1
            kind: "choice"
            choices: [I18n.tr("Active display")].concat(Quickshell.screens.map(s=>s.name))
            selection: Math.max(0,choices.indexOf(root.prefs.gamingMonitor))
            onPicked: i=>root.prefs.gamingMonitor=i ? choices[i] : ""
        }
        ControllerRow {
            label: "Hold Guide to open QuickGaming"
            description: "On the desktop, hold Xbox, PS or Home for a moment."
            kind:"switch"
            checked:root.prefs.gamingGuide
            onToggled:v=>root.prefs.gamingGuide=v
        }
        ControllerRow {
            label: "Game launch screen"
            kind: "switch"
            checked: root.prefs.gamingOpening
            onToggled: v=>root.prefs.gamingOpening=v
        }
        ControllerRow {
            label: "Show game notifications"
            description: "Show the sender during play. The panel keeps the full history."
            kind: "switch"
            checked: root.prefs.gamingAlerts
            onToggled: v=>root.prefs.gamingAlerts=v
        }
        ControllerRow {
            label: "Show controller activity during games"
            kind: "switch"
            checked: root.prefs.gameActivities
            onToggled: v=>root.prefs.gameActivities=v
        }
    }
    ControllerCard {
        visible:root.canExit
        ControllerRow {
            label:"Exit QuickGaming"
            kind:"button"
            buttonText:"Return to desktop"
            onActivated:root.leave()
        }
    }
    ControllerCard {
        title: "Artwork"
        ControllerRow {
            label: "Use game artwork as background"
            description: root.prefs.increaseContrast || root.prefs.reduceTransparency ? "Backgrounds are off with your accessibility settings." : ""
            kind: "switch"
            checked: root.prefs.gamingBackdrop
            onToggled: v=>root.prefs.gamingBackdrop=v
        }
        ControllerRow {
            label: "Use game logos"
            kind: "switch"
            checked: root.prefs.gamingLogo
            onToggled: v=>root.prefs.gamingLogo=v
        }
        ControllerRow {
            label: "Screenshot gallery"
            kind: "switch"
            checked: root.prefs.gamingGallery
            onToggled: v=>root.prefs.gamingGallery=v
        }
        ControllerRow {
            label: "Automatic artwork from Steam"
            description: "Send only the selected Steam App ID and language. Manual downloads remain available when off."
            kind: "switch"
            checked: root.prefs.gamingOnline
            onToggled: v=>root.prefs.gamingOnline=v
        }
    }
    ControllerCard {
        title: "Video previews"
        ControllerRow {
            label: "Play silent previews"
            description: root.prefs.reduceMotion ? "Previews are paused while Reduce Motion is on." :
                "Only in the library. Playback stops when a game starts."
            kind: "switch"
            checked: root.prefs.gamingVideos
            onToggled: v=>root.prefs.gamingVideos=v
        }
        ControllerRow {
            visible: root.prefs.gamingVideos
            label: "Start after"
            kind: "choice"
            choices: root.delays.map(ms=>Number(ms/1000).toLocaleString(Qt.locale(I18n.localeName),"f",ms%1000?1:0)+" s")
            selection: Math.max(0,root.delays.indexOf(root.prefs.gamingPreviewDelay))
            onPicked: i=>root.prefs.gamingPreviewDelay=root.delays[i]
        }
        ControllerRow {
            visible: root.prefs.gamingVideos
            label: "Repeat preview"
            kind: "switch"
            checked: root.prefs.gamingLoop
            onToggled: v=>root.prefs.gamingLoop=v
        }
    }
    ControllerCard {
        title: "Storage"
        footer: I18n.tr("Up to 256 MiB. Clearing removes downloaded images and previews. Your game files, local artwork and settings stay intact.")
        ControllerRow {
            label: "Artwork cache"
            description: root.failed ? "Action unavailable" : root.bytes<0 ? "Loading…" : I18n.tr("%1 games · %2 MiB").arg(root.count)
                .arg(Number(root.bytes/1048576).toLocaleString(Qt.locale(I18n.localeName),"f",1))
            kind: "button"
            available: !cache.busy && (root.failed || root.count>0)
            buttonText: root.failed ? "Try again" : root.confirming ? "Confirm" : "Clear cache"
            onActivated: {
                if(root.failed)cache.execute("stats",{action:"stats"})
                else if(root.confirming){root.confirming=false;cache.execute("clear",{action:"clear"})}
                else {root.confirming=true;confirm.restart()}
            }
        }
    }
}

pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import qs.services
import qs.components
import qs.components.glass

PanelWindow {
    id: panel
    Binding {target:GameImages;property:"output";value:panel.screen?.name || "";when:panel.visible}
    property var coordinator:null
    readonly property bool calibrating:browser?.preferences?.section==="safe"
    readonly property real safeFraction:calibrating ? 1:GamePresentation.fraction
    component SafeLoader:Loader {
        scale:panel.safeFraction
        transformOrigin:Item.Center
        clip:scale<1
    }
    readonly property var padPanel:padLoader.visible ? padLoader.item?.panelItem || null : null
    readonly property var browser:libraryLoader.visible ? libraryLoader.item : null
    readonly property var overlay:overlayLoader.visible ? overlayLoader.item : null
    property bool settingsTab:false
    readonly property var choices:choiceLoader.item
    readonly property var exitView:exitLoader.item
    readonly property var runningView:runningLoader.item
    readonly property var socialView:socialLoader.item
    readonly property var clipsView:clipsLoader.item
    SafeLoader {
        id:clipsLoader
        z:76
        anchors.fill:parent
        active:panel.visible && !!panel.coordinator?.capture.browsing
        focus:active
        sourceComponent:GameCaptureMenu {
            host:panel.coordinator
            galleryOnly:true
            onDismissed:panel.coordinator.capture.dismiss()
        }
    }
    SafeLoader {
        id:socialLoader
        z:75
        anchors.fill:parent
        active:panel.visible && !!panel.coordinator?.community.visible
        focus:active
        sourceComponent:GameSocial {community:panel.coordinator.community}
    }
    readonly property var musicHub:audioLoader.item
    SafeLoader {
        id:audioLoader
        z:75
        anchors.fill:parent
        active:panel.visible && !!panel.coordinator?.audio.visible
        focus:active
        sourceComponent:GameMusicHub {audio:panel.coordinator.audio}
    }
    readonly property var shop:shopLoader.item
    SafeLoader {
        id:shopLoader
        z:74
        anchors.fill:parent
        active:panel.visible && !!panel.coordinator?.commerce.visible
        focus:active
        sourceComponent:GameShop {market:panel.coordinator.commerce}
    }
    readonly property bool managing:!!coordinator?.running.visible
    SafeLoader {
        id:runningLoader
        z:78
        active:panel.managing && panel.visible
        anchors.fill:parent
        focus:active
        sourceComponent:GameRunningSheet {sessions:panel.coordinator.running}
    }
    readonly property bool cover:!!coordinator?.startingConsole
    readonly property bool exitPending:!!coordinator?.confirmingExit
    Loader {
        id:introLoader
        z:100
        anchors.fill:parent
        active:panel.cover
        focus:active
        sourceComponent: GameIntro {
            prepared:!!panel.coordinator?.session.prepared
            settled:!!panel.browser?.settled && !panel.coordinator?.running.recovering
            failed:!!panel.coordinator?.session.failed
            onFinished: if(panel.coordinator) {
                panel.coordinator.entering=false
                panel.coordinator.community.welcome()
                if(!panel.coordinator.community.visible)panel.browser?.forceActiveFocus()
            }
            onCancel:panel.coordinator.leaveGame("")
        }
    }
    SafeLoader {
        id:exitLoader
        z:80
        anchors.fill:parent
        active:panel.exitPending
        focus:active
        sourceComponent: GameSheet {
            title:I18n.tr("Exit QuickGaming?")
            artwork:panel.coordinator?.entry?.capsule || ""
            Rectangle {
                z:-1
                anchors.fill:parent
                color:"#0b101a"
                Image {
                    anchors.fill:parent
                    source:GameImages.landscape(panel.coordinator?.entry || panel.browser?.release || panel.coordinator?.libraryArt)
                    sourceSize.width:Math.min(2560,Math.round(panel.width*Screen.devicePixelRatio))
                    visible:status===Image.Ready
                    asynchronous:true
                    fillMode:Image.PreserveAspectCrop
                    opacity:.84
                }
            }
            description:panel.coordinator?.running.games.length>1 ?
                I18n.tr("%1 games will keep running on the desktop.").arg(panel.coordinator.running.games.length) : panel.coordinator?.entry ?
                I18n.tr("%1 will keep running on the desktop.").arg(panel.coordinator.activeTitle) :
                I18n.tr("Return to the desktop with your previous performance settings.")
            symbol:"monitor"
            rows:[{id:"stay",label:I18n.tr("Stay in QuickGaming"),icon:"game"},
                  {id:"exit",label:I18n.tr("Return to desktop"),icon:"monitor"}]
            onChoose:(key,delta)=>{if(key==="exit")panel.coordinator.leaveGame("");else panel.coordinator.cancelExit()}
            onDismissed:panel.coordinator.cancelExit()
        }
    }
    readonly property bool choose:!!coordinator?.choosing && !Controllers.page
    readonly property bool handoff: !!coordinator?.openingVisible
    readonly property bool quiet: handoff && !!coordinator?.quietLaunch
    readonly property bool ownsFocus:visible && !handoff && contentItem.Window.active
    readonly property var openingScene: transitionLoader.item
    visible: !!coordinator && panel.coordinator.active && !panel.coordinator.locked && (Controllers.page !== "" || handoff || choose)
    screen: Quickshell.screens.find(s=>s.name===(panel.coordinator?.monitor || Hyprland.focusedMonitor?.name)) || Quickshell.screens[0]
    anchors { top: true; bottom: true; left: true; right: true }
    exclusiveZone: -1
    color: "transparent"
    WlrLayershell.namespace: "quickintosh:gaming"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: handoff && !panel.coordinator?.isolated ? WlrKeyboardFocus.None : WlrKeyboardFocus.Exclusive
    Loader {
        id: transitionLoader
        anchors.fill: parent
        active: (panel.handoff && !panel.quiet) || opacity > 0
        z: 10
        opacity: panel.handoff && !panel.quiet ? 1 : 0
        Behavior on opacity { NumberAnimation {duration: GameMotion.duration(230); easing.type: Easing.OutCubic} }
        sourceComponent: GameOpening {
            entry: panel.coordinator?.openingEntry || null
            preparing: !!panel.coordinator?.starting
            isolated: !!panel.coordinator?.isolated
            focus:panel.handoff
            onVisibleChanged: if(visible && panel.handoff) forceActiveFocus()
            Component.onCompleted: if(panel.handoff) forceActiveFocus()
            Keys.onEscapePressed: dismiss()
            Keys.onBackPressed: dismiss()
            onDismiss: panel.coordinator.cancelLaunch()
        }
    }
    Rectangle {
        anchors.fill: parent
        color: panel.safeFraction<1 && (libraryLoader.visible || padLoader.visible || panel.choose)?"#05080e":overlayLoader.visible && panel.coordinator?.immersive ? "transparent" : padLoader.visible ? "#39000000":"#75000000"
        MouseArea { anchors.fill: parent; onClicked: panel.coordinator.back() }
    }
    // With the launch animation disabled, retain the current selection until
    // the compositor admits the game. Leave the library inert in the meantime.
    Item {
        anchors.fill:parent
        visible:panel.quiet
        z:11
        focus:visible
        onVisibleChanged:if(visible)forceActiveFocus()
        Keys.onPressed:event=>{
            event.accepted=true
            if(!event.isAutoRepeat && (event.key===Qt.Key_Escape || event.key===Qt.Key_Back))
                panel.coordinator.cancelLaunch()
        }
        MouseArea {
            anchors.fill:parent
            acceptedButtons:Qt.AllButtons
            onClicked:mouse=>{if(mouse.button===Qt.RightButton)panel.coordinator.cancelLaunch()}
        }
    }
    SafeLoader {
        id: choiceLoader
        anchors.fill:parent
        active: panel.choose
        focus: active
        sourceComponent: GameWindows {
            coordinator:panel.coordinator
        }
    }
    SafeLoader {
        id: libraryLoader
        anchors.fill: parent
        visible: panel.visible && (panel.coordinator.library || panel.quiet)
        active: panel.visible && (visible || Controllers.pageTrail.includes("library"))
        focus: visible && !panel.quiet
        onVisibleChanged: if(visible && item && !panel.quiet) item.forceActiveFocus()
        sourceComponent: GameLibrary {
            covered:panel.cover || panel.exitPending || panel.managing || shopLoader.active || audioLoader.active || socialLoader.active || clipsLoader.active
            market:panel.coordinator.commerce
            enabled:!covered
            restore: panel.coordinator.selection
            sessionEntry: panel.coordinator.entry
            runningGames: panel.coordinator.running.games
            onManageGames: panel.coordinator.running.manage()
            sessionTitle: panel.coordinator.activeTitle
            Component.onCompleted: {savedView=panel.coordinator.savedView;panel.coordinator.savedView=({})}
            sessionError:panel.coordinator.session.failed
            launching:panel.coordinator.starting || (!!Controllers.gameId && !panel.coordinator.running.foreground)
            launchError:panel.coordinator.launchError
            onClearLaunchError:panel.coordinator.launchError=null
            // Preserve the live edition, including when the panel was opened
            // through IPC or Guide and the library has already lost visibility.
            onReleaseChanged:if(panel.coordinator && !panel.coordinator.leaving)
                panel.coordinator.libraryArt=release || null
            onSelected: uid => panel.coordinator.selection=uid
            onLeave: panel.coordinator.requestExit()
            onLauncherRequested: uid=>panel.coordinator.openLauncher(uid)
            onResume: panel.coordinator.resume()
            onControls: viaTab=>{panel.settingsTab=viaTab;Controllers.open("controllers")}
            onOverlayRequested: Controllers.open("overlay")
            onPlay: (entry,direct,position)=>panel.coordinator.running.propose(entry,direct,position)
        }
    }
    Loader {
        id:padLoader
        visible:panel.visible && panel.coordinator.testing
        active:panel.visible && (visible || Controllers.pageTrail.includes("controllers"))
        anchors.centerIn:parent
        focus:visible
        onVisibleChanged: if(visible && item) item.panelItem.restoreFocus()
        readonly property bool consoleMode:!!panel.coordinator?.immersive
        readonly property bool detail:!!item?.panelItem?.details
        readonly property bool full:detail && item?.panelItem?.zoomed
        scale:consoleMode?panel.safeFraction:1
        clip:scale<1
        width:consoleMode ? parent.width : detail ? Math.min(full?parent.width-20:1336,parent.width-(full?20:56)) :
              Math.min(786*Math.min(1.15,SettingsPreferences.accessibility.textScale),parent.width-28)
        height:consoleMode ? parent.height : detail ? Math.min(full?parent.height-20:876,parent.height-(full?20:30)) :
               Math.min(item?.implicitHeight || 620,810*Math.min(1.2,SettingsPreferences.accessibility.textScale),parent.height-28)
        sourceComponent:Item {
            id:padSurface
            implicitHeight:controllerPanel.implicitHeight
            readonly property alias panelItem:controllerPanel
            readonly property bool solid:padLoader.consoleMode || SettingsPreferences.accessibility.reduceTransparency ||
                                         SettingsPreferences.accessibility.increaseContrast || Theme.gameMode
            RectangularShadow {
                visible:!padSurface.solid
                anchors.fill:parent
                radius:28
                blur:38
                offset.y:12
                color:"#54091624"
            }
            Rectangle {
                anchors.fill:parent
                visible:!padLoader.consoleMode
                radius:28
                color:padSurface.solid || Theme.plainSurfaces ? Theme.window : Qt.alpha(Theme.window,.72)
            }
            GalleryMaterial {
                anchors.fill:parent
                visible:!padSurface.solid
                radius:28
                fallback:Theme.isLight ? "#e9eef5":"#22252b"
                backdrop:padSurface.solid || Theme.plainSurfaces ? null:padBackdrop
                tintAlpha:Theme.isLight ? .65:.56
            }
            Rectangle {
                anchors.fill:parent
                visible:!padLoader.consoleMode
                radius:28
                color:"transparent"
                border.color:SettingsPreferences.accessibility.increaseContrast ? Theme.textSecondary : Theme.panelRim
                gradient:Gradient {
                    GradientStop {position:0;color:padSurface.solid?"transparent":Theme.isLight?"#60d6e9ff":"#27b1c8eb"}
                    GradientStop {position:1;color:padSurface.solid?"transparent":Theme.isLight?"#18364463":"#0b101221"}
                }
            }
            MouseArea {anchors.fill:parent}
            ControllerPanel {
                id:controllerPanel
                anchors.fill:parent
                focus:true
                embedded:false
                consoleMode:padLoader.consoleMode
                catalog:panel.coordinator.library || panel.coordinator.testing ? libraryLoader.item?.games || [] : []
                gameFocus:Controllers.gameId || libraryLoader.item?.release?.uid || ""
                backdrop:GameImages.landscape(libraryLoader.item?.release || panel.coordinator.libraryArt)
                inLibraryTabs:panel.settingsTab && Controllers.pageTrail[Controllers.pageTrail.length-1]==="library"
                onCycleLibrary:next=>{
                    const library=libraryLoader.item
                    Controllers.popPage()
                    if(library) library.go(next ? 0:3)
                }
                Component.onCompleted: {
                    if(Controllers.requestedDevice && Controllers.inspected && device) {
                        if(Controllers.requestedSection && capabilities.some(row=>row.key===Controllers.requestedSection)) {
                            Controllers.selected=device.id
                            lastDevice=device.id
                            returnOnBack=true
                            section=Controllers.requestedSection
                            Controllers.requestedSection=""
                        } else select(device.id)
                    }
                    if(Controllers.setupRequested && device) {
                        Controllers.setupRequested=false
                        open("setup")
                    }
                }
                onCloseRequested:panel.coordinator.back()
                onArtworkCleared: {
                    if(libraryLoader.item)libraryLoader.item.clearCachedArtwork()
                }
                onLibraryRequested:Controllers.open("library")
                onExitRequested: {
                    Controllers.open("library")
                    panel.coordinator.requestExit()
                }
                onNavigate: name=>{
                    if(!panel.coordinator.immersive) {Controllers.page="";SettingsLauncher.open(name);return}
                    if(name.toLowerCase().includes("bluetooth")) {
                        Controllers.open("overlay","bluetooth")
                        Qt.callLater(()=>overlayLoader.item?.openSection("bluetooth"))
                    }
                }
            }
            GlassBackdrop {
                id:padBackdrop
                captureWindows:false
                instantReveal:true
                blurRadius:Math.max(36,Theme.glassValue("cc","blurRadius"))
                element:"cc"
                gateEnabled:false
                showDesktopItems:false
                showDesktopWidgets:false
                ready:padSurface.visible && !padSurface.solid && !nativeOverride && !Theme.plainSurfaces && !!win?.visible
            }
        }
    }
    Loader {
        id: overlayLoader
        enabled:!shopLoader.active && !audioLoader.active && !socialLoader.active
        visible: Controllers.page==="overlay" && panel.visible && (Controllers.gameWindowReady || !!Controllers.directSection)
        active: panel.visible && (visible || Controllers.pageTrail.includes("overlay"))
        focus: visible
        onVisibleChanged: if(visible && item) item.restoreFocus()
        anchors.centerIn: parent
        readonly property bool consoleMode:!!panel.coordinator?.immersive
        scale:consoleMode?panel.safeFraction:1
        clip:scale<1
        width:consoleMode?parent.width:Math.min(parent.width-28,item?.implicitWidth || 650)
        height:consoleMode?parent.height:Math.min(parent.height-28,item?.implicitHeight || 490)
        sourceComponent:consoleMode?center:desktop
        Component {
            id:center
            GameCenter {
                host:panel.coordinator
                onControllers:{panel.settingsTab=false;Controllers.inspect(Controllers.pad,false)}
            }
        }
        Component {
            id:desktop
            GameOverlay {
            gameTitle:panel.coordinator.activeTitle
            entry:panel.coordinator.entry
            windows:panel.coordinator.immersive ? panel.coordinator.windows.filter(w=>panel.coordinator.matches(w)) : panel.coordinator.windows
            immersive:panel.coordinator.immersive
            monitor:panel.coordinator.monitor
            error:panel.coordinator.error
            onResume:panel.coordinator.resume()
            onCaptureScreen:panel.coordinator.captureScreen()
            onLeave:target=>{if(!target && panel.coordinator.immersive)panel.coordinator.requestExit();else panel.coordinator.leaveGame(target)}
            onSettings:page=>{Controllers.page="";SettingsLauncher.open(page)}
            onControllers:{panel.settingsTab=false;Controllers.inspect(Controllers.pad,false)}
            onDismissed:panel.coordinator.back()
            }
        }
    }
}

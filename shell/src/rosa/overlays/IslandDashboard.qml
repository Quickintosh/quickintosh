import qs.startup as Startup
import qs as PadUI
import qs.services as PadServices
import qs.components as Tahoe
import QtQuick
import qs.rosa.reusables as MediaVisual
import QtQuick.Shapes
import Quickshell.Services.Pipewire
import QtQuick.Controls
import QtQuick.Layouts
import QtMultimedia
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import Quickshell.Io
import Quickshell.Widgets
import "../../island-shelf"
import qs.services
import qs.components
import qs.ui.widgets
import qs.rosa.services
import qs.ui.topbar.notch.dashboard
import qs.ui.topbar.statusarea.notifcenter
import qs.ui.widgets.types

PanelWindow {
    Binding on visible { when: Startup.Gate.pending; value: false }

    id: panel
    readonly property var playerSurface:visible && expandedBody ? ({screen:output.name,screenWidth:output.width,
        x:(output.width-width)/2+body.x,width:body.width,
        bottom:margins.top+Math.max(body.y+body.height,navigation.visible ? navigation.y+navigation.height:0)}) : null
    onPlayerSurfaceChanged:ShelfState.publishPlayerSurface(output.name,playerSurface)
    QtObject{property string ownerScreen:'';Component.onCompleted:ownerScreen=panel.output.name;Component.onDestruction:if(ownerScreen)ShelfState.publishPlayerSurface(ownerScreen,null)}
    required property var output
    screen: output
    anchors.top: true
    margins.top: panel.attachedNotch ? 0:Math.max(0,capsuleTop)
    implicitWidth: Math.min(output.width-32,Math.max(1000,IslandConfig.s("shelfWidth")))
    implicitHeight: Math.min(output.height-Math.max(0,margins.top),Math.max(900,IslandConfig.s("shelfHeight")+180))
    exclusiveZone: -1
    color: 'transparent'
    WlrLayershell.namespace: 'quickintosh-island-dashboard'
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.OnDemand

    FontLoader { id: sfText; source: Quickshell.shellPath("assets/fonts/SFPT/SF-Pro-Text-Regular.otf") }
    FontLoader { source: Quickshell.shellPath("assets/fonts/SFPT/SF-Pro-Text-Semibold.otf") }
    FontLoader { id: sfDisplay; source: Quickshell.shellPath("assets/fonts/SFPD/SF-Pro-Display-Regular.otf") }
    FontLoader { source: Quickshell.shellPath("assets/fonts/SFPD/SF-Pro-Display-Light.otf") }

    function weatherImage(code, daytime) {
        if (!daytime && code <= 1) return "night"
        if (code >= 95) return "storm"
        if ((code >= 71 && code <= 77) || code === 85 || code === 86) return "snow"
        if (code === 65 || code === 67 || code === 82) return "heavy-rain"
        if (code >= 51 && code <= 82) return "rain"
        if (code === 2) return "partly"
        if (code >= 3) return "clouds"
        return "sun"
    }
    component WeatherArt: Image {
        required property int code
        property bool daytime: true
        source: Qt.resolvedUrl("assets/weather-" + panel.weatherImage(code, daytime) + ".png")
        sourceSize: Qt.size(128,128)
        fillMode: Image.PreserveAspectFit
        asynchronous: true
    }

    component IslandButton: Button {
        id: control
        implicitHeight: 30
        implicitWidth: Math.max(30, label.implicitWidth + 24)
        property string symbol: ({"‹":"skip-back","›":"skip-forward","Ⅱ":"pause","▶":"play"})[text] || ""
        padding: 8
        background: Rectangle {
            radius: height / 2
            color: control.down ? "#40ffffff" : control.hovered ? "#2bffffff" : "#19ffffff"
            border.color: "#28ffffff"
        }
        contentItem: Text {
            id: label
            text: control.symbol ? "" : control.text
            ShelfIcon { anchors.centerIn: parent; visible:!!control.symbol; size:17; icon: control.symbol; color:control.enabled ? "white":"#77777c" }
            color: control.enabled ? "#f5f5f7" : "#77777c"
            font.family: sfText.name
            font.pixelSize: 12
            font.weight: Font.Medium
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
    }

    component IslandSwitch: Switch {
        id: control
        implicitHeight: 36
        implicitWidth: caption.implicitWidth + 54

        spacing: 16
        padding: 0
        indicator:Tahoe.TahoeIndicator{owner:control;width:42;x:control.width-width}
        contentItem: Text {
            id: caption
            text: control.text
            color: "#eeeeef"
            font.family: sfText.name
            font.pixelSize: 13
            verticalAlignment: Text.AlignVCenter
            rightPadding: 48
            elide: Text.ElideRight
        }
    }

    readonly property bool attachedNotch:(output.name===Quickshell.screens[0]?.name ? IslandConfig.s("surfaceMode"):IslandConfig.s("externalSurfaceMode"))==="notch"
    property real capsuleTop: 3
    property real capsuleWidth: 92
    property real capsuleHeight: 26
    readonly property bool expandedBody: expanded && entered
    property bool expanded: false
    property bool geometryExpanded:false
    readonly property real targetWidth:Math.min(width,page===0 && IslandConfig.s("shelfAdaptiveWidth") ? Math.min(IslandConfig.s("shelfWidth"),Math.max(380,[1,2,3,4].filter(i=>IslandConfig.s("shelfSlot"+i)!=="none").length*380)):pageWidth)
    readonly property bool geometryReady:Math.abs(body.width-targetWidth)<1 && Math.abs(body.height-bodyHeight)<1
    readonly property bool collapsed:!expanded && !geometryExpanded && Math.abs(body.width-Math.min(width,capsuleWidth))<1 && Math.abs(body.height-capsuleHeight)<1
    signal collapseFinished()
    onCollapsedChanged:if(collapsed)collapseFinished()
    Connections{target:body;function onWidthChanged(){panel.queueCollapseHandoff()}function onHeightChanged(){panel.queueCollapseHandoff()}}
    function queueCollapseHandoff(){if(!expanded && collapsed)Qt.callLater(function(){if(panel.collapsed)panel.collapseFinished()})}
    onExpandedChanged:{
        if(expanded){closeGeometry.stop();geometryExpanded=true}
        else {closeGeometry.restart()}
    }
    Timer{id:closeGeometry;interval:SettingsPreferences.accessibility.reduceMotion ? 0:80;onTriggered:panel.geometryExpanded=false}
    signal surfacePresented()
    property int surfaceFrames:0
    onVisibleChanged:if(!visible)surfaceFrames=0
    FrameAnimation{running:panel.visible && panel.expanded && panel.surfaceFrames<2;onTriggered:{panel.surfaceFrames++;if(panel.surfaceFrames===2)panel.surfacePresented()}}
    property bool entered: false
    Component.onCompleted: Qt.callLater(() => entered = true)
    signal pointerChanged(bool inside)
    readonly property int pageWidth:({1:560,2:540,3:460,4:480,5:480,6:720,7:1000,8:1000,9:620,10:440,11:580,12:500,13:(["iconSettings","navigation","batteries","translate","calendar","calculator","developer","teleprompter","vault","breather","terminal","transcribe","ring","selection","jobs","keys","openrouter","aiStats","plane","stocks","sales"].includes(panel.detailWidget) ? 620:380)})[page] || IslandConfig.s("shelfWidth")
    property var hub:null
    property int calendarPreferredHeight:300
    property string detailWidget:"calendar"
    property int page: 0
    readonly property bool editorActive:page===8 && ShelfState.editing && expanded && visible
    onEditorActiveChanged:ShelfState.setEditor(output.name,editorActive)
    Component.onDestruction:ShelfState.setEditor(output.name,false)

    readonly property int audioBodyHeight:Math.min(340,78+Math.max(1,Pipewire.nodes.values.filter(n=>n.isStream && n.audio).length)*46)
    readonly property int detailBodyHeight:Math.min(output.height-120,({calendar:calendarPreferredHeight,calculator:452,keys:440,openrouter:340,aiStats:800,plane:440,stocks:440,sales:380,iconSettings:520,navigation:520,batteries:260,translate:260,ring:430,jobs:320,queue:540,developer:320,vault:360,terminal:320,teleprompter:330,transcribe:300,breather:340})[detailWidget] || IslandConfig.s("shelfHeight"))
    readonly property int bodyHeight: panel.page===0 ? IslandConfig.s("shelfHeight")+(ShelfState.editing ? 118:28):panel.page===8 ? Math.min(output.height-80,ShelfState.editing ? 440:310):({13:panel.detailBodyHeight,14:460,1:336,4:460,5:300,6:260,7:300,9:330,10:panel.audioBodyHeight,11:300,12:216})[panel.page] || IslandConfig.s("shelfHeight")
    readonly property var notices: {
        const entries = []
        for (const list of [NotifService.appGroupsList, NotifService.systemGroupsList])
            for (const group of list)
                for (const item of group.items) entries.push(item)
        return entries
    }
    function pageBodyWidth(index){return Math.min(width,index===0 && IslandConfig.s("shelfAdaptiveWidth") ? Math.min(IslandConfig.s("shelfWidth"),Math.max(380,[1,2,3,4].filter(i=>IslandConfig.s("shelfSlot"+i)!=="none").length*380)):({1:560,2:540,3:460,4:480,5:480,6:720,7:1000,8:1000,9:620,10:440,11:580,12:500,13:(["iconSettings","navigation","batteries","translate","calendar","calculator","developer","teleprompter","vault","breather","terminal","transcribe","ring","selection","jobs","keys","openrouter","aiStats","plane","stocks","sales"].includes(detailWidget) ? 620:380)})[index] || IslandConfig.s("shelfWidth"))}
    function pageBodyHeight(index){return index===0 ? IslandConfig.s("shelfHeight")+(ShelfState.editing ? 118:28):index===8 ? Math.min(output.height-80,ShelfState.editing ? 440:310):({13:panel.detailBodyHeight,14:460,1:336,4:460,5:300,6:260,7:300,9:330,10:panel.audioBodyHeight,11:300,12:216})[index] || IslandConfig.s("shelfHeight")}
    property var visitedPages:({0:true})
    property int prewarmCursor:0
    readonly property var prewarmPages:[2,5,11,13]
    Timer{interval:250;running:panel.prewarmCursor<panel.prewarmPages.length;repeat:true;onTriggered:{const next=Object.assign({},panel.visitedPages);next[panel.prewarmPages[panel.prewarmCursor++]]=true;panel.visitedPages=next}}
    function selectPage(index) {
        if(index<0 || index>14)return;
        if(!visitedPages[index]){const next=Object.assign({},visitedPages);next[index]=true;visitedPages=next}
        page=index;
    }
    signal dismissed()
    // The closing dashboard still lies over the Island and gets the clicks meant for it.
    signal pressedWhileClosing(int button)
    // Some controls retain hover state until Wayland sends a new enter event.
    // Check the actual pointer only while the panel is open.
    Timer {
        interval: 280
        running: false
        repeat: true
        onTriggered: cursorCheck.running = true
    }
    Process {
        id: cursorCheck
        command: ["hyprctl", "cursorpos", "-j"]
        stdout: StdioCollector {
            onStreamFinished: {
                const monitor = Hyprland.monitorFor(panel.output)?.lastIpcObject
                if (!monitor || !panel.expanded || ShelfState.holdOpen) return
                let point
                try { point = JSON.parse(text) } catch (_) { return }
                const x = point.x - monitor.x - (panel.output.width - body.width) / 2
                const y = point.y - monitor.y - panel.capsuleTop
                if (x < 0 || x > body.width || y < -8 || y > body.height+66)
                    panel.dismissed()
            }
        }
    }
    Connections{target:ShelfState;function onReveal(page){panel.selectPage(page)}function onDetailRequested(key){panel.detailWidget=key;panel.selectPage(13)}}
    DropArea{anchors.fill:parent;keys:['text/uri-list'];onEntered:{panel.pointerChanged(true);panel.selectPage(6)}
    onExited:panel.pointerChanged(false)
    onDropped:drop=>{ShelfState.add(drop.urls);drop.acceptProposedAction()}}


    function condition(code) {
        if (code >= 95) return I18n.tr('Thunderstorm')
        if ((code >= 71 && code <= 77) || code === 85 || code === 86) return I18n.tr('Snow')
        if (code >= 51 && code <= 57) return I18n.tr('Drizzle')
        if (code === 61 || code === 80) return I18n.tr('Light rain')
        if (code === 65 || code === 82) return I18n.tr('Heavy rain')
        if (code >= 61 && code <= 82) return I18n.tr('Rain')
        if (code === 45 || code === 48) return I18n.tr('Fog')
        if (code === 3) return I18n.tr('Cloudy')
        if (code === 2) return I18n.tr('Partly cloudy')
        return I18n.tr('Clear')
    }

    mask: Region { item:ShelfState.menuCount>0 ? panel.contentItem:body; radius:ShelfState.menuCount>0 ? 0:panel.attachedNotch ? 0:52; Region { item: navigation; radius: 18 } Region{item:notchWings} }
    Shape{id:notchWings;visible:panel.attachedNotch && panel.geometryExpanded;anchors.top:body.top;anchors.horizontalCenter:body.horizontalCenter;width:visible ? body.width+56:0;height:visible ? 28:0;preferredRendererType:Shape.CurveRenderer
        ShapePath{strokeWidth:-1;fillColor:"black";startX:0;startY:0
            PathQuad{x:29;y:28;controlX:28;controlY:0}
            PathLine{x:29;y:0}
            PathLine{x:0;y:0}
            PathMove{x:notchWings.width-29;y:0}
            PathLine{x:notchWings.width-29;y:28}
            PathQuad{x:notchWings.width;y:0;controlX:notchWings.width-28;controlY:0}
            PathLine{x:notchWings.width-28;y:0}
        }
    }
    ShelfRoundedSurface {
        id: body

PadUI.ControllerScope {
        area: "dashboard"
        scope: panel.contentItem
        priority: 58
        active: panel.visible && panel.expanded
        onDismissed: { if(panel.page!==0)panel.selectPage(0);else panel.dismissed() }
        handler:code=>{
                if(code!==9 && code!==10)return false
                const pages=[0]
                if(!ShelfNavigation.trayOnlyWithFiles || ShelfState.items.length)pages.push(6)
                if(ShelfNavigation.widgetsShown)pages.push(8)
                panel.selectPage(pages[(Math.max(0,pages.indexOf(panel.page))+pages.length+(code===9?-1:1))%pages.length])
                return true
            }
    }
        smoothTopCorners:!panel.attachedNotch
        antialiasing:true
        MouseArea{
            anchors.fill:parent
            acceptedButtons:panel.expanded ? Qt.RightButton:Qt.LeftButton|Qt.RightButton
            property bool reopened:false
            onPressed:mouse=>{
                reopened=!panel.expanded && Math.abs(mouse.x-width/2)<=panel.capsuleWidth/2 && mouse.y<=panel.capsuleHeight
                if(reopened)panel.pressedWhileClosing(mouse.button)
            }
            onClicked:if(!reopened)panel.dismissed()
        }
        anchors.horizontalCenter: parent.horizontalCenter
        width: panel.geometryExpanded ? panel.targetWidth : Math.min(parent.width, panel.capsuleWidth)
        height: panel.geometryExpanded ? panel.bodyHeight : panel.capsuleHeight
        radius: Math.min(52,height/2)
        topLeftRadius:panel.attachedNotch ? 0:radius
        topRightRadius:panel.attachedNotch ? 0:radius
        color: IslandConfig.s("shelfMaterial")==="black" || !RenderingState.glassEnabled || ShelfState.lowBatteryMaterial ? "#ff000000":IslandConfig.s("shelfMaterial")==="dynamic" ? "#04000000":"#b8202024"
        border.width:panel.attachedNotch ? 0:1
        border.color: "#12ffffff"
        Behavior on width { NumberAnimation { duration: SettingsPreferences.accessibility.reduceMotion ? 0:IslandConfig.s("shelfAnimationMs"); easing.type: Easing.OutCubic } }
        Behavior on height { NumberAnimation { duration: SettingsPreferences.accessibility.reduceMotion ? 0:IslandConfig.s("shelfAnimationMs"); easing.type: Easing.OutCubic } }
        
        Rectangle{anchors.fill:parent;anchors.margins:-body.border.width;visible:IslandConfig.s("shelfMaterial")==="dynamic" && RenderingState.glassEnabled && !ShelfState.lowBatteryMaterial;gradient:Gradient{GradientStop{position:0;color:"#ff000000"}GradientStop{position:.48;color:"#ee000000"}GradientStop{position:.938;color:"#1d000000"}GradientStop{position:1;color:"#1d000000"}}}
        ShelfArtworkTint{id:queueTint;objectName:'queue-art-tint';source:MprisState.expandedArtUrl}
        Rectangle{anchors.fill:parent;radius:body.radius;visible:panel.page===13 && panel.detailWidget==='queue';gradient:Gradient{GradientStop{position:0;color:'transparent'}GradientStop{position:.35;color:'transparent'}GradientStop{position:1;color:queueTint.surfaceColor;Behavior on color{ColorAnimation{duration:320}}}}}
        HoverHandler { id: dashboardHover; onHoveredChanged: panel.pointerChanged(hovered) }

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 22
            opacity: panel.expandedBody ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: SettingsPreferences.accessibility.reduceMotion ? 0:80 } }
            enabled:panel.expandedBody
            spacing: 12

            Flickable {
                Layout.fillWidth: true
                visible:IslandConfig.s("shelfExpandedTabs")
                Layout.preferredHeight: visible ? tabs.implicitHeight:0
                contentWidth: tabs.implicitWidth
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                RowLayout {
                    id: tabs
                    Repeater {
                        model: [I18n.tr('Dashboard'), I18n.tr('Weather'), I18n.tr('Performance'), I18n.tr('Media'), I18n.tr('Notifications'), I18n.tr('Camera'),I18n.tr('Files'),I18n.tr('Clipboard'),I18n.tr('Widgets'),I18n.tr('Lyrics'),I18n.tr('Audio'),I18n.tr('Activities'),I18n.tr('Stay Awake')]
                        delegate: IslandButton {
                            required property string modelData
                            required property int index
                            text: modelData
                            checkable: true
                            checked: panel.page === index
                            onClicked: panel.selectPage(index)
                            padding: 7
                            background: Rectangle {
                                radius: height / 2
                                color: parent.checked ? "#30ffffff" : parent.hovered ? "#26ffffff" : "transparent"
                                border.color: parent.checked ? "#36ffffff" : "transparent"
                            }
                            contentItem: Text { font.family: sfText.name;
                                text: modelData
                                color: "#f1f5ff"
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                                font.pixelSize: 12
                                font.weight: parent.checked ? Font.DemiBold : Font.Normal
                            }
                        }
                    }
                }
            }

            Item {
                id: pageFrame;clip:true
                Layout.fillWidth: true
                Layout.fillHeight: true
                Item {
                    id:pageContent
                    anchors.fill:parent
                    Repeater {
                        model:15
                        delegate:Loader {
                            required property int index
                            // Layout at the destination size, never the intermediate morph size.
                            width:Math.max(1,panel.pageBodyWidth(index)-44-2*body.border.width)
                            height:Math.max(1,panel.pageBodyHeight(index)-44-2*body.border.width-(IslandConfig.s("shelfExpandedTabs") ? tabs.implicitHeight+12:0))
                            x:(parent.width-width)/2
                            asynchronous:index!==0
                            active:!!panel.visitedPages[index]
                            visible:panel.page===index
                            enabled:visible && panel.expandedBody
                            sourceComponent:[overview,forecast,performance,media,notifications,cameraFull,tray,clipboard,library,lyrics,audioApps,activities,awake,widgetDetail,storage][index]
                        }
                    }
                }
            }
        }
    }

    Item {
        id:navigation
        anchors.horizontalCenter:parent.horizontalCenter
        y:body.height+18
        implicitWidth:ShelfNavigation.shown ? navigationGroups.implicitWidth:0;implicitHeight:ShelfNavigation.shown ? 40:0
        opacity:ShelfNavigation.shown && panel.expandedBody && body.height>panel.bodyHeight-4 ? 1:0
        visible:opacity>0.001;enabled:panel.expandedBody && ShelfNavigation.shown
        Behavior on opacity{NumberAnimation{duration:SettingsPreferences.accessibility.reduceMotion ? 0:120}}
        HoverHandler{onHoveredChanged:panel.pointerChanged(hovered)}
        RowLayout{id:navigationGroups;anchors.centerIn:parent;spacing:8
            Rectangle{implicitWidth:navigationRow.implicitWidth+12;implicitHeight:40;radius:20;color:'#b51b1b20';border.width:1;border.color:'#20ffffff'
                RowLayout{id:navigationRow;anchors.centerIn:parent;spacing:6
                    ShelfButton{objectName:'navigation-home';implicitWidth:34;implicitHeight:32;flat:true;iconSize:17;foreground:selected ? ShelfStyle.primary:ShelfStyle.secondary;icon:'notch/home.svg';accessibleLabel:I18n.tr('Home');selected:![6,8].includes(panel.page);onClicked:panel.selectPage(0)}
                    ShelfButton{objectName:'navigation-tray';visible:!ShelfNavigation.trayOnlyWithFiles || ShelfState.items.length>0;implicitWidth:badge>0 ? Math.max(34,15+String(badge).length*6+10):34;implicitHeight:32;flat:true;iconSize:17;foreground:selected ? ShelfStyle.primary:ShelfStyle.secondary;icon:'notch/inbox.svg';accessibleLabel:I18n.tr('File tray');badge:ShelfState.items.length;selected:panel.page===6;onClicked:panel.selectPage(6)}
                    ShelfButton{objectName:'navigation-widgets';iconOpacity:.55;visible:ShelfNavigation.widgetsShown;implicitWidth:34;implicitHeight:32;flat:true;iconSize:17;foreground:selected ? ShelfStyle.primary:ShelfStyle.secondary;icon:'notch/grid.svg';accessibleLabel:I18n.tr('Widgets');selected:panel.page===8;onClicked:panel.selectPage(8)}
                }
            }
            Rectangle{visible:ShelfNavigation.favorites.length>0;implicitWidth:favoriteRow.implicitWidth+12;implicitHeight:40;radius:20;color:'#b51b1b20';border.width:1;border.color:'#20ffffff'
                RowLayout{id:favoriteRow;anchors.centerIn:parent;spacing:6
                    Repeater{model:ShelfNavigation.favorites
                        ShelfButton{required property string modelData;objectName:'navigation-favorite-'+modelData;implicitWidth:34;implicitHeight:32;flat:true;iconSize:17;foreground:selected ? ShelfStyle.primary:ShelfStyle.secondary;icon:modelData.startsWith('app:') ? '':'notch/'+(ShelfNavigation.find(modelData)?.icon || 'grid')+'.svg';accessibleLabel:ShelfNavigation.find(modelData)?.title || '';onClicked:ShelfNavigation.activate(modelData)
                            Image{visible:modelData.startsWith('app:');anchors.centerIn:parent;width:18;height:18;source:visible ? IconResolver.forAppId(modelData.substring(4)):'';fillMode:Image.PreserveAspectFit;sourceSize:Qt.size(36,36)}
                        }
                    }
                }
            }
        }
    }
    Connections{target:ShelfNavigation;function onWidgetsShownChanged(){if(!ShelfNavigation.widgetsShown && panel.page===8)panel.selectPage(0)}}
    Connections{target:ShelfState;function onItemsChanged(){if(ShelfNavigation.trayOnlyWithFiles && !ShelfState.items.length && panel.page===6)panel.selectPage(0)}}
    property double navigationSwipeAt:0
    function navigationSwipe(delta){
        if(!ShelfNavigation.gestures || Math.abs(delta)<12 || Date.now()-navigationSwipeAt<400)return
        navigationSwipeAt=Date.now()
        const pages=[0];if(!ShelfNavigation.trayOnlyWithFiles || ShelfState.items.length)pages.push(6);if(ShelfNavigation.widgetsShown)pages.push(8)
        const current=Math.max(0,pages.indexOf(panel.page));panel.selectPage(pages[(current+(delta<0 ? 1:pages.length-1))%pages.length])
    }
    WheelHandler{parent:body;acceptedDevices:PointerDevice.TouchPad;onWheel:event=>{if(Math.abs(event.angleDelta.x)>Math.abs(event.angleDelta.y)){panel.navigationSwipe(event.angleDelta.x);event.accepted=true}else event.accepted=false}}
    Component {id:overview;HomeEditor{onOpenPage:page=>panel.selectPage(page)}}
    Component{id:storage;StorageShelf{}}
    Component {id:tray;FileTray{}}
    Component {id:clipboard;ClipboardShelf{}}
    Component {id:library;WidgetLibrary{onOpenPage:page=>panel.selectPage(page);onOpenWidget:key=>{panel.detailWidget=key;panel.selectPage(13)}}}
    Component{id:widgetDetail;ShelfHome{detailView:true;slots:[panel.detailWidget];onDetailHeightRequested:height=>panel.calendarPreferredHeight=height;onOpenPage:page=>panel.selectPage(page)}}
    Component {id:lyrics;LyricsShelf{}}
    Component {id:audioApps;AudioShelf{}}
    Component {id:awake;StayAwakeShelf{}}
    Component {id:activities;ActivitiesShelf{hub:panel.hub;onOpenPage:page=>panel.selectPage(page)}}

    Component{id:performance;ShelfStats{}}

    function clockText(seconds) {
        const value = Math.max(0, Math.floor(seconds))
        return Math.floor(value / 60) + ":" + String(value % 60).padStart(2, "0")
    }

    component SectionCard: Rectangle {
        radius: 14
        color: "#151515"
        border.color: "#24ffffff"
    }

    Component{id:media;ShelfMedia{onOpenLyrics:panel.selectPage(9);onOpenSources:panel.selectPage(10)}}

    Component{id:notifications;NotificationShelf{notices:panel.notices}}

    component ForecastCell: ColumnLayout {
        required property string heading
        required property int code
        required property string temperature
        property string low: ""
        property bool daytime: true
        spacing: 7
        Text { font.family: sfText.name; Layout.alignment: Qt.AlignHCenter; text: heading; color: "#b8b8c0"; font.pixelSize: 11 }
        WeatherArt {
            Layout.alignment: Qt.AlignHCenter
            Layout.preferredWidth: 38; Layout.preferredHeight: 34
            code: parent.code; daytime: parent.daytime
        }
        Text { font.family: sfText.name; Layout.alignment: Qt.AlignHCenter; text: temperature; color: "white"; font.pixelSize: 13; font.weight: Font.DemiBold }
        Text { font.family: sfText.name; Layout.alignment: Qt.AlignHCenter; text: low; visible: !!low; color: "#888890"; font.pixelSize: 11 }
    }

    Component{id:forecast;ShelfForecast{}}

    Component{id:cameraFull;ShelfCamera{}}
}

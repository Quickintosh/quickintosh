pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtQuick.Effects
import Quickshell
import Quickshell.Widgets
import Quickshell.Services.Pipewire
import qs.services
import qs.components
import qs.ui.topbar.statusarea.notifcenter

// The game is the backdrop. No copy of the screen, shader blur or second
// shell. Only the selected page owns subscriptions, decoders and controls.
FocusScope {
    id:center
    required property var host
    readonly property bool immersive:true
    readonly property bool blocked:Controllers.overlayBlocked
    readonly property var backdrop:host.entry || host.browser?.release || host.libraryArt
    readonly property bool playing:!!host.entry && host.gameVisible
    readonly property real factor:Math.max(.78,Math.min(1.8,width/1350,height/750))*Math.min(1.42,SettingsPreferences.accessibility.textScale)
    readonly property bool compact:width<930*factor || height<585*factor
    readonly property bool contrast:SettingsPreferences.accessibility.increaseContrast
    readonly property bool solid:contrast || SettingsPreferences.accessibility.reduceTransparency
    readonly property color ink:"white"
    readonly property color secondary:contrast?"white":"#c8ced8"
    readonly property color fill:contrast?"#1f2732":"#14ffffff"
    readonly property color edge:contrast?"white":"#33ffffff"
    readonly property var sink:Pipewire.defaultAudioSink
    readonly property var outputs:Pipewire.nodes.values.filter(n=>n?.audio && n.isSink && !n.isStream)
    readonly property var apps:host.windows.filter(w=>host.matches(w))
    readonly property var subview:musicPage.item || details.item || pane.item
    readonly property alias navigator:nav
    readonly property var pad:Controllers.driver || Controllers.pad
    readonly property real side:Math.round(Math.min(width*.058,133))
    readonly property bool artReady: scenery.status===Image.Ready && scenery.visible
    readonly property bool rich:section==="music" || section==="inbox"
    readonly property bool wideMusic:section==="music" && !compact
    readonly property bool nowPlaying:wideMusic && !musicPage.item?.showingQueue
    readonly property string sectionTitle:I18n.tr(({music:"Music",capture:"Captures",inbox:"Notifications",sound:"Sound",tools:"Quick settings",
        players:"Game Controllers",connection:"Connection quality",wifi:"Wi-Fi",bluetooth:"Bluetooth"})[section] || "QuickGaming")
    property string section:Controllers.directSection
    property string previous:""
    property int selected:playing?1:0
    property bool resourceWatch:false
    property real progress:0
    GameShortcuts {id:shortcuts}
    readonly property bool customizing:section==="customize"
    readonly property var live:playing && !host.entry.media && !host.entry.hidden && (!host.entry.streamKey || host.streamReady) ?
        host.community.state?.openGames?.find(g=>g.uid===host.entry.uid) || null:null
    readonly property var counters:live && live.total>0 && !host.entry?.streamKey ? live:null
    readonly property var actions:{
        const list=[{key:"library",label:I18n.tr("Library"),icon:"home"}]
        if(playing)list.push({key:"game",label:host.running.games.length>1?I18n.tr("Open games"):I18n.tr("Current game"),symbol:"game"})
        let group=0
        for(const item of shortcuts.rows) {
            if(item.hidden || (item.key==="progress" && (!playing || host.entry?.media || host.entry?.hidden || host.entry?.streamKey)))continue
            // Keep the separators at the same visual slots after reordering.
            const next=group===2 || group===6
            list.push(Object.assign({},item,{divider:next}))
            group++
        }
        list.push({key:"exit",label:I18n.tr("Exit QuickGaming"),icon:"power",divider:group<3})
        return list
    }
    readonly property bool showMusic:!compact && MprisState.hasPlayer && !!actions.find(row=>row.key==="music")
    readonly property bool showCounters:!compact && !!counters && !!actions.find(row=>row.key==="progress")
    signal controllers()
    Accessible.name:I18n.tr("Gaming Overlay")
    Accessible.role:Accessible.Dialog
    focus:true
    function outputName(n) {return n?.description || n?.nickname || n?.name || I18n.tr("Sound")}
    function captureScreen() {host.captureScreen()}
    function leave(target) {if(!target)host.requestExit();else host.leaveGame(target)}
    function choose(key) {
        if(key==="library")leave("library")
        else if(key==="exit")host.requestExit()
        else if(key==="game")host.running.manage()
        else if(key==="downloads")host.commerce.open("downloads")
        else if(key==="social")host.community.open("home")
        else if(key==="progress")host.community.open("game",host.entry)
        else openSection(key)
    }
    function openSection(key) {
        if(key==="windows" || key==="apps"){host.running.manage();return}
        previous=section==="tools" || section==="players"?section:""
        section=key
        const i=actions.findIndex(a=>a.key===key)
        if(i>=0)selected=i
        list.contentY=0
        Qt.callLater(restoreFocus)
    }
    function restoreFocus() {
        if(!visible || host.confirmingExit || host.running.visible || host.commerce.visible || host.audio.visible || host.community.visible)return
        forceActiveFocus()
        if(rich) {
            const first=subview?.defaultFocus?.() || nav.targets()[0]
            if(first && Controllers.method==="controller" && !blocked)nav.select(first)
            else first?.forceActiveFocus()
        } else if(section)subview?.forceActiveFocus()
        else rail.itemAt(selected)?.forceActiveFocus()
    }
    function back() {
        if(section && subview?.back && rich && subview.back())return
        if(section==="capture"){subview?.back();return}
        if(section && section===Controllers.directSection && !previous){host.back();return}
        if(section) {
            section=previous
            previous=""
            Qt.callLater(restoreFocus)
        } else if(playing)host.resume()
        else host.back()
    }
    function inRibbon(button) {
        for(let node=button;node;node=node.parent) {
            if(node===ribbon)return true
            if(node===home)return false
        }
        return false
    }
    function navigate(button) {
        if(subview?.typing){subview.navigate(button);return}
        if(button===5){if(playing)host.resume();else host.back();return}
        if(section) {
            if(rich) {
                if((wideMusic || section==="inbox") && subview?.shortcut(button))return
                if(section==="music" && !wideMusic && button===3){host.audio.open("discover");return}
                if([9,10].includes(button) && subview?.changePage?.(button===9?-1:1))return
                if(button===1 && !nav.adjusting)back()
                else if(!cursor.handle(button))nav.navigate(button)
            } else subview?.navigate(button)
            return
        }
        if(nav.engaged && nav.current?.activeFocus && [13,14].includes(button) && inRibbon(nav.current)) {
            nav.navigate(button)
            return
        }
        if(button===1)back()
        else if(button===0) {
            if(resume.activeFocus) {if(playing)host.resume();else leave("library")}
            else if(nav.current?.activeFocus && nav.engaged)nav.activate()
            else choose(actions[selected].key)
        }
        else if(button===2 && playing)host.resume()
        else if(button===3)openSection("customize")
        else if(button===6 && playing)host.running.manage()
        else if([9,10,13,14].includes(button)) {
            selected=(selected+actions.length+(button===9 || button===13?-1:1))%actions.length
            rail.itemAt(selected)?.forceActiveFocus()
        } else if(button===11) {
            if(showMusic && selected>=actions.length/2 && compactMusic.defaultFocus())
                nav.select(compactMusic.defaultFocus())
            else if(showCounters && selected>=actions.length/2)nav.select(awards)
            else resume.forceActiveFocus()
        } else if(button===12)restoreFocus()
    }
    function watch() {
        const needed=visible && enabled && section==="tools"
        if(needed===resourceWatch)return
        resourceWatch=needed
        ResourcesState.watchPanel(needed)
        if(needed)BrightnessController.refresh()
    }
    onSectionChanged:watch()
    onVisibleChanged:watch()
    onEnabledChanged:watch()
    onBlockedChanged:if(!blocked && visible)Qt.callLater(restoreFocus)
    Component.onDestruction:if(resourceWatch)ResourcesState.watchPanel(false)
    Component.onCompleted:{
        Qt.callLater(restoreFocus)
    }
    property string lastChoice:""
    onActionsChanged:{
        if(selected>=actions.length)selected=0
        if(!section && visible)Qt.callLater(restoreFocus)
    }
    onCustomizingChanged:{
        if(customizing)lastChoice=actions[selected]?.key || ""
        else if(lastChoice) {
            selected=Math.max(0,actions.findIndex(row=>row.key===lastChoice))
            lastChoice=""
        }
    }
    onWideMusicChanged:if(section==="music")Qt.callLater(restoreFocus)
    PwObjectTracker {objects:center.visible && center.enabled && (center.section==="sound" || center.section==="tools")?[center.sink]:[]}
    SystemClock {id:clock;precision:SystemClock.Minutes}
    Keys.onPressed:event=>{
        Controllers.method="keyboard"
        if(event.key===Qt.Key_Escape || event.key===Qt.Key_Backspace) {back();event.accepted=true;return}
        if(wideMusic || section==="inbox") {
            const code=({[Qt.Key_S]:3,[Qt.Key_Y]:3,[Qt.Key_F]:2,[Qt.Key_X]:2,[Qt.Key_Menu]:6,
                [Qt.Key_Up]:11,[Qt.Key_Down]:12,[Qt.Key_Return]:0,[Qt.Key_Enter]:0})[event.key]
            if(code!==undefined && (!event.isAutoRepeat || code>=11) && subview?.shortcut(code)){event.accepted=true;return}
        } else if(section==="music" && (event.key===Qt.Key_S || event.key===Qt.Key_Y)){host.audio.open("discover");event.accepted=true;return}
        if(rich) {
            const direction=[Qt.Key_Up,Qt.Key_Down,Qt.Key_Left,Qt.Key_Right].indexOf(event.key)
            if(direction>=0 || event.key===Qt.Key_Return || event.key===Qt.Key_Enter) {
                const current=nav.targets().find(item=>item.activeFocus)
                if(current) {
                    nav.current=current
                    nav.engaged=true
                    event.accepted=direction>=0 ? nav.move(direction+11) :
                        !event.isAutoRepeat && nav.activate()
                }
                return
            }
            if (event.key===Qt.Key_PageDown || event.key===Qt.Key_PageUp)
                event.accepted=!!subview?.changePage?.(event.key===Qt.Key_PageDown ? 1 : -1)
            return
        }
        const actions=[Qt.Key_Return,Qt.Key_Escape,Qt.Key_X,Qt.Key_Y,Qt.Key_Tab,Qt.Key_F1,Qt.Key_Menu,0,0,
            Qt.Key_Q,Qt.Key_E,Qt.Key_Up,Qt.Key_Down,Qt.Key_Left,Qt.Key_Right]
        const b=actions.indexOf(event.key)
        const key=event.key===Qt.Key_S ? 3 : event.key===Qt.Key_F ? 2 : event.key===Qt.Key_Enter ? 0 : b
        if(key>=0) {if(!event.isAutoRepeat || key>=11)navigate(key);event.accepted=true}
    }
    SpatialFocus {
        id:nav
        scope:musicPage.item || details.item || center
        enabled:center.visible && (!center.blocked || Controllers.method==="keyboard") && !Controllers.quickMenu
        outline:"white"
        duration:GameMotion.duration(165)
        onReturned:center.back()
    }
    ControllerCursor {id:cursor;navigator:nav;active:nav.enabled && center.rich && !center.blocked}
    NumberAnimation {
        target:center;property:"progress";from:0;to:1
        running:center.visible
        duration:GameMotion.duration(410)
        easing.type:Easing.OutCubic
    }
    component LabelLine:Text {
        property real size:17
        textFormat:Text.PlainText
        font.family:size>=20?"SF Pro Display":"SF Pro Text"
        font.pixelSize:Math.round(size*center.factor)
        font.weight:Font.Medium
        elide:Text.ElideRight
        color:center.ink
    }
    component Symbol: Image {
        required property string glyph
        source:glyph?Quickshell.shellDir+"/assets/icons/notch/"+glyph+".svg":""
        width:Math.round(25*center.factor)
        height:width
        sourceSize:Qt.size(width*Screen.devicePixelRatio,width*Screen.devicePixelRatio)
        fillMode:Image.PreserveAspectFit
        Accessible.ignored:true
    }
    Rectangle {
        anchors.fill:parent
        visible:center.solid || !center.playing
        color:"#0a111b"
        Image {
            anchors.fill:parent
            id:scenery
            visible:!center.solid && center.enabled
            source:visible ? GameImages.landscape(center.backdrop) : ""
            sourceSize.width:Math.min(2560,Math.round(center.width*Screen.devicePixelRatio))
            fillMode:Image.PreserveAspectCrop
            asynchronous:true
            opacity:center.artReady ? .85:0
            Behavior on opacity {NumberAnimation{duration:GameMotion.duration(360);easing.type:Easing.OutCubic}}
        }
    }
    Rectangle {
        anchors.fill:parent
        opacity:.58+.42*center.progress
        gradient:Gradient {
            GradientStop {position:0;color:"#d1060811"}
            GradientStop {position:.105;color:"#a5060910"}
            GradientStop {position:.27;color:"#02060910"}
            GradientStop {position:center.section==="music"?.49:.57;color:"#b4090b14"}
            GradientStop {position:.728;color:"#de060810"}
            GradientStop {position:1;color:"#fc07090e"}
        }
    }
    Rectangle {
        visible:center.rich && !center.nowPlaying || center.customizing
        anchors.fill:parent
        gradient:Gradient {
            orientation:Gradient.Horizontal
            GradientStop {position:0;color:"#0005080f"}
            GradientStop {position:center.compact?.23:.41;color:"#1705080f"}
            GradientStop {position:center.compact?.48:.613;color:"#db0b0d14"}
            GradientStop {position:1;color:"#fc090b12"}
        }
    }
    GameBrand {
        id:brand
        visible:!center.section || center.rich || center.customizing
        x:center.side;y:center.height*.054
        ink:"white";size:Math.round(28*center.factor)
    }
    Row {
        anchors.right:parent.right
        anchors.rightMargin:center.side
        anchors.verticalCenter:brand.verticalCenter
        visible:!center.section || center.rich || center.customizing
        spacing:18*center.factor
        LabelLine {
            visible:center.host.capture.manual
            anchors.verticalCenter:parent.verticalCenter
            color:"#ffc9c5";size:16
            text:I18n.tr(center.host.capture.record==="active"?"Recording":"Recording paused")+"  "+center.host.capture.time(center.host.capture.recorded)
        }
        Symbol {
            visible:(!center.rich || center.nowPlaying) && !center.compact && !center.customizing
            glyph:"download"
            width:Math.round(21*center.factor)
            anchors.verticalCenter:parent.verticalCenter
            TapHandler {onTapped:center.choose("downloads")}
        }
        GalleryPngIcon {
            iconName:"game";foreground:"white";size:Math.round(25*center.factor)
            visible:!!center.pad
            anchors.verticalCenter:parent.verticalCenter
        }
        LabelLine {
            anchors.verticalCenter:parent.verticalCenter
            visible:!!center.pad && center.pad.battery<0
            text:"P"+(center.pad?.player || 1)
        }
        Rectangle {
            id:charge
            visible:!!center.pad && center.pad.battery>=0
            width:25*center.factor;height:13*center.factor
            radius:3*center.factor
            color:"transparent"
            border.color:"white"
            border.width:Math.max(1,center.factor)
            anchors.verticalCenter:parent.verticalCenter
            Accessible.role:Accessible.StaticText
            Accessible.name:I18n.tr("Player %1").arg(center.pad?.player || 1)+"   "+(center.pad?.battery ?? 0)+"%"
            Rectangle {
                x:3*center.factor;y:x
                width:(parent.width-2*x)*Math.min(1,Math.max(0,(center.pad?.battery ?? 0)/100))
                height:parent.height-2*y
                radius:1.4*center.factor
                color:center.pad?.charging?"#70ef96":center.pad?.battery<=15?"#ff846f":"white"
            }
            Rectangle {x:parent.width+center.factor;y:parent.height*.31;width:1.8*center.factor;height:parent.height*.38;radius:width;color:"white"}
            HoverHandler {id:batteryHover}
            ToolTip.visible:batteryHover.hovered
            ToolTip.text:Accessible.name
        }
        LabelLine {anchors.verticalCenter:parent.verticalCenter;size:20;font.weight:Font.DemiBold;text:GamePresentation.time(clock.date)}
        GameAvatar {
            visible:!center.compact && !!center.host.community.person.id
            width:36*center.factor
            picture:center.host.community.person.picture || ""
            presence:center.host.community.state?.network==="online"?center.host.community.person.status || "available":"off"
            TapHandler {onTapped:center.host.community.open("me")}
        }
    }
    Loader {
        id:musicPage
        anchors.fill:parent
        active:center.wideMusic && center.visible
        visible:active
        focus:active
        sourceComponent:GameMusic {panel:center;cinematic:true}
    }
    Item {
        id:home
        anchors.fill:parent
        visible:!center.section || center.nowPlaying
        opacity:center.progress
        transform:Translate {y:(1-center.progress)*23*center.factor}
        Column {
            visible:!center.section
            x:center.side
            anchors.bottom:bar.top
            anchors.bottomMargin:Math.max(32*center.factor,center.height*.059)
            width:center.compact?parent.width-2*center.side:parent.width*.51
            spacing:8*center.factor
            LabelLine {
                width:parent.width
                size:16;color:center.secondary
                readonly property string observed:center.live?.seconds>=1 ? center.host.community.time(center.live.seconds) : ""
                text:center.playing ? [center.host.entry?.streamKey && !center.host.streamReady ?
                    I18n.tr("Cloud gaming") : I18n.tr("In game"),observed,center.host.running.games.length>1?"+"+(center.host.running.games.length-1):""].filter(Boolean).join("   ·   ") : "QuickGaming"
                Accessible.name:observed ? I18n.tr("Time in focus this session")+"  "+observed : text
            }
            LabelLine {
                width:parent.width
                size:center.compact?34:50
                font.weight:Font.DemiBold
                font.letterSpacing:-1*center.factor
                text:center.playing?center.host.activeTitle:I18n.tr("Gaming Overlay")
            }
            Item{height:5*center.factor;width:1}
            Row {
                spacing:14*center.factor
                Button {
                    id:resume
                    text:I18n.tr(center.playing?"Resume":"Library")
                    width:Math.max(172*center.factor,action.implicitWidth+45*center.factor)
                    height:Math.round(50*center.factor)
                    onClicked:if(center.playing)center.host.resume();else center.leave("library")
                    Keys.onDownPressed:center.restoreFocus()
                    background:Rectangle {
                        anchors.fill:parent
                        radius:height/2
                        color:resume.down?"#c9ced6":"#fafbff"
                        Rectangle {anchors.fill:parent;anchors.margins:-5;radius:height/2;color:"transparent";visible:resume.activeFocus;border.color:"white";border.width:2}
                    }
                    contentItem:Item {
                        Row {
                            id:action
                            spacing:10*center.factor
                            anchors.centerIn:parent
                            GalleryPngIcon {anchors.verticalCenter:parent.verticalCenter;iconName:"play";size:Math.round(17*center.factor);foreground:"#10141a"}
                            LabelLine {text:resume.text;color:"#0c1019";font.weight:Font.DemiBold}
                        }
                    }
                }
                GamePanelButton {
                    panel:center
                    visible:center.playing
                    text:I18n.tr("Open games")
                    glyph:"notch/more-horizontal"
                    extent:50;iconSize:23
                    onClicked:center.host.running.manage()
                }
            }
        }
        RowLayout {
            id:ribbon
            visible:!center.section && (center.showMusic || center.showCounters)
            anchors {right:parent.right;rightMargin:center.side;bottom:bar.top;bottomMargin:center.height*.066}
            width:Math.min(parent.width*.455,(center.showMusic && center.showCounters ? 503:center.showMusic?458:231)*center.factor)
            spacing:Math.round(21*center.factor)
            GameMusic {
                id:compactMusic
                panel:center
                visible:center.showMusic
                compact:true
                ribbonMode:true
                summaryOnly:center.showCounters
                Layout.fillWidth:true
                Layout.minimumWidth:0
            }
            Rectangle {
                visible:center.showCounters && center.showMusic
                implicitWidth:1
                implicitHeight:57*center.factor
                color:"#39ffffff"
            }
            Button {
                id:awards
                visible:center.showCounters
                objectName:"quickgaming-award-progress"
                implicitWidth:Math.min(ribbon.width*.45,211*center.factor)
                implicitHeight:64*center.factor
                text:I18n.tr("Achievements")
                padding:0
                hoverEnabled:true
                Accessible.name:[text,count.text,ToolTip.text].join("  ")
                ToolTip.visible:hovered || visualFocus
                ToolTip.text:center.counters?.source==="steam" ? "Steam" : I18n.tr("Linked achievement file")
                onClicked:center.choose("progress")
                background:Rectangle {
                    color:awards.hovered?"#18ffffff":"transparent"
                    radius:14*center.factor
                    border.color:awards.visualFocus?"white":"transparent"
                }
                contentItem:ColumnLayout {
                    spacing:0
                    Item {Layout.fillHeight:true}
                    RowLayout {
                        spacing:9*center.factor
                        GameSymbol {iconName:"award";foreground:"#f9dda2";size:Math.round(20*center.factor)}
                        LabelLine {Layout.fillWidth:true;Layout.minimumWidth:0;text:awards.text;size:19;font.weight:Font.DemiBold}
                        LabelLine {
                            id:count
                            size:16
                            color:center.secondary
                            text:center.counters ? center.counters.done+" / "+center.counters.total : ""
                        }
                    }
                    Rectangle {
                        Layout.topMargin:9*center.factor
                        Layout.fillWidth:true
                        implicitHeight:Math.round(5*center.factor)
                        color:"#40ffffff"
                        radius:height/2
                        Rectangle {
                            width:center.counters?parent.width*center.counters.done/center.counters.total:0
                            height:parent.height;radius:height/2;color:"#f1e4cc"
                            Behavior on width {NumberAnimation{duration:GameMotion.duration(300);easing.type:Easing.OutCubic}}
                        }
                    }
                    Item {Layout.fillHeight:true}
                }
            }
        }
        Rectangle {
            anchors.fill:bar
            anchors.margins:-bar.cell*.10
            radius:height/2
            visible:bar.visible
            color:center.solid?"#151922":"#9b090d16"
            border.color:"#38ffffff"
            Rectangle {
                anchors.fill:parent;radius:parent.radius
                visible:!center.solid
                gradient:Gradient {
                    GradientStop {position:0;color:"#24ffffff"}
                    GradientStop {position:.52;color:"#06ffffff"}
                    GradientStop {position:1;color:"#12ffffff"}
                }
            }
        }
        Row {
            id:bar
            anchors.horizontalCenter:parent.horizontalCenter
            anchors.bottom:parent.bottom
            anchors.bottomMargin:Math.min(center.height*.078,64*center.factor)
            readonly property real cell:Math.round(Math.min(69*center.factor,(center.width-2*center.side)/(center.actions.length+(center.compact?1:5.95))))
            readonly property real divider:Math.round(cell*.47)
            Repeater {
                id:rail
                model:center.actions
                Button {
                    id:button
                    required property int index
                    required property var modelData
                    readonly property bool picked:center.selected===index
                    readonly property string symbol:modelData.key
                    readonly property real inset:modelData.divider?bar.divider:0
                    height:bar.cell;width:bar.cell+inset
                    leftPadding:inset
                    rightPadding:0
                    Rectangle {
                        visible:button.inset>0
                        x:button.inset*.5
                        anchors.verticalCenter:parent.verticalCenter
                        width:1;height:bar.cell*.34;color:"#5affffff"
                    }
                    hoverEnabled:true
                    text:modelData.label
                    objectName:"quickgaming-"+modelData.key
                    Accessible.name:text
                    Accessible.selected:picked
                    focusPolicy:Qt.StrongFocus
                    onActiveFocusChanged:if(activeFocus)center.selected=index
                    HoverHandler {onPointChanged:if(hovered)center.selected=button.index}
                    onClicked:{center.selected=index;center.choose(modelData.key)}
                    background:Rectangle {
                        anchors.centerIn:parent
                        anchors.horizontalCenterOffset:button.inset*.5
                        width:bar.cell*.79;height:width
                        radius:width/2
                        color:button.picked?(center.nowPlaying?"#32ffffff":"#fafbff"):button.hovered?"#28ffffff":"transparent"
                        scale:button.down?.93:button.picked?1:.89
                        Behavior on color {ColorAnimation{duration:GameMotion.duration(170)}}
                        Behavior on scale {NumberAnimation{duration:GameMotion.duration(210);easing.type:Easing.OutCubic}}
                    }
                    contentItem:Item {
                        Symbol {
                            visible:!!button.modelData.icon
                            glyph:button.modelData.icon || ""
                            anchors.centerIn:parent
                            width:Math.round(bar.cell*.36)
                            layer.enabled:button.picked && !center.nowPlaying
                            layer.effect:MultiEffect {colorization:1;colorizationColor:"#10141c"}
                        }
                        GalleryPngIcon {
                            visible:!!button.modelData.symbol
                            anchors.centerIn:parent
                            iconName:button.modelData.symbol || "game"
                            size:Math.round(bar.cell*.43)
                            foreground:button.picked && !center.nowPlaying?"#10141c":"white"
                        }
                        Rectangle {
                            visible:(button.symbol==="inbox" && (NotifService.unreadCount>0 || center.host.community.newUpdates>0)) ||
                                (button.symbol==="social" && center.host.community.unread>0) ||
                                (button.symbol==="capture" && center.host.capture.manual)
                            anchors {right:parent.right;top:parent.top;margins:Math.round(bar.cell*.17)}
                            height:Math.round(bar.cell*.13);width:height;radius:height/2;color:"#ff6157"
                        }
                    }
                }
            }
        }
        LabelLine {
            anchors.top:bar.bottom;anchors.topMargin:3*center.factor
            width:Math.min(center.width*.4,250*center.factor)
            readonly property var activeButton:rail.itemAt(center.selected)
            x:Math.max(center.side,Math.min(parent.width-center.side-width,bar.x+(activeButton?.x || 0)+(activeButton?.inset || 0)+bar.cell*.5-width/2))
            horizontalAlignment:Text.AlignHCenter
            size:15
            text:center.actions[center.selected]?.label || ""
            Behavior on x {NumberAnimation{duration:GameMotion.duration(200);easing.type:Easing.OutCubic}}
        }
        ControllerPrompt {
            anchors.verticalCenter:bar.verticalCenter
            x:center.side
            visible:!center.compact && implicitWidth<bar.x-x-12
            action:3;caption:I18n.tr(center.nowPlaying?"Search":"Customize");foreground:"white";factor:center.factor
            actionable:true;onActivated:if(center.nowPlaying)center.host.audio.open("find");else center.openSection("customize")
        }
        ControllerPrompt {
            anchors {right:parent.right;rightMargin:center.side;verticalCenter:bar.verticalCenter}
            action:1;caption:I18n.tr("Back");foreground:"white";factor:center.factor
            visible:!center.compact && x>bar.x+bar.width+12
            actionable:true;onActivated:center.back()
        }
    }
    Item {
        id:sidePage
        visible:center.rich && !center.wideMusic
        width:Math.min(center.width-center.side*2,center.section==="inbox"?Math.max(center.width*.345,453*center.factor):Math.max(center.width*.40,510*center.factor))
        anchors {right:parent.right;rightMargin:center.side;top:parent.top;bottom:parent.bottom}
        LabelLine {
            id:heading
            y:parent.height*.145
            width:parent.width-(quiet.visible?quiet.width:0)
            size:34
            font.weight:Font.DemiBold
            text:center.sectionTitle
        }
        GamePanelButton {
            id:quiet
            visible:center.section==="inbox" && !!center.subview?.messages?.length
            enabled:!center.subview?.clearSnapshot
            anchors.verticalCenter:heading.verticalCenter
            anchors.right:parent.right
            panel:center
            glyph:"notch/moon";single:true;flatStyle:true
            marked:NotifService.dndEnabled
            text:I18n.tr("Do Not Disturb")
            onClicked:NotifService.dndEnabled=!NotifService.dndEnabled
        }
        Flickable {
            id:list
            anchors {left:parent.left;right:parent.right;top:heading.bottom;topMargin:20*center.factor;bottom:sideHints.top;bottomMargin:12}
            contentWidth:width;contentHeight:details.implicitHeight
            boundsBehavior:Flickable.StopAtBounds
            clip:true
            ScrollBar.vertical:ScrollBar {policy:ScrollBar.AsNeeded}
            Loader {
                id:details
                width:parent.width-12
                x:4
                active:center.visible && (center.section==="inbox" || (center.section==="music" && center.compact))
                focus:active
                sourceComponent:center.section==="music"?music:inbox
                Component {id:music;GameMusic {panel:center; availableHeight:list.height}}
                Component {id:inbox;GameInbox {panel:center;viewport:list}}
            }
        }
        RowLayout {
            id:sideHints
            anchors {right:parent.right;bottom:parent.bottom;bottomMargin:center.height*.055}
            width:Math.min(implicitWidth,parent.width)
            spacing:25*center.factor
            ControllerPrompt {
                action:1;caption:I18n.tr("Back");foreground:"white";factor:center.factor
                actionable:true;onActivated:center.back()
            }
            ControllerPrompt {
                visible:center.section==="inbox" && !!center.subview?.canDismiss
                Layout.minimumWidth:0
                action:0;caption:center.subview?.primaryLabel || "";foreground:"white";factor:center.factor
                actionable:true;onActivated:center.subview?.activateSelected()
            }
        }
    }
    Row {
        visible:center.section==="inbox" && !center.compact && !center.subview?.clearSnapshot
        x:center.side
        anchors.verticalCenter:sidePage.bottom
        anchors.verticalCenterOffset:-center.height*.055-height*.5
        spacing:24*center.factor
        ControllerPrompt {
            action:2;caption:I18n.tr("Dismiss");foreground:"white";factor:center.factor
            visible:!!center.subview?.canDismiss
            actionable:true;onActivated:center.subview?.shortcut(2)
        }
        ControllerPrompt {
            action:3;caption:I18n.tr("Do Not Disturb");foreground:"white";factor:center.factor
            actionable:true;onActivated:center.subview?.shortcut(3)
        }
    }
    Loader {
        id:pane
        anchors.fill:parent
        active:!center.rich && !!center.section
        focus:active
        sourceComponent:center.customizing?custom:center.section==="capture"?capture:
            center.section==="wifi" || center.section==="bluetooth"?radios:control
        Component {id:radios;GameConnections {panel:center;full:false}}
        Component {id:custom;GameStripEditor {onGame:true;onClosed:center.back()}}
        Component {id:control;GameControlSheet {panel:center}}
        Component {id:capture;GameCaptureMenu {host:center.host;onDismissed:{center.section="";Qt.callLater(center.restoreFocus)}}}
    }
}

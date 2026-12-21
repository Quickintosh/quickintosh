pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import qs.services
import qs.components

// A shared, screen-sized controller surface for the launcher and in-game tools.
// A row has an id and label. Optional icon, value, toggle, detail and stepper
// properties are presentation data only. The caller owns the actual action.
FocusScope {
    id: sheet
    required property string title
    required property var rows
    property string heading: "QuickGaming"
    property string breadcrumb:""
    property bool cinematic:false
    property bool albumBackdrop:false
    property string listHeading:""
    property real edgeShade:.83
    property real sceneMass:1
    property color sceneTint:sceneMass>=1?"#3906070e":"#7107080e"
    property real artworkHeight:.195
    property real visualFraction:.345
    property real decisionAspect:.63
    property real decisionWidth:.44
    property real artworkWidth:.267
    property real artworkTop:.227
    property string visualTitle:title
    property bool preferLogo:false
    property string statusIcon:""
    property string statusText:""
    property real columnFraction:.465
    property string description: ""
    property string symbol: ""
    property Component feature:null
    // Fullscreen pickers place their control between the title and value.
    property bool decisionPicker:false
    property bool leadingDecision:false
    property real decisionProgress:-1
    property Component panelContent:null
    property Component beforeList:null
    property Component afterList:null
    property Component extraPrompts:null
    property var customNavigation:null
    property var captureKey:null
    property var panelPerson:null
    property real rowHeight:64
    property real panelFraction:.37
    property string artwork: ""
    property string landscape: ""
    property string shortcut: ""
    property string secondaryShortcut: ""
    property bool reorderMode:false
    property bool inPanel:false
    property bool inheritBackground:false
    property bool externalHeader:false
    property bool alignPanelTop:false
    property real listTop:.147
    property bool consoleSettings:false
    property bool centered:false
    property bool retainRow:false
    property string lastRow:""
    property string fallbackRow:""
    property string atmosphere:""
    property string accept: ""
    property bool full: false
    property bool busy: false
    property bool dismissOnBackground: true
    property int index: 0
    property bool trackVisibleRows:false
    signal rowsViewed(var entries)
    property bool simple: prefs.increaseContrast || prefs.reduceTransparency
    readonly property var prefs: SettingsPreferences.accessibility
    readonly property real unit: Math.min(2,Math.max(.82,Math.min(width/1330,height/765)))*Math.min(1.45,prefs.textScale)
    readonly property real side: Math.round(Math.min(width*.058,112))
    readonly property bool compact: width<850*unit || height<510*unit
    readonly property bool narrow: width<760*unit
    readonly property var selected: rows[index] || null
    property real entrance: 0
    signal choose(string key, int delta)
    signal dismissed()
    signal shortcutPressed()
    signal secondaryPressed()
    signal moveSelection(int delta)
    signal shoulder(bool next)
    signal more()
    focus:visible && enabled
    Accessible.role:Accessible.Dialog
    Accessible.name:title
    NumberAnimation {
        running: sheet.visible
        target:sheet;property:"entrance"
        from:0;to:1
        duration:GameMotion.duration(365)
        easing.type:Easing.OutCubic
    }
    function selectable(i) {
        const target=Math.max(0,Math.min(i,rows.length-1))
        if(!rows[target]?.disabled)return target
        const enabled=rows.findIndex(row=>!row.disabled)
        return enabled<0?target:enabled
    }
    onRowsChanged: {
        const same=retainRow && lastRow ? rows.findIndex(r=>r.id===lastRow && !r.disabled):-1
        const fallback=same<0 && retainRow && lastRow && fallbackRow ? rows.findIndex(r=>r.id===fallbackRow && !r.disabled):-1
        if(same>=0)index=same
        else if(fallback>=0)index=fallback
        else if(index>=rows.length || rows[index]?.disabled)index=selectable(index)
        if(retainRow)lastRow=rows[index]?.id || ""
        if(trackVisibleRows)seen.restart()
    }
    // Wait for the list to settle. Only delegates actually in the viewport
    // count, excluding cached items above and below the scroll position.
    Timer {
        id:seen
        interval:240
        onTriggered:{
            if(!sheet.trackVisibleRows || !sheet.visible || !sheet.enabled || sheet.busy || list.moving || !(list.height>0))return
            const entries=[]
            for(const item of list.contentItem.children) {
                if(!item?.visible || !item.modelData || !(item.height>0))continue
                const overlap=Math.min(list.contentY+list.height,item.y+item.height)-Math.max(item.y,list.contentY)
                if(overlap>=Math.min(item.height,list.height)*.8)entries.push(item.modelData)
            }
            if(entries.length)sheet.rowsViewed(entries)
        }
    }
    onTrackVisibleRowsChanged:if(trackVisibleRows)seen.restart()
    onBusyChanged:if(trackVisibleRows && !busy)seen.restart()
    onEnabledChanged:if(trackVisibleRows && enabled)seen.restart()
    function command(i,delta) {
        const row=rows[i]
        if(!row || row.disabled || busy)return
        index=i
        choose(row.id,delta)
    }
    function navigate(code) {
        if(customNavigation && customNavigation(code))return
        if(code===1) {dismissed();return}
        if(busy)return
        if(code===9 || code===10) {shoulder(code===10);return}
        if(code===2 && shortcut){shortcutPressed();return}
        if(code===3){secondaryPressed();return}
        if(code===6){more();return}
        if(!rows.length)return
        if(code===11 || code===12) {
            const d=code===11 ? -1 : 1
            if(reorderMode){moveSelection(d);return}
            for(let n=1;n<=rows.length;n++) {
                const next=(index+d*n+rows.length)%rows.length
                if(!rows[next].disabled) {index=next;break}
            }
        } else if(code===0)command(index,0)
        else if((code===13 || code===14) && selected?.stepper)command(index,code===13 ? -1:1)
        else if((code===13 || code===14) && rows.length===2 && !rows[code===13 ? 0:1]?.disabled)index=code===13 ? 0:1
    }
    function reveal() {
        if(!visible || index<0 || index>=list.count)return
        // Replacing a list resets Qt's current item even if the logical
        // selection has not changed. Restore it after the view resets.
        if(list.currentIndex!==index)list.currentIndex=index
        list.positionViewAtIndex(index,ListView.Contain)
    }
    onIndexChanged:{
        if(retainRow)lastRow=rows[index]?.id || ""
        Qt.callLater(reveal)
    }
    onHeightChanged:Qt.callLater(reveal)
    onVisibleChanged:if(visible){
        if(enabled)forceActiveFocus()
        Qt.callLater(reveal)
        if(trackVisibleRows)seen.restart()
    }
    // Sheets also live in preloaded, hidden editors. They must not take
    // focus from the active library or handle keys intended for its rows.
    Component.onCompleted:{if(visible && enabled)forceActiveFocus();Qt.callLater(reveal)}
    Keys.onPressed:event=>{
        if(!visible || !enabled)return
        Controllers.method="keyboard"
        if(captureKey && captureKey(event)){event.accepted=true;return}
        let key=[Qt.Key_Return,Qt.Key_Escape,Qt.Key_X,Qt.Key_Y,Qt.Key_Tab,Qt.Key_F1,Qt.Key_Menu,
            Qt.Key_O,Qt.Key_I,Qt.Key_Q,Qt.Key_E,Qt.Key_Up,Qt.Key_Down,Qt.Key_Left,Qt.Key_Right].indexOf(event.key)
        if(event.key===Qt.Key_Enter || event.key===Qt.Key_Space)key=0
        if(event.key===Qt.Key_F)key=2
        if(event.key===Qt.Key_S)key=3
        if(key>=0 && (!event.isAutoRepeat || key>=11))navigate(key)
        event.accepted=true
    }
    TapHandler {onTapped:Controllers.method="pointer"}
    Rectangle {
        anchors.fill:parent
        visible:!sheet.inPanel && !sheet.inheritBackground
        opacity:sheet.full || sheet.simple ? 1:.55+sheet.entrance*.45
        gradient:Gradient {
            orientation:Gradient.Horizontal
            GradientStop {position:0;color:sheet.full ? "#0a1523":sheet.simple?"#090e17":"#42030811"}
            GradientStop {position:.40;color:sheet.full ? "#101d2e":sheet.simple?"#090e17":"#98040710"}
            GradientStop {position:.58;color:sheet.full ? "#0e1827":sheet.simple?"#090e17":"#f5090e18"}
            GradientStop {position:1;color:sheet.full?"#0a101c":"#fe080c14"}
        }
    }
    Loader {
        active:!sheet.inheritBackground && !sheet.cinematic && sheet.visible && !sheet.simple && !!sheet.landscape && sheet.prefs.gamingBackdrop
        anchors.fill:parent
        sourceComponent:Item {
            Image {
                anchors.fill:parent
                source:sheet.landscape
                sourceSize:Qt.size(Math.min(1920,sheet.width),0)
                asynchronous:true;fillMode:Image.PreserveAspectCrop
                opacity:sheet.entrance*.74
            }
            Rectangle {
                anchors.fill:parent
                gradient:Gradient {
                    orientation:Gradient.Horizontal
                    GradientStop {position:0;color:"#42070d18"}
                    GradientStop {position:.355;color:"#8c09101f"}
                    GradientStop {position:.55;color:"#df09111f"}
                    GradientStop {position:1;color:"#fa090f1b"}
                }
            }
        }
    }
    Rectangle {
        anchors.fill:parent
        visible:!sheet.inPanel && !sheet.cinematic && !sheet.inheritBackground
        gradient:Gradient {
            GradientStop {position:0;color:"#83030910"}
            GradientStop {position:.25;color:"#00102239"}
            GradientStop {position:.64;color:sheet.full?"#33113258":"#00070911"}
            GradientStop {position:1;color:"#fc080b12"}
        }
    }
    Loader {
        active:sheet.albumBackdrop && sheet.visible && !sheet.simple
        anchors.fill:parent
        sourceComponent:GameAtmosphere {
            picture:GameImages.musicScene
            music:true
            amount:.71
            base:"black"
        }
    }
    Loader {
        active:sheet.cinematic && !sheet.albumBackdrop && sheet.visible && !sheet.simple
        anchors.fill:parent
        sourceComponent:GameSceneBackground {
            picture:sheet.prefs.gamingBackdrop ? sheet.landscape:""
            motion:GameMotion.duration(1)>0
            end:1;leftEdge:sheet.edgeShade;rightEdge:true;mass:sheet.sceneMass
            Rectangle {anchors.fill:parent;color:sheet.sceneTint}
        }
    }
    Loader {
        active:sheet.consoleSettings && !sheet.simple && sheet.visible
        anchors.fill:parent
        sourceComponent:GameAtmosphere {
            picture:sheet.atmosphere
            base:GameImages.shade(GameImages.style)
            GameWallpaperVideo {opacity:.42}
            amount:.72
            Rectangle {anchors.fill:parent;color:"#38050a13"}
        }
    }
    MouseArea {anchors.fill:parent;onClicked:if(sheet.dismissOnBackground)sheet.dismissed()}
    component Caption:Text {
        font.family:"SF Pro Text"
        font.pixelSize:Math.round(18*sheet.unit)
        font.weight:Font.Medium
        textFormat:Text.PlainText
        color:"#f6f8fd"
        elide:Text.ElideRight
        verticalAlignment:Text.AlignVCenter
    }
    Item {
        id:brand
        opacity:sheet.externalHeader?0:1
        enabled:!sheet.externalHeader
        x:sheet.side
        y:Math.round(sheet.height*.053)
        width:sheet.width-2*x
        height:Math.round(37*sheet.unit)
        visible:(!sheet.centered || !!sheet.breadcrumb) && !sheet.compact && !sheet.inPanel
        GameBrand {
            anchors.verticalCenter:parent.verticalCenter
            visible:!sheet.breadcrumb
            size:Math.round(28*sheet.unit)
            ink:"#f8faff"
        }
        Row {
            visible:!!sheet.breadcrumb
            anchors.verticalCenter:parent.verticalCenter
            spacing:12*sheet.unit
            GameSymbol {iconName:"chevron-down";rotation:90;size:Math.round(22*sheet.unit);anchors.verticalCenter:parent.verticalCenter}
            Caption {
                width:Math.min(implicitWidth,brand.width*.45)
                elide:Text.ElideRight
                text:sheet.breadcrumb
                font.weight:Font.DemiBold
                font.pixelSize:Math.round(20*sheet.unit)
            }
            TapHandler {onTapped:sheet.dismissed()}
        }
        SystemClock {id:watch;precision:SystemClock.Minutes}
        Row {
            anchors.right:parent.right
            anchors.verticalCenter:parent.verticalCenter
            spacing:10*sheet.unit
            GameSymbol {
                visible:!!sheet.statusIcon
                iconName:sheet.statusIcon
                anchors.verticalCenter:parent.verticalCenter
                size:Math.round(19*sheet.unit)
            }
            Caption {
                width:Math.min(implicitWidth,brand.width*.42)
                elide:Text.ElideRight
                color:"#dae0ec"
                text:sheet.statusText || (sheet.panelPerson || sheet.breadcrumb ? GamePresentation.time(watch.date) : sheet.heading==="QuickGaming" ? "" : sheet.heading)
            }
            Loader {
                visible:active
                active:!!sheet.panelPerson
                anchors.verticalCenter:parent.verticalCenter
                sourceComponent:GameAvatar {
                    width:Math.round(36*sheet.unit)
                    picture:sheet.panelPerson?.picture || ""
                }
            }
        }
    }
    Item {
        id:hero
        visible:!sheet.centered && sheet.full && !sheet.narrow
        x:sheet.side
        width:sheet.width*.355
        readonly property real gap:sheet.cinematic ? Math.min(sheet.height*(sheet.sceneMass>=1?.025:.064),53*sheet.unit) : 24*sheet.unit
        height:visual.height+copy.implicitHeight+gap
        anchors.verticalCenter:parent.verticalCenter
        anchors.verticalCenterOffset:sheet.cinematic ? Math.min(0,sheet.height*sheet.artworkTop-(sheet.height-height)/2) : 0
        opacity:sheet.entrance
        transform:Translate {y:(1-sheet.entrance)*11}
        Item {
            id:visual
            width:sheet.cinematic ? Math.min(parent.width,sheet.artworkWidth*sheet.width):parent.width
            height:Math.max(34,Math.min(sheet.height*(sheet.cinematic?sheet.artworkHeight:sheet.visualFraction),sheet.height*.72-copy.implicitHeight-hero.gap))
            Image {
                id:picture
                anchors.fill:parent
                source:hero.visible ? sheet.artwork:""
                verticalAlignment:Image.AlignVCenter
                sourceSize:Qt.size(Math.min(1150,sheet.width*.65),0)
                horizontalAlignment:Image.AlignLeft
                fillMode:Image.PreserveAspectFit
                asynchronous:true
                smooth:true
                retainWhileLoading:true
            }
            Loader {
                anchors.fill:parent
                active:hero.visible && !!sheet.feature
                sourceComponent:sheet.feature
            }
            GameSymbol {
                anchors.verticalCenter:parent.verticalCenter
                visible:!sheet.feature && picture.status!==Image.Ready && !!sheet.symbol
                size:Math.round(Math.min(visual.height*.76,visual.width*.52))
                foreground:"#eef5ff"
                iconName:sheet.symbol || "settings"
            }
        }
        Column {
            id:copy
            anchors.top:visual.bottom
            anchors.topMargin:hero.gap
            width:parent.width
            spacing:Math.round(17*sheet.unit)
            Caption {
                visible:!sheet.preferLogo || picture.status!==Image.Ready
                text:sheet.visualTitle
                font.family:"SF Pro Display"
                font.pixelSize:Math.round((sheet.cinematic ? 41 : 46)*sheet.unit)
                font.weight:Font.DemiBold
                font.letterSpacing:-1.1*sheet.unit
                width:parent.width
                wrapMode:Text.Wrap
                maximumLineCount:2
            }
            Caption {
                width:parent.width
                color:"#d8e0ed"
                text:sheet.description
                font.pixelSize:Math.round(19*sheet.unit)
                wrapMode:Text.Wrap
                maximumLineCount:sheet.compact?3:4
                lineHeight:1.23
            }
        }
    }
    ColumnLayout {
        id:body
        visible:!sheet.centered
        width:sheet.narrow ? sheet.width-2*sheet.side : sheet.full ? sheet.width*sheet.columnFraction :
            Math.min(sheet.width*.45,Math.max(425*sheet.unit,sheet.width*sheet.panelFraction))
        height:Math.min(implicitHeight,Math.max(80,footer.y-(brand.visible || sheet.inPanel?brand.y+brand.height:0)-42*sheet.unit))
        anchors.right:parent.right
        anchors.rightMargin:sheet.side
        anchors.verticalCenter:parent.verticalCenter
        anchors.verticalCenterOffset:sheet.alignPanelTop && !sheet.compact ? Math.min(0,Math.max(brand.y+brand.height+22*sheet.unit, sheet.height*sheet.listTop)-(sheet.height-height)/2) : brand.visible || sheet.inPanel ? 0:-footer.height*.5
        spacing:Math.round((sheet.compact?8:sheet.inPanel?28:17)*sheet.unit)
        opacity:sheet.entrance
        transform:Translate {y:(1-sheet.entrance)*15}
        GameSymbol {
            visible:!hero.visible && !!sheet.symbol && !sheet.compact && !sheet.panelContent && sheet.rows.length<=3
            iconName:sheet.symbol || "settings"
            size:Math.round(47*sheet.unit)
            foreground:"white"
        }
        Caption {
            visible:!hero.visible || !!sheet.listHeading
            text:hero.visible?sheet.listHeading:sheet.title
            font.family:"SF Pro Display"
            font.pixelSize:Math.round((sheet.compact?30:sheet.listHeading?31:39)*sheet.unit)
            font.weight:Font.DemiBold
            font.letterSpacing:-.9*sheet.unit
            Layout.fillWidth:true
            wrapMode:Text.Wrap
            maximumLineCount:2
        }
        Loader {
            visible:active
            active:!hero.visible && !sheet.centered && !!sheet.feature && sheet.externalHeader
            sourceComponent:sheet.feature
            Layout.fillWidth:true
            Layout.preferredHeight:Math.min(sheet.height*.17,body.width*.42)
        }
        Image {
            visible:!sheet.panelContent && !hero.visible && !!sheet.artwork && !sheet.compact && status===Image.Ready
            Layout.preferredWidth:Math.min(260*sheet.unit,body.width)
            Layout.preferredHeight:Math.min(120*sheet.unit,sheet.height*.19)
            asynchronous:true
            source:!sheet.full ? sheet.artwork : ""
            fillMode:Image.PreserveAspectFit
            horizontalAlignment:Image.AlignLeft
            sourceSize:Qt.size(580,0)
        }
        Caption {
            visible:!sheet.panelContent && !hero.visible && !!sheet.description
            Layout.fillWidth:true
            text:sheet.description
            font.pixelSize:Math.round((sheet.compact?16:18)*sheet.unit)
            wrapMode:Text.Wrap
            maximumLineCount:sheet.compact?2:4
            color:"#dfe4ed"
            lineHeight:1.23
        }
        Loader {
            active:!!sheet.panelContent
            sourceComponent:sheet.panelContent
            Layout.fillWidth:true
            Layout.preferredHeight:active ? implicitHeight:0
            visible:active
        }
        Loader {
            active:!!sheet.beforeList && sheet.visible
            sourceComponent:sheet.beforeList
            Layout.fillWidth:true
            Layout.preferredHeight:active ? implicitHeight:0
            visible:active
        }
        ListView {
            id:list
            // Music switches between full-screen views. Avoid incubating offscreen rows during teardown.
            cacheBuffer:sheet.albumBackdrop?0:Math.round(160*sheet.unit)
            visible:!sheet.panelContent
            Layout.fillWidth:true
            Layout.preferredHeight:contentHeight
            Layout.fillHeight:true
            Layout.minimumHeight:Math.min(59*sheet.unit,contentHeight)
            clip:true
            spacing:Math.round((sheet.consoleSettings && sheet.rows.length<=7?11:6)*sheet.unit)
            boundsBehavior:Flickable.StopAtBounds
            onCountChanged:Qt.callLater(sheet.reveal)
            onCurrentIndexChanged:if(currentIndex!==sheet.index)Qt.callLater(sheet.reveal)
            onContentYChanged:if(sheet.trackVisibleRows)seen.restart()
            onHeightChanged:{Qt.callLater(sheet.reveal);if(sheet.trackVisibleRows)seen.restart()}
            onMovementEnded:if(sheet.trackVisibleRows)seen.restart()
            // Reading a message or updating download progress must not
            // rebuild the view, reset scrolling or lose the focus frame.
            model:sheet.panelContent || (sheet.albumBackdrop && !sheet.visible) ? 0:sheet.rows.length
            highlightMoveDuration:GameMotion.duration(165)
            highlightResizeDuration:GameMotion.duration(160)
            highlightMoveVelocity:-1
            highlightResizeVelocity:-1
            highlight:Rectangle {
                radius:Math.round(18*sheet.unit)
                color:sheet.prefs.increaseContrast || sheet.prefs.reduceTransparency?"#364456":"transparent"
                Rectangle {
                    z:-1
                    anchors.fill:parent;radius:parent.radius
                    visible:!sheet.prefs.increaseContrast && !sheet.prefs.reduceTransparency
                    gradient:Gradient {
                        GradientStop {position:0;color:"#32ffffff"}
                        GradientStop {position:.52;color:"#18ffffff"}
                        GradientStop {position:1;color:"#21ffffff"}
                    }
                }
                border.color:sheet.reorderMode?"#ffe398":"#f1f5ff"
                border.width:sheet.prefs.increaseContrast ? 3:Math.max(1.4,2*sheet.unit)
            }
            delegate:AbstractButton {
                id:option
                required property int index
                readonly property var modelData:sheet.rows[index] || ({})
                width:list.width
                height:Math.max(Math.round((sheet.compact ? 53:sheet.inPanel?51:sheet.rowHeight)*sheet.unit),line.implicitHeight+Math.round(22*sheet.unit))
                objectName:"quickgaming-"+modelData.id
                enabled:!sheet.busy && !modelData.disabled
                opacity:enabled || modelData.informational ? 1:.52
                hoverEnabled:true
                padding:0
                text:modelData.label || ""
                Accessible.name:[text,modelData.value,modelData.detail].filter(Boolean).join(", ")
                Accessible.selected:sheet.index===index
                Accessible.checkable:modelData.toggle!==undefined
                Accessible.checked:!!modelData.toggle
                focusPolicy:Qt.NoFocus
                onClicked:sheet.command(index,0)
                HoverHandler {
                    cursorShape:Qt.PointingHandCursor
                    onPointChanged:if(hovered && option.enabled && !list.moving && !sheet.reorderMode)sheet.index=option.index
                }
                background:Rectangle {
                    color:option.down?"#24ffffff":"transparent"
                    radius:17*sheet.unit
                }
                contentItem:RowLayout {
                    id:line
                    spacing:Math.round(15*sheet.unit)
                    Item {Layout.preferredWidth:Math.round(3*sheet.unit)}
                    Loader {
                        active:!!option.modelData.art
                        visible:active
                        Layout.preferredHeight:Math.round(48*sheet.unit)
                        Layout.preferredWidth:Layout.preferredHeight
                        sourceComponent:Image {
                            fillMode:Image.PreserveAspectCrop
                            clip:true
                            asynchronous:true
                            sourceSize:Qt.size(144,144)
                            source:option.modelData.art || ""
                        }
                    }
                    Loader {
                        active:!!option.modelData.game
                        visible:active
                        Layout.preferredHeight:Math.round(43*sheet.unit)
                        Layout.preferredWidth:Math.round(76*sheet.unit)
                        sourceComponent:GameArt {game:option.modelData.game}
                    }
                    Loader {
                        active:!!option.modelData.avatar
                        visible:active
                        Layout.preferredWidth:Math.round(46*sheet.unit)
                        Layout.preferredHeight:Layout.preferredWidth
                        sourceComponent:GameAvatar {
                            picture:option.modelData.picture || ""
                            presence:option.modelData.presence || ""
                        }
                    }
                    GameSymbol {
                        visible:!!option.modelData.icon
                        iconName:visible?option.modelData.icon:"settings"
                        rotation:option.modelData.rotation || 0
                        size:Math.round(22*sheet.unit)
                        foreground:option.modelData.tint || "#f3f6fc"
                    }
                    ColumnLayout {
                        spacing:3
                        Layout.fillWidth:true
                        Caption {
                            Layout.fillWidth:true
                            font.weight:option.ListView.isCurrentItem?Font.DemiBold:Font.Medium
                            text:option.text
                            maximumLineCount:2
                            wrapMode:Text.Wrap
                        }
                        Caption {
                            visible:!!text
                            Layout.fillWidth:true
                            font.weight:Font.Normal
                            font.pixelSize:Math.round(15*sheet.unit)
                            text:option.modelData.detail || ""
                            color:"#c6cede"
                            wrapMode:Text.Wrap
                            maximumLineCount:2
                        }
                        Rectangle {
                            visible:option.modelData.progress!==undefined
                            Layout.fillWidth:true
                            Layout.preferredHeight:Math.max(4,5*sheet.unit)
                            Layout.topMargin:4*sheet.unit
                            radius:height/2
                            color:"#40dee7f6"
                            Rectangle {
                                width:parent.width*Math.max(0,Math.min(1,option.modelData.progress || 0))
                                height:parent.height;radius:height/2
                                color:"#b6dafd"
                            }
                        }
                    }
                    GalleryPngIcon {
                        visible:!!option.modelData.stepper && !option.modelData.disabled
                        iconName:"back";rotation:180
                        foreground:"#e1e7f0"
                        size:Math.round(15*sheet.unit)
                    }
                    Caption {
                        visible:!!text
                        Layout.maximumWidth:option.width*.37
                        horizontalAlignment:Text.AlignRight
                        text:option.modelData.value || ""
                        color:option.modelData.large?"white":"#d5deec"
                        font.pixelSize:Math.round((option.modelData.large?24:16)*sheet.unit)
                    }
                    Rectangle {
                        visible:option.modelData.toggle!==undefined
                        Layout.preferredWidth:Math.round(42*sheet.unit)
                        Layout.preferredHeight:Math.round(24*sheet.unit)
                        radius:height/2
                        color:option.modelData.toggle ? (sheet.prefs.increaseContrast?"#ecf3ff":"#74dfbc"):"#405063"
                        Behavior on color {ColorAnimation {duration:GameMotion.duration(145)}}
                        Rectangle {
                            anchors.verticalCenter:parent.verticalCenter
                            height:parent.height-6
                            width:height
                            radius:height/2
                            x:option.modelData.toggle ? parent.width-width-3 : 3
                            color:option.modelData.toggle ? "#111b2a":"white"
                            Behavior on x {NumberAnimation{duration:GameMotion.duration(155);easing.type:Easing.OutCubic}}
                        }
                    }
                    GalleryPngIcon {
                        visible:option.modelData.toggle===undefined && (option.modelData.stepper || (!option.modelData.terminal && (sheet.full || sheet.rows.length>2)))
                        iconName:"back"
                        foreground:"#e0e7f2"
                        size:Math.round(15*sheet.unit)
                    }
                    Item {Layout.preferredWidth:Math.round(3*sheet.unit)}
                }
            }
        }
        Loader {
            active:!!sheet.afterList && !sheet.compact
            visible:active
            Layout.fillWidth:true
            sourceComponent:sheet.afterList
        }
    }
    Loader {
        anchors.fill:parent
        active:sheet.centered && sheet.visible
        visible:active
        sourceComponent:GameDecision {dialog:sheet}
    }
    Row {
        id:footer
        spacing:Math.round(30*sheet.unit)
        anchors.right:parent.right
        anchors.rightMargin:sheet.side
        anchors.bottom:parent.bottom
        anchors.bottomMargin:Math.round(sheet.height*.052)
        ControllerPrompt {
            action:1;caption:I18n.tr("Back");foreground:"white";factor:sheet.unit*1.10
            actionable:true;onActivated:sheet.dismissed()
        }
        ControllerPrompt {
            visible:!!sheet.selected && !sheet.busy && !sheet.selected?.disabled && !sheet.selected?.informational
            action:0;caption:sheet.accept || I18n.tr("Select");foreground:"white"
            prominent:true;factor:sheet.unit*1.10
            actionable:true;onActivated:sheet.navigate(0)
        }
    }
    Loader {
        visible:active
        active:!!sheet.extraPrompts && !sheet.narrow
        x:sheet.side
        anchors.verticalCenter:footer.verticalCenter
        width:Math.max(0,footer.x-x-24)
        sourceComponent:sheet.extraPrompts
    }
    RowLayout {
        visible:!sheet.narrow && !sheet.extraPrompts && (!!sheet.shortcut || !!sheet.secondaryShortcut)
        anchors.verticalCenter:footer.verticalCenter
        x:sheet.side
        width:Math.max(0,Math.min(implicitWidth,footer.x-x-24))
        spacing:Math.round(30*sheet.unit)
        ControllerPrompt {
            visible:!!sheet.shortcut
            caption:sheet.shortcut
            foreground:"white"
            action:2
            factor:sheet.unit*1.10
            actionable:true
            onActivated:sheet.shortcutPressed()
        }
        ControllerPrompt {
            visible:!!sheet.secondaryShortcut
            caption:sheet.secondaryShortcut
            foreground:"white"
            action:3
            factor:sheet.unit*1.10
            actionable:true
            onActivated:sheet.secondaryPressed()
        }
    }
}

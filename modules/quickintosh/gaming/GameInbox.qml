pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.components
import qs.services
import qs.ui.topbar.statusarea.notifcenter

ColumnLayout {
    id: inbox
    required property var panel
    readonly property real unit: panel.factor
    readonly property bool consoleMode: panel.immersive
    property Flickable viewport:null
    property int restoreSerial:0
    readonly property bool hasSelection:!!selection?.control && (Controllers.method==="controller"
        ? panel.navigator.current===selection.control : selection.control.activeFocus)
    readonly property int selectedIndex:hasSelection ? messages.findIndex(n=>same(n,selection.item))-pages.start : -1
    readonly property bool canDismiss:hasSelection && selectedIndex>=0 && selectedIndex<pageSize && !clearSnapshot
    readonly property string primaryLabel:!canDismiss ? "" : selection.action==="message"
        ? I18n.tr(same(expanded,selection.item)?"Close":"Open") : selection.control.text
    function activateSelected() {
        if(canDismiss && selection.control.visible && selection.control.enabled &&
            same(rows.itemAt(selectedIndex)?.message,selection.item))selection.control.click()
    }
    function shortcut(code) {
        if(!consoleMode || clearSnapshot)return false
        if(code===3) {NotifService.dndEnabled=!NotifService.dndEnabled;return true}
        if(code!==2 || !canDismiss)return false
        const row=rows.itemAt(selectedIndex)
        if(!row || !same(row.message,selection.item))return false
        remove(row.message,selectedIndex,false)
        return true
    }
    readonly property var community:panel.immersive ? panel.host?.community || null : null
    readonly property var messages:{
        const desktop=NotifService.gameMessages
        if(!community?.updates?.length)return desktop
        // Preserve desktop object identity and sort once, outside delegates.
        return community.updates.map(item=>({item:item,time:item.date*1000})).concat(
            desktop.map(item=>({item:item,time:NotifService.receivedTime(item)})))
            .sort((a,b)=>b.time-a.time).map(row=>row.item)
    }
    function local(item) {return !!item?.owner && typeof item?.token==="string"}
    function same(a,b) {return a===b || (local(a) && local(b) && a.owner===b.owner && a.token===b.token)}
    readonly property int pageIndex: pages.page
    readonly property int pageSize: pages.perPage
    function readPage() {
        if(!NotifService.readingInGame || !visible || Controllers.locked || clearSnapshot)return
        if(viewport?.moving || viewport && !(viewport.height>0))return
        const shown=[]
        for(let i=0;i<rows.count;i++) {
            const card=rows.itemAt(i),button=card?.messageButton
            if(!card?.message || !button?.visible || button.height<=0)continue
            if(viewport) {
                const y=button.mapToItem(viewport,0,0).y
                const seen=Math.min(y+button.height,viewport.height)-Math.max(y,0)
                if(seen<Math.min(button.height,viewport.height)*.8)continue
            }
            shown.push(card.message)
        }
        NotifService.readGamePage(shown)
        community?.manageUpdates("read",shown.filter(local))
    }
    function scheduleRead() {if(visible && enabled && !clearSnapshot)seen.restart()}
    Timer {id:seen;interval:180;onTriggered:inbox.readPage()}
    Connections {
        target:inbox.viewport
        function onHeightChanged(){inbox.scheduleRead()}
        function onContentYChanged(){inbox.scheduleRead()}
        function onMovementEnded(){inbox.scheduleRead()}
    }
    onClearSnapshotChanged: if(!clearSnapshot)scheduleRead()
    onHeightChanged:scheduleRead()
    onEnabledChanged:if(enabled)scheduleRead()
    Connections {
        target: NotifService
        function onReadingInGameChanged() {inbox.scheduleRead()}
    }
    Component.onCompleted:scheduleRead()
    readonly property bool preview: !Controllers.locked && SettingsPreferences.canPreview()
    readonly property bool alerts: SettingsPreferences.accessibility.gamingAlerts
    readonly property bool small: width<476*unit
    property var expanded: null
    // The five rows are reused as notifications arrive. Keep identity and
    // intent separately so that a focused action follows its notification.
    property var selection: null
    function reveal(control) {
        if(!viewport || !control?.activeFocus || !control.visible || !visible)return
        const y=control.mapToItem(viewport.contentItem,0,0).y
        const maxY=viewport.originY+Math.max(0,viewport.contentHeight-viewport.height)
        const top=y-7, bottom=y+control.height+7-viewport.height
        if(top<viewport.contentY || bottom>viewport.contentY)
            viewport.contentY=Math.min(maxY,Math.max(viewport.originY,top<viewport.contentY?top:bottom))
    }
    function remember(control,item,action) {
        if(control.activeFocus) {
            restoreSerial++
            selection={control:control,item:item,action:action}
            Qt.callLater(()=>inbox.reveal(control))
        }
    }
    property var clearSnapshot: null
    spacing:consoleMode?Math.round(8*unit):12
    function defaultFocus() { return rows.itemAt(0)?.messageButton || alertButton }
    function changePage(delta) {
        if (clearSnapshot) return true
        if (pages.pages<=1) return false
        pages.go(delta)
        restore(0)
        return true
    }
    function confirmClear() {
        if (!clearSnapshot) { clearSnapshot=Array.from(messages);return }
        // A notification arriving during confirmation must not be lost.
        const snapshot=clearSnapshot
        clearSnapshot=null
        community?.manageUpdates("clear",snapshot.filter(local))
        for (const n of snapshot) if (!local(n) && messages.includes(n)) NotifService.dismissNotification(n)
        restore(0)
    }
    function restore(index,action="message",tracked=null) {
        const ticket=++restoreSerial
        Qt.callLater(()=>{
            if(ticket!==inbox.restoreSerial || !inbox.visible || !inbox.enabled ||
                    inbox.clearSnapshot || !NotifService.readingInGame)return
            if(tracked && inbox.selection && inbox.selection!==tracked)return
            const row=rows.itemAt(Math.min(index,rows.count-1))
            const control=row?.[action+"Button"]
            const target=control?.visible ? control : row?.messageButton || alertButton
            if (Controllers.method==="controller" && !inbox.panel.blocked) inbox.panel.navigator.select(target)
            else if (Controllers.method!=="pointer") target.forceActiveFocus()
            if(row && target.activeFocus)inbox.remember(target,row.message,target===control?action:"message")
            else if(!row)inbox.selection=null
        })
    }
    function remove(item,index,later) {
        if (!item || !messages.includes(item)) return
        expanded=null
        selection=null
        if (local(item))community.manageUpdates("clear",[item])
        else if (later) NotifService.remindLater(item,15)
        else NotifService.dismissNotification(item)
        restore(index)
    }
    function back() {
        if (clearSnapshot) { clearSnapshot=null;return true }
        if (!expanded) return false
        const index=messages.findIndex(n=>same(n,expanded))-pages.start
        expanded=null
        restore(Math.max(0,index))
        return true
    }
    onMessagesChanged: {
        const tracked=hasSelection?selection:null
        const anchor=tracked?.item || expanded
        if(anchor && !clearSnapshot) {
            const index=messages.findIndex(n=>same(n,anchor))
            if(index<0) {
                if(same(anchor,expanded))expanded=null
                if(tracked) {
                    selection=null
                    restore(Math.max(0,rows.count-1))
                }
            } else {
                const moved=index<pages.start || index>=pages.start+pages.perPage
                if(moved && (tracked || Controllers.method==="pointer"))pages.page=Math.floor(index/pages.perPage)
                const row=rows.itemAt(index-pages.start)
                if(tracked && (moved || row?.[tracked.action+"Button"]!==tracked.control))
                    restore(index-pages.start,tracked.action,tracked)
            }
        }
        if(expanded && !messages.slice(pages.start,pages.start+pages.perPage).some(n=>same(n,expanded)))expanded=null
        scheduleRead()
        if (!messages.length) clearSnapshot=null
    }
    Timer {running:!!inbox.clearSnapshot;interval:6500;onTriggered:inbox.clearSnapshot=null}
    GridLayout {
        Layout.fillWidth: true
        columns: inbox.small && !inbox.consoleMode ? 1 : 2
        columnSpacing: 10
        visible:!inbox.consoleMode || !inbox.messages.length
        rowSpacing: 8
        GamePanelButton {
            id: alertButton
            onActiveFocusChanged:if(activeFocus)Qt.callLater(()=>inbox.reveal(alertButton))
            objectName:visible?"quickgaming-alerts":""
            panel: inbox.panel
            single: false
            Layout.fillWidth: true
            marked: inbox.alerts
            glyph: inbox.alerts ? "notch/bell" : "notch/bell-off"
            text: inbox.alerts ? I18n.tr("Show sender") : I18n.tr("Silent inbox")
            onClicked: SettingsPreferences.accessibility.gamingAlerts=!inbox.alerts
        }
        GamePanelButton {
            objectName: "quickgaming-dnd"
            panel: inbox.panel
            single: false
            Layout.fillWidth: true
            marked: NotifService.dndEnabled
            glyph: "notch/moon"
            text: I18n.tr("Do Not Disturb")
            onClicked: NotifService.dndEnabled=!NotifService.dndEnabled
        }
    }
    GamePanelText {
        panel: inbox.panel
        visible:!inbox.consoleMode || !inbox.messages.length
        quiet: true
        wrapMode: Text.Wrap
        text: inbox.alerts ? I18n.tr(inbox.community?"In-game alerts hide message text.":"During games, only the app name appears. Message text stays here.") :
            I18n.tr("During games, notifications arrive here without banners or sounds.")
    }
    RowLayout {
        Layout.fillWidth: true
        visible: inbox.messages.length>0 && (!inbox.consoleMode || pages.pages>1)
        GamePanelText {
            panel: inbox.panel
            text: I18n.tr("Recent notifications")
            points: 17
        }
        GamePager {
            id: pages
            panel: inbox.panel
            count: inbox.messages.length
            perPage: !inbox.consoleMode || !inbox.viewport ? 5 : Math.min(5,Math.max(1,Math.floor((inbox.viewport.height/inbox.unit-119)/79)))
            enabled: !inbox.clearSnapshot
            onPageChanged:inbox.scheduleRead()
            onMoved:{inbox.restoreSerial++;inbox.selection=null;inbox.expanded=null;inbox.scheduleRead()}
        }
    }
    Rectangle {
        visible: !inbox.messages.length
        Layout.fillWidth: true
        implicitHeight: 140*inbox.unit
        radius: 20
        color: inbox.panel.fill
        ColumnLayout {
            anchors.centerIn: parent
            width: parent.width-24
            spacing: 14
            GalleryPngIcon {
                Layout.alignment: Qt.AlignHCenter
                size: Math.round(32*inbox.unit)
                foreground: inbox.panel.secondary
                iconName: "bell"
            }
            GamePanelText {
                panel: inbox.panel
                horizontalAlignment: Text.AlignHCenter
                text: I18n.tr("No notifications")
            }
        }
    }
    Repeater {
        id: rows
        model: Math.max(0,Math.min(pages.perPage,inbox.messages.length-pages.start))
        Rectangle {
            id: card
            required property int index
            readonly property var message: inbox.messages[pages.start+index]
            readonly property bool full: !!inbox.expanded && inbox.same(inbox.expanded,message)
            readonly property bool internal:inbox.local(message)
            readonly property string task:internal?inbox.community.action(message):""
            readonly property string sender: internal?"QuickGaming":inbox.preview && message?.appName || I18n.tr("Notification")
            readonly property string heading: !inbox.preview?I18n.tr("New notification"):
                internal?inbox.community.label(message.kind):message?.summary || sender
            readonly property string detail: internal?inbox.community.detailText(message):inbox.preview ? String(message?.body || "").replace(/<br\s*\/?\s*>/gi,"\n").replace(/<[^>]*>/g,"").trim().slice(0,8192) : ""
            readonly property alias messageButton: content
            readonly property alias actionButton: follow
            readonly property alias dismissButton: dismiss
            readonly property date received: new Date(internal ? message.date*1000 : message?NotifService.receivedTime(message):0)
            readonly property bool focused:content.activeFocus || content.hovered
            readonly property string kind:internal && inbox.preview ? message.kind : ""
            readonly property var senderProfile:kind==="message" || kind==="request"
                ? inbox.community.people.find(p=>p.id===message.target)?.profile : null
            readonly property var game:kind==="achievement" || kind==="backup" ?
                inbox.panel.host.running.games.find(g=>g.uid===message.target) ||
                inbox.panel.host.browser?.games.find(g=>g.uid===message.target) : null
            Layout.fillWidth: true
            implicitHeight:column.implicitHeight+(inbox.consoleMode?8*inbox.unit:18)
            radius:inbox.consoleMode?16*inbox.unit:18
            color:content.hovered || card.full || inbox.consoleMode && focused ? Qt.alpha(inbox.panel.ink,.12)
                  : inbox.consoleMode?"transparent":inbox.panel.fill
            border.width:inbox.consoleMode?(focused?(inbox.panel.contrast?3:2):0):1
            border.color:inbox.consoleMode?"#f4f6ff":content.visualFocus?Theme.accent:inbox.panel.edge
            Behavior on color {ColorAnimation{duration:GameMotion.duration(145)}}
            ColumnLayout {
                id: column
                anchors.fill: parent
                anchors.margins:inbox.consoleMode?4*inbox.unit:9
                spacing: 7
                Button {
                    id: content
                    objectName: "quickgaming-message-"+card.index
                    Layout.fillWidth: true
                    readonly property bool customFocus:inbox.consoleMode
                    padding:inbox.consoleMode?5*inbox.unit:7
                    implicitHeight: contentItem.implicitHeight+padding*2
                    background: null
                    hoverEnabled: true
                    Accessible.name: [card.sender,card.heading,card.detail].filter(Boolean).join(" · ")
                    onClicked: inbox.expanded=card.full ? null : card.message
                    onActiveFocusChanged: if (activeFocus) {
                        inbox.remember(content,card.message,"message")
                        inbox.panel.navigator.reveal(content)
                    }
                    contentItem: RowLayout {
                        spacing:16*inbox.unit
                        Loader {
                            active:inbox.consoleMode
                            visible:active
                            Layout.preferredWidth:51*inbox.unit
                            Layout.preferredHeight:Layout.preferredWidth
                            sourceComponent:GameMessageIcon {
                                contact:card.senderProfile || null
                                game:card.game || null
                                kind:card.kind
                                icon:card.kind?inbox.community.icon(card.kind):"bell"
                                sourceName:inbox.preview && !card.internal?card.message?.appIcon || "":""
                                sender:inbox.preview && !card.internal?card.sender:""
                            }
                        }
                        ColumnLayout {
                            Layout.fillWidth:true
                            Layout.minimumWidth:0
                            spacing: 4
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 7
                                visible:!inbox.consoleMode
                                GameSymbol {
                                    iconName: card.internal && inbox.preview ? inbox.community.icon(card.message.kind) : "bell"
                                    size: Math.round(13*inbox.unit)
                                    foreground: inbox.panel.secondary
                                }
                                GamePanelText {panel:inbox.panel;quiet:true;text:card.sender}
                                GamePanelText {
                                    Layout.fillWidth: false
                                    panel: inbox.panel
                                    quiet: true
                                    text: GamePresentation.time(card.received,Date.now()-card.received.valueOf()>86400000 ? "dd/MM ":"")
                                }
                            }
                            GamePanelText {
                                panel: inbox.panel
                                text:inbox.consoleMode && card.internal && inbox.preview && card.message.title ? card.message.title : card.heading
                                points:inbox.consoleMode?19:15
                                wrapMode: Text.Wrap
                                maximumLineCount: card.full ? 5 : 1
                            }
                            GamePanelText {
                                panel: inbox.panel
                                visible: !!text
                                text:inbox.consoleMode ? !inbox.preview ? "" : card.internal ?
                                    [card.message.title?card.heading:"",card.message.detail].filter(Boolean).join("  ·  ") :
                                    card.full ? card.detail : card.heading===card.sender?"":card.sender : card.detail
                                quiet: true
                                points:inbox.consoleMode?15:14
                                maximumLineCount:card.full?48:inbox.consoleMode?1:2
                                wrapMode: Text.Wrap
                            }
                        }
                        GamePanelText {
                            Layout.fillWidth:false
                            Layout.alignment:Qt.AlignTop
                            Layout.topMargin:6*inbox.unit
                            visible:inbox.consoleMode
                            panel:inbox.panel
                            points:14
                            quiet:true
                            text:Date.now()-card.received.valueOf()>86400000 ? I18n.date(card.received,"dd/MM"):GamePresentation.time(card.received)
                        }
                    }
                }
                GridLayout {
                    visible: card.full
                    Layout.fillWidth: true
                    columns: inbox.small ? 1 : 2
                    GamePanelButton {
                        id: follow
                        panel: inbox.panel
                        single: false
                        Layout.fillWidth: true
                        onActiveFocusChanged: inbox.remember(follow,card.message,"action")
                        objectName:"quickgaming-action-"+card.index
                        visible:!card.internal || !!card.task
                        glyph: card.internal?"notch/chevron-down":"notch/clock"
                        turn: card.internal?-90:0
                        text: card.internal?I18n.tr(({chat:"Messages",friend:"Profile",game:"Local data",downloads:"Downloads",gallery:"Captures"})[card.task] || "Open"):I18n.tr("Remind in 15 minutes")
                        onClicked: {
                            if(card.internal)inbox.community.follow(card.message)
                            else inbox.remove(card.message,card.index,true)
                        }
                    }
                    GamePanelButton {
                        id: dismiss
                        panel: inbox.panel
                        onActiveFocusChanged: inbox.remember(dismiss,card.message,"dismiss")
                        objectName: "quickgaming-dismiss-"+card.index
                        single: false
                        Layout.fillWidth: true
                        glyph: "notch/x"
                        text: I18n.tr("Dismiss")
                        onClicked: inbox.remove(card.message,card.index,false)
                    }
                }
            }
        }
    }
    RowLayout {
        Layout.fillWidth:true
        visible:inbox.messages.length>0
        Item {Layout.fillWidth:true;visible:!inbox.consoleMode}
        GamePanelButton {
            objectName:visible?"quickgaming-alerts":""
            panel:inbox.panel
            visible:inbox.consoleMode
            onActiveFocusChanged:if(activeFocus)Qt.callLater(()=>inbox.reveal(this))
            single:false
            flatStyle:true
            marked:inbox.alerts
            glyph:inbox.alerts?"notch/bell":"notch/bell-off"
            Layout.maximumWidth:inbox.width*.45
            text:inbox.alerts?I18n.tr("Show sender"):I18n.tr("Silent inbox")
            onClicked:SettingsPreferences.accessibility.gamingAlerts=!inbox.alerts
        }
        Item {Layout.fillWidth:true;visible:inbox.consoleMode}
        GamePanelButton {
            objectName: "quickgaming-clear"
            visible: inbox.messages.length>0
            panel: inbox.panel
            Layout.alignment: Qt.AlignRight
            Layout.maximumWidth:inbox.consoleMode?inbox.width*.5:inbox.width
            flatStyle:inbox.consoleMode
            single: false
            marked: !!inbox.clearSnapshot
            glyph: "notch/trash-2"
            text: inbox.clearSnapshot ? I18n.tr("Confirm clear all") : I18n.tr("Clear all")
            onActiveFocusChanged:if(activeFocus)Qt.callLater(()=>inbox.reveal(this))
            onClicked: inbox.confirmClear()
        }
    }
}

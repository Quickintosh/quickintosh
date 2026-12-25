pragma Singleton
import qs.rosa.services as Rosa
import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import Quickshell.Io
import Quickshell.Services.Notifications
import qs.services

Singleton {
    id: root

    readonly property var systemApps: ["NetworkManager", "udisks", "udisks2", "systemd", "polkit", "upower", "gnome-power-manager"]

    function isSystemNotif(n) {
        if (!n) return false
        if (n.urgency === NotificationUrgency.Critical) return true
        for (var i = 0; i < root.systemApps.length; i++) {
            if (n.appName === root.systemApps[i]) return true
        }
        return false
    }

    function findDefaultAction(n) {
        if (!n) return null
        var acts = n.actions
        for (var i = 0; i < acts.length; i++) {
            if (acts[i].identifier === "default") return acts[i]
        }
        return null
    }

    function groupByApp(list) {
        var keys   = []
        var groups = {}
        for (var i = list.length - 1; i >= 0; i--) {
            var n   = list[i]
            var key = n.appName || "Unknown"
            if (!groups[key]) { groups[key] = []; keys.push(key) }
            groups[key].push(n)
        }
        var out = []
        for (var j = 0; j < keys.length; j++) {
            out.push({ appName: keys[j], items: groups[keys[j]] })
        }
        return out
    }

    property int  trackedCount:     0
    property var unread:[]
    readonly property int unreadCount:unread.length
    function markRead(){unread=[]}
    function forgetUnread(notification){unread=unread.filter(item=>item!==notification)}
    property var  systemGroupsList: []
    property var  appGroupsList:    []

    readonly property alias systemGroupModel:sysGroups
    readonly property alias appGroupModel:appGroups
    ListModel{id:sysGroups}
    ListModel{id:appGroups}
    function syncGroups(model,groups){
        const names=groups.map(group=>group.appName)
        for(let i=model.count-1;i>=0;i--)if(!names.includes(model.get(i).groupName))model.remove(i)
        for(let i=0;i<names.length;i++){let found=-1;for(let j=i;j<model.count;j++)if(model.get(j).groupName===names[i]){found=j;break}if(found<0)model.insert(i,{groupName:names[i]});else if(found!==i)model.move(found,i,1)}
    }
    function rebuild() {
        var allArr = []
        for (var k = 0; k < _centerModel.count; k++) {
            allArr.push(_centerModel.get(k).notifObj)
        }
        root.trackedCount = allArr.length
        root.gameMessages = allArr.slice().reverse()
        var sys = []
        var app = []
        for (var i = 0; i < allArr.length; i++) {
            if (root.isSystemNotif(allArr[i])) sys.push(allArr[i])
            else app.push(allArr[i])
        }
        root.systemGroupsList = root.groupByApp(sys)
        root.appGroupsList    = root.groupByApp(app)
        root.syncGroups(sysGroups,root.systemGroupsList);root.syncGroups(appGroups,root.appGroupsList)
    }

    // A new arrival leads its group and its group leads the list, as rebuild() orders them.
    // Reading the whole history back for each arrival made a burst quadratic.
    function addToGroups(notification) {
        const system=root.isSystemNotif(notification)
        const groups=system ? root.systemGroupsList:root.appGroupsList
        const name=notification.appName || "Unknown"
        const group=groups.find(item=>item.appName===name)
        const next=[{ appName: name, items: [notification].concat(group ? group.items:[]) }].concat(groups.filter(item=>item!==group))
        root.trackedCount=_centerModel.count
        root.gameMessages=[notification].concat(root.gameMessages)
        if(system)root.systemGroupsList=next
        else root.appGroupsList=next
        root.syncGroups(system ? sysGroups:appGroups,next)
    }

    // gameMessages is the center newest first, so it finds a row without reading the model.
    function centerRow(notifObj) {
        const index=root.gameMessages.indexOf(notifObj)
        return index<0 ? -1 : _centerModel.count-1-index
    }

    function removeFromCenter(notifObj) {
        root.forgetUnread(notifObj)
        const row = root.centerRow(notifObj)
        if (row < 0) return
        _centerModel.remove(row)
        root.rebuild()
    }

    // Months of messages are not history any more, and each one takes memory and time to list. The oldest
    // leave in one go, and unread ones only when there are far more of them. What is critical or still on
    // the screen stays, and nothing leaves while someone reads.
    property int historyLimit: 500
    property int unreadLimit: 2000
    property int historySlack: 50
    function trimHistory() {
        if (root.centerOpened || root.readingInGame) return
        const readOver = _centerModel.count - root.unread.length - root.historyLimit
        const unreadOver = root.unread.length - root.unreadLimit
        if (Math.max(readOver, unreadOver) <= root.historySlack) return
        const waiting = new Set(root.unread), shown = new Set()
        for (let i = 0; i < _popupModel.count; i++) shown.add(_popupModel.get(i).notifObj)
        const oldest = root.gameMessages.filter(item => item.urgency !== NotificationUrgency.Critical && !shown.has(item)).reverse()
        const leaving = oldest.filter(item => !waiting.has(item)).slice(0, Math.max(0, readOver))
            .concat(oldest.filter(item => waiting.has(item)).slice(0, Math.max(0, unreadOver)))
        if (!leaving.length) return
        // The sender learns that it expired, not that someone dismissed it.
        root.removeItems(leaving.reverse(), item => item.expire ? item.expire() : item.dismiss())
    }

    function dismissAll() {
        root.dismissItems(root.gameMessages)
    }

    function dismissGroup(items) {
        if (items) root.dismissItems(items)
    }

    function dismissItems(items) {
        root.removeItems(items, item => item.dismiss())
    }

    // Everything leaves the models before the senders are told, and the groups are rebuilt once.
    function removeItems(items, close) {
        const leaving = items.slice()
        const rows = leaving.map(root.centerRow).filter(row => row >= 0).sort((a, b) => b - a)
        root.unread = root.unread.filter(item => !leaving.includes(item))
        for (const row of rows) _centerModel.remove(row)
        if (rows.length) root.rebuild()
        for (let i = _popupModel.count - 1; i >= 0; i--)
            if (leaving.includes(_popupModel.get(i).notifObj)) _popupModel.remove(i)
        for (let i = leaving.length - 1; i >= 0; i--) close(leaving[i])
    }

    readonly property alias popupModel: _popupModel
    property int  dismissGen:   0
    property bool centerOpened: false
    property bool readingInGame: false
    property var gameMessages: []
    signal gamingAlert(string sender)
    function readGamePage(items) {
        if (!readingInGame || !unread.length) return
        const remaining=unread.filter(n=>!items.includes(n))
        if (remaining.length!==unread.length) unread=remaining
    }
    Connections {
        target: GameMode
        function onQuickGamingChanged() {
            if (GameMode.quickGaming) {
                _popupModel.clear()
                root.stopGroupTimer()
                NotificationAudio.stop()
            }
        }
    }

    onDndEnabledChanged: {
        if(root.dndEnabled){NotificationAudio.stop();root.dismissGen++}
        NotchState.focusActive = root.dndEnabled
        if (ShellConfig.ready) ShellConfig.options.session.focus = root.dndEnabled
    }

    function _restoreFocus() {
        if (ShellConfig.ready) root.dndEnabled = ShellConfig.options.session.focus
    }

    Component.onCompleted: root._restoreFocus()

    Connections {
        target: ShellConfig
        function onReadyChanged() { root._restoreFocus() }
    }

    onReadingInGameChanged: root.trimHistory()
    onCenterOpenedChanged: {
        root.trimHistory()
        if (root.centerOpened) {
            root.markRead()
            _groupTimer.stop()
            root.dismissGen = root.dismissGen + 1
        }
    }
    property bool dndEnabled:   false
    Connections{target:ShellConfig.options.session;function onFocusChanged(){root.dndEnabled=ShellConfig.options.session.focus}}

    // More banners than can reach the screen. The presenter knows its height.
    property int popupLimit:32
    property int nextPopupToken:0
    property var finishedPopupTokens:[]
    function finishPopup(token){root.finishedPopupTokens=root.finishedPopupTokens.concat([token]);Qt.callLater(root.flushFinishedPopups)}
    function flushFinishedPopups(){
        const tokens=root.finishedPopupTokens;root.finishedPopupTokens=[]
        for(let i=_popupModel.count-1;i>=0;i--)if(tokens.includes(_popupModel.get(i).popupToken))_popupModel.remove(i)
    }
    function dismissNotification(notification) {
        if (!notification) return
        root.removeFromCenter(notification)
        root.removePopup(notification, true)
        notification.dismiss()
    }

    property var applicationWindows: ToplevelManager.toplevels.values
    property var applicationLookup: function(id) {
        const direct = DesktopEntries.heuristicLookup(id)
        if (direct) return direct
        const name = String(id || '').toLowerCase().replace(/\.desktop$/, '')
        return DesktopEntries.applications.values.find(entry => String(entry.name || '').toLowerCase() === name) || null
    }
    signal notificationActivated()

    function senderIdentities(notification) {
        if (!notification) return []
        const hints = notification.hints || {}
        return [notification.desktopEntry, hints['desktop-entry'], notification.appName, notification.appIcon]
            .filter(value => value && !String(value).includes('/'))
            .map(value => String(value))
    }

    function notificationTarget(notification) {
        const identities = root.senderIdentities(notification)
        let entry = null
        for (const identity of identities) {
            entry = root.applicationLookup(identity)
            if (entry) break
        }
        if (entry && entry.id) identities.unshift(entry.id)
        if (entry && entry.startupClass) identities.unshift(entry.startupClass)
        const normalize = value => String(value || '').toLowerCase().replace(/\.desktop$/, '')
        const names = identities.map(normalize)
        let selectedWindow = null
        for (const window of root.applicationWindows) {
            if (!names.includes(normalize(window.appId))) continue
            selectedWindow = window
            if (window.activated) break
        }
        return { window: selectedWindow, entry: entry }
    }

    Component {
        id: workspaceNavigation
        Process {
            property string windowAddress: ''
            property var senderWindow: null
            property var pendingAction: null
            command: ['@@python@@/bin/python3', Quickshell.shellPath('tahoedock/window_navigation.py'), windowAddress]
            onExited: function(code, status) {
                if (code !== 0 && senderWindow) {
                    console.warn('Notification workspace navigation failed', windowAddress)
                    senderWindow.minimized = false
                    senderWindow.activate()
                }
                if (pendingAction) pendingAction.invoke()
                destroy()
            }
        }
    }

    function showNotificationTarget(target, launch, action) {
        if (target.window) {
            const nativeWindow = Hyprland.toplevels.values.find(item => item.wayland === target.window)
            if (nativeWindow) {
                const navigation = workspaceNavigation.createObject(root, {
                    windowAddress: nativeWindow.address,
                    senderWindow: target.window,
                    pendingAction: action || null
                })
                navigation.running = true
                return
            }
            target.window.minimized = false
            target.window.activate()
            if (action) action.invoke()
        } else if (action) action.invoke()
        else if (launch && target.entry) target.entry.execute()
    }

    function openNotificationApp(notification) {
        const target = root.notificationTarget(notification)
        if (!target.window && !target.entry) return false
        root.notificationActivated()
        root.showNotificationTarget(target, true)
        return true
    }

    function activateNotification(notification, requestedAction) {
        if (!notification) return false
        // An action may close/destroy the native notification synchronously.
        // Resolve its sender first, and never read the notification afterward.
        const target = root.notificationTarget(notification)
        const action = requestedAction || root.findDefaultAction(notification)
        if (!action && !target.window && !target.entry) return false
        root.notificationActivated()
        // Navigate first so the sender cannot bypass the superworkspace animation.
        root.showNotificationTarget(target, !action, action)
        return true
    }

    Component {
        id: historyEntry
        QtObject {
            id: entry
            property int id: 0
            property string desktopEntry: ''
            property string appName: ''
            property string appIcon: ''
            property string summary: ''
            property string body: ''
            property string image: ''
            property int urgency: 1
            property var actions: []
            property bool hasInlineReply: false
            property bool tracked: true
            function dismiss() {
                if (!tracked) return
                tracked = false
                root.removeFromCenter(entry)
                entry.destroy()
            }
        }
    }

    function archiveClosed(notification) {
        const row = root.centerRow(notification)
        if (row < 0) return
        const archived = historyEntry.createObject(root, {
            id: Number(notification.id || 0),
            desktopEntry: String(notification.desktopEntry || (notification.hints || {})['desktop-entry'] || ''),
            appName: String(notification.appName || ''),
            appIcon: String(notification.appIcon || ''),
            summary: String(notification.summary || ''),
            body: String(notification.body || ''),
            image: String(notification.image || ''),
            urgency: notification.urgency
        })
        const replace = list => list.map(item => item === notification ? archived : item)
        const inGroups = groups => groups.map(group => group.items.includes(notification) ? { appName: group.appName, items: replace(group.items) } : group)
        _centerModel.setProperty(row, 'notifObj', archived)
        root.unread = replace(root.unread)
        root.gameMessages = replace(root.gameMessages)
        root.systemGroupsList = inGroups(root.systemGroupsList)
        root.appGroupsList = inGroups(root.appGroupsList)
    }

    function receivedTime(notification){
        if(!notification)return Date.now()
        const row=root.centerRow(notification)
        return row<0 ? Date.now():Number(_centerModel.get(row).receivedAt) || Date.now()
    }
    function pushPopup(notification) {
        if(notification.closed)notification.closed.connect(function(){
            root.archiveClosed(notification)
            root.removePopup(notification,true)
        })
        const prefs=SettingsPreferences,rule=prefs.appRule(notification.appName || '')
        if(!prefs.notifications.appNames.includes(notification.appName) && notification.appName)
            prefs.notifications.appNames=prefs.notifications.appNames.concat([notification.appName]).slice(-100)
        if(!ShellConfig.options.notifications.enable || rule.allowed===false){notification.dismiss();return}
        if(!GameMode.quickGaming && !root.dndEnabled && Number(rule.mutedUntil || 0)<=Date.now())NotificationAudio.play(false,notification,rule)
        const critical=notification.urgency===NotificationUrgency.Critical && prefs.focus.allowCritical
        const present=Number(rule.mutedUntil || 0)<=Date.now() && (!root.dndEnabled || FocusState.permits(notification)) && prefs.notifications.banners && rule.banners!==false

        if(!GameMode.quickGaming && !root.dndEnabled)Rosa.VoiceCalls.receiveNotification(notification)
        if(!root.centerOpened)root.unread=root.unread.concat([notification])
        _centerModel.append({ notifObj: notification, receivedAt: Date.now() })
        root.addToGroups(notification)
        root.trimHistory()
        if(GameMode.quickGaming) {
            if (present && !root.dndEnabled && !prefs.locked && !root.readingInGame && prefs.accessibility.gamingAlerts)
                root.gamingAlert(prefs.canPreview() ? String(notification.appName || "").slice(0,120) : "")
            return
        }
        const destination=rule.placement || prefs.notifications.placement
        const island=destination!=='corner' && ShellConfig.options.topbar.islandProvider==='rosa' && ShellConfig.options.topbar.notchVisible && Rosa.IslandConfig.s('enabled') && Rosa.IslandConfig.on('notif')
        if(island){if(present && !prefs.locked && !root.centerOpened)Rosa.LickNotifications.receive(notification);return}



        if (!root.centerOpened && present && !prefs.locked) {
            _popupModel.insert(0,{ notifObj: notification,popupToken:++root.nextPopupToken })
            // The oldest banners of a burst never reach the screen; Notification Center keeps them.
            if(_popupModel.count>root.popupLimit)_popupModel.remove(root.popupLimit,_popupModel.count-root.popupLimit)
        }
    }

    function stopGroupTimer() {
        _groupTimer.stop()
    }

    function restartGroupTimer() {
        _groupTimer.stop()
        _groupTimer.start()
    }

    signal popupRemovalRequested(var notification)
    function removePopup(notifObj,immediate) {
        if(!immediate){root.popupRemovalRequested(notifObj);return}
        for (var i = 0; i < _popupModel.count; i++) {
            if (_popupModel.get(i).notifObj === notifObj) {
                _popupModel.remove(i)
                return
            }
        }
    }

    function remindLater(notification, minutes) {
        if (!notification) return
        root.removeFromCenter(notification)
        root.removePopup(notification)

        var t = _remindTimerComponent.createObject(root, {
            "notifObj": notification,
            "interval": Math.max(1, minutes) * 60000
        })
        t.start()
    }

    Component {
        id: _remindTimerComponent
        Timer {
            property var notifObj: null
            repeat: false
            onTriggered: {
                root.pushPopup(notifObj)
                destroy()
            }
        }
    }

    function openAppOptions(notification) { return root.openNotificationApp(notification) }

    // Called by the notification server in shell.qml.
    function receive(notification) {
        notification.tracked = true
        root.pushPopup(notification)
    }

    ListModel {
        id: _centerModel
        dynamicRoles: true
    }

    ListModel {
        id: _popupModel
    }

    Timer {
        id: _groupTimer
        interval: SettingsPreferences.notifications.duration
        running: false
        repeat: false
        triggeredOnStart: false
        onTriggered: {
            root.dismissGen = root.dismissGen + 1
        }
    }
}

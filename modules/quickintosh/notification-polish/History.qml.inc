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
            command: ['@NAVPYTHON@', Quickshell.shellPath('tahoedock/window_navigation.py'), windowAddress]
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
        for (let i = 0; i < _centerModel.count; i++) {
            if (_centerModel.get(i).notifObj !== notification) continue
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
            _centerModel.setProperty(i, 'notifObj', archived)
            root.unread = root.unread.map(item => item === notification ? archived : item)
            root.rebuild()
            return
        }
    }

    function dismissNotification(notification) {
        if (!notification) return
        root.removeFromCenter(notification)
        root.removePopup(notification, true)
        notification.dismiss()
    }

    property var applicationWindows: ToplevelManager.toplevels.values
    property var applicationLookup: function(id) { return DesktopEntries.heuristicLookup(id) }
    signal notificationActivated()

    function senderIdentities(notification) {
        if (!notification) return []
        const hints = notification.hints || {}
        return [notification.desktopEntry, hints['desktop-entry'], notification.appName, notification.appIcon]
            .filter(value => value && !String(value).includes('/'))
            .map(value => String(value))
    }

    function openNotificationApp(notification) {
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
        for (const window of root.applicationWindows) {
            if (names.includes(normalize(window.appId))) {
                root.notificationActivated()
                window.activate()
                return true
            }
        }
        if (!entry) return false
        root.notificationActivated()
        entry.execute()
        return true
    }

    function activateNotification(notification) {
        if (!notification) return false
        const action = root.findDefaultAction(notification)
        if (action) {
            root.notificationActivated()
            action.invoke()
            return true
        }
        return root.openNotificationApp(notification)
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

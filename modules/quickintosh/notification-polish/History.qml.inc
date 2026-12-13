    function dismissNotification(notification) {
        if (!notification) return
        root.removeFromCenter(notification)
        root.removePopup(notification, true)
        notification.dismiss()
    }

    Component {
        id: historyEntry
        QtObject {
            id: entry
            property int id: 0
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

import QtQuick
import Quickshell
import Quickshell.Io
import qs.services

Item {
    id: monitor
    readonly property bool enabledChecks: SettingsPreferences.ready && SettingsPreferences.software.automatic
    readonly property bool connected: NetworkManager.ethernetConnected || !!NetworkManager.active
    function check() {
        if (enabledChecks && !query.running) query.running = true
    }
    onConnectedChanged: if (connected) reconnect.restart()
    Timer { id: reconnect; interval: 5000; onTriggered: monitor.check() }
    Timer {
        running: monitor.enabledChecks
        interval: 900000
        repeat: true
        triggeredOnStart: true
        onTriggered: monitor.check()
    }
    Process {
        id: query
        command: ['/opt/quickintosh/bin/quickintosh-update', 'check']
        stdout: StdioCollector {
            onStreamFinished: {
                if (!monitor.enabledChecks || !text.trim()) return
                const update = JSON.parse(text)
                if (!update.available) return
                const prefs = SettingsPreferences.software
                if (prefs.download && !download.running) download.running = true
                if (!prefs.notifications || prefs.notified === update.version || notice.running) return
                message.version = update.version
                notice.running = true
            }
        }
    }
    Process {
        id: download
        command: ['/opt/quickintosh/bin/quickintosh-update', 'download']
    }
    UpdateNotice {
        id: message
        onDelivered: release => SettingsPreferences.software.notified = release
        onOpenRequested: SettingsLauncher.open('updates')
    }
    Process {
        id: notice
        command: message.command
        // Remember the version only after the notification service assigns an ID.
        stdout: SplitParser { onRead: line => message.readLine(line) }
    }
}

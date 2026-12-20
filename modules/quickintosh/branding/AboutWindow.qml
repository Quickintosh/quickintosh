import QtQuick
import Quickshell
import Quickshell.Io
import qs.components
import qs.services

Scope {
    id: root
    property bool opened: false
    signal closeRequested()
    readonly property int winWidth: 315
    readonly property int winHeight: 523

    Loader {
        active: root.opened
        sourceComponent: FloatingWindow {
            id: window
            title: qsTr('About Quickintosh')
            visible: root.opened
            implicitWidth: root.winWidth
            implicitHeight: root.winHeight
            minimumSize: Qt.size(root.winWidth, root.winHeight)
            maximumSize: minimumSize
            color: 'transparent'
            onClosed: root.closeRequested()

            AboutCard {
                hostWindow: window
                anchors.fill: parent
                logo: Quickshell.shellDir + '/assets/branding/computer.png'
                modelName: device.fields[0] || 'Quickintosh'
                subtitle: device.fields[1] || 'Linux'
                facts: [{label:qsTr('Processor'),value:cpu.result},
                        {label:qsTr('Memory'),value:ram.result},
                        {label:qsTr('Serial number'),value:device.fields[2]},
                        {label:qsTr('System'),value:device.fields[3] || 'Linux'}]
                onMoveRequested: window.startSystemMove()
                onCloseRequested: root.closeRequested()
                onMoreRequested: {SettingsLauncher.open('about');root.closeRequested()}
            }
            Process {
                id: cpu
                property string result: ''
                command: ['sh','-c',"awk -F ': ' '/model name/{print $2;exit}' /proc/cpuinfo"]
                running: true
                stdout: StdioCollector {onStreamFinished: cpu.result = text.trim()}
            }
            Process {
                id: device
                property var fields: []
                command: ['sh','-c',"(cat /sys/class/dmi/id/product_name 2>/dev/null || hostname); uname -m; (cat /sys/class/dmi/id/product_serial 2>/dev/null || echo); . /etc/os-release; echo \"$PRETTY_NAME\""]
                running: true
                stdout: StdioCollector {onStreamFinished: device.fields = text.trim().split('\n').map(v => /^(default string|unknown|system product name|to be filled by o.e.m.)$/i.test(v) ? '' : v)}
            }
            Process {
                id: ram
                property string result: ''
                command: ['sh','-c',"LC_ALL=C free -h | awk '/^Mem:/{print $2}'"]
                running: true
                stdout: StdioCollector {onStreamFinished: ram.result = text.trim()}
            }
        }
    }
}

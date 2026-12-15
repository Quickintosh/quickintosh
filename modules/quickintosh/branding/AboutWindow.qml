import QtQuick
import Quickshell
import Quickshell.Io
import qs.components
import qs.services

Scope {
    id: root
    property bool opened: false
    signal closeRequested()
    readonly property int winWidth: 340
    readonly property int winHeight: 420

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
                logo: Quickshell.shellDir + '/assets/branding/quickintosh.png'
                facts: [{label:qsTr('Processor'),value:cpu.result},
                        {label:qsTr('Graphics'),value:gpu.result},
                        {label:qsTr('Memory'),value:ram.result},
                        {label:qsTr('Kernel'),value:kernel.result}]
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
                id: gpu
                property string result: ''
                command: ['sh','-c',"lspci 2>/dev/null | grep -i 'vga\\|3d\\|display' | head -1 | sed 's/.*: //' | sed 's/ (rev [0-9a-f]*//' "]
                running: true
                stdout: StdioCollector {onStreamFinished: gpu.result = text.trim()}
            }
            Process {
                id: ram
                property string result: ''
                command: ['sh','-c',"free -h | awk '/^Mem:/{print $2}'"]
                running: true
                stdout: StdioCollector {onStreamFinished: ram.result = text.trim()}
            }
            Process {
                id: kernel
                property string result: ''
                command: ['uname','-r']
                running: true
                stdout: StdioCollector {onStreamFinished: kernel.result = text.trim()}
            }
        }
    }
}

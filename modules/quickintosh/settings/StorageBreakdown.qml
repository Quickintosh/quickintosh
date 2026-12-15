pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import qs.services

SettingsCard {
    id: root
    required property var disk
    readonly property var segments: {
        const palette = ['#ee5955','#ff9f0a','#edbb27','#35b969','#36b8c6','#4682eb','#a376de','#dc6c99']
        const total = Number(disk.total || 0)
        if (!total) return []
        const used = Math.min(total,Math.max(0,Number(disk.used || 0)))
        const free = Math.min(total-used,Math.max(0,Number(disk.free || 0)))
        let remaining = used
        const parts = []
        for (const folder of disk.folders || []) {
            const size = Math.min(remaining,Math.max(0,Number(folder.size || 0)))
            if (!size) continue
            parts.push({label: I18n.tr(folder.name), bytes: size, tint: palette[parts.length % palette.length]})
            remaining -= size
        }
        if (remaining) parts.push({label: parts.length ? I18n.tr('Other used space') : I18n.tr('Used'), bytes: remaining, tint: '#878992'})
        if (total-used-free>0) parts.push({label: I18n.tr('Reserved'),bytes: total-used-free,tint:'#77718f'})
        parts.push({label:I18n.tr('Available'),bytes:free,tint: Theme.isLight ? '#dadade':'#535357'})
        return parts
    }
    ColumnLayout {
        Layout.fillWidth: true
        Layout.topMargin: 8
        Layout.bottomMargin: 8
        spacing: 12
        Text {
            text: root.disk.total ? SettingsState.bytes(root.disk.used)+' / '+SettingsState.bytes(root.disk.total) : I18n.tr('Storage')
            color: Theme.textPrimary
            font.family: 'SF Pro Display'
            font.weight: Font.DemiBold
            font.pixelSize: 18
        }
        Row {
            id: bar
            Layout.fillWidth: true
            Layout.preferredHeight: 22
            clip: true
            Repeater {
                model: root.segments
                Rectangle {
                    required property var modelData
                    width: bar.width*modelData.bytes/Math.max(1,root.disk.total || 0)
                    height: bar.height
                    color: modelData.tint
                }
            }
        }
        Flow {
            id: legend
            Layout.fillWidth: true
            spacing: 12
            Repeater {
                model: root.segments
                Row {
                    required property var modelData
                    spacing: 5
                    Rectangle { anchors.verticalCenter: parent.verticalCenter; width: 9; height: 9; radius: 5; color: parent.modelData.tint }
                    Text {
                        text: parent.modelData.label+'  '+SettingsState.bytes(parent.modelData.bytes)
                        color: Theme.textPrimary
                        font.family: 'SF Pro Text'
                        font.pixelSize: 12
                    }
                }
            }
        }
    }
}

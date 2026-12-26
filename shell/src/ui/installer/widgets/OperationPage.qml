import QtQuick
import qs.services
import qs.components
import qs.ui.settings.widgets

ContentPage {
    id: page
    required property string operation
    property alias rows: actions.content
    property alias outputHeight: output.viewHeight
    property bool showNotice: false
    readonly property bool selected: operation === InstallerState.runKind
    readonly property bool inProgress: selected && InstallerState.busy

    ContentSection { id: actions }
    BarProgress { running: page.inProgress }
    CFText {
        text: InstallerState.notice
        visible: page.showNotice && page.selected && text.length > 0
        gray: true
        font.pixelSize: 12
    }
    LogView { id: output }
}

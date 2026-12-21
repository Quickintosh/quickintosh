pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import qs.services

RowLayout {
    id: root
    required property var panel
    required property int count
    property int perPage: 6
    property int page: 0
    readonly property int pages: Math.ceil(count / perPage)
    readonly property int start: page * perPage
    readonly property bool showShoulders: Controllers.method==="controller" &&
        !panel.blocked && !!(Controllers.driver || Controllers.pad)
    signal moved()
    visible: pages > 1
    onPagesChanged: page = Math.max(0, Math.min(page,pages - 1))
    function go(delta) {
        if(pages<2)return
        page = (page + delta + pages) % pages
        moved()
    }
    component Step: GamePanelButton {
        id:step
        required property int direction
        panel:root.panel
        text:I18n.tr(direction<0?"Previous page":"Next page")
        readonly property bool showHint:root.showShoulders && !!hint.symbol
        glyph:showHint?"":"notch/chevron-down"
        turn:direction<0?90:-90
        flatStyle:showHint
        Layout.preferredWidth:Math.max(size,showHint ? hint.implicitWidth+6 : 0)
        onClicked:root.go(direction)
        ControllerPrompt {
            id:hint
            visible:step.showHint
            anchors.centerIn:parent
            action:step.direction<0 ? 9 : 10
            caption:""
            factor:root.panel.factor*.91
            foreground:root.panel.ink
            Accessible.ignored:true
        }
    }
    Step {direction:-1}
    GamePanelText {
        panel: root.panel
        Layout.fillWidth: false
        quiet: true
        text: (root.page + 1) + " / " + root.pages
    }
    Step {direction:1}
}

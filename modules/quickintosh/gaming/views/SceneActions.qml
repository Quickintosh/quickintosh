pragma ComponentBehavior: Bound
import QtQuick

Row {
    id: line
    required property var ui
    required property var items
    property int selected:ui.actionIndex
    property bool mini:false
    spacing:16
    Repeater {
        model:line.items
        ConsoleAction {
            id:item
            required property var modelData
            required property int index
            title:modelData[0];icon:modelData[1] || ""
            primary:index===line.selected
            ring:primary
            mini:line.mini
            Accessible.focused:primary
            Accessible.onPressAction:line.ui.command("choice",index)
            TapHandler {onTapped:line.ui.command("choice",item.index)}
        }
    }
}

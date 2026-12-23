import QtQuick

// What WidgetContent hands to every widget. ControllerBatteries declares its own share.
Item {
    property var widgetData: null
    property var look: null
    property string size: "s"
    property string variant: ""
    property bool desktopWidget: false
    property bool interactionPaused: false
    property bool isSnapshot: false
    property bool fullBleed: false
}

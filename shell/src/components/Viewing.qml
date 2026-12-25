import QtQuick

// Says that something shows the state of a service, for as long as this exists. The service counts
// its `viewers`, and asks for news that no event brings only while there are any.
QtObject {
    required property var of
    Component.onCompleted: of.viewers++
    Component.onDestruction: of.viewers--
}

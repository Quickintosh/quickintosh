import QtQuick
import QtTest
import "../modules/quickintosh/dock"

Item {
    width: 400
    height: 400
    Item {
        id: plate
        width: 300
        height: 90
        y: 200
        DockResizeArea {
            id: handle
            iconSize: 52
            windowTop: 500
        }
        MouseArea {
            id: tile
            anchors.centerIn: parent
            width: 60
            height: 60
            acceptedButtons: Qt.LeftButton | Qt.RightButton
        }
    }
    SignalSpy { id: saves; target: handle; signalName: "committed" }
    SignalSpy { id: clicks; target: tile; signalName: "clicked" }
    TestCase {
        name: "DockResize"
        when: windowShown
        function init() {
            handle.windowTop = 500
            plate.y = 200
            saves.clear()
            clicks.clear()
        }
        function test_dragOverIcon() {
            mousePress(plate, 150, 45, Qt.MiddleButton)
            verify(handle.resizing)
            mouseMove(plate, 150, 25, 10, Qt.MiddleButton)
            compare(handle.previewSize, 57)
            handle.windowTop -= 35
            plate.y += 15
            mouseMove(plate, 155, 45, 10, Qt.MiddleButton)
            compare(handle.previewSize, 57)
            compare(saves.count, 0)
            mouseRelease(plate, 155, 45, Qt.MiddleButton)
            verify(!handle.resizing)
            compare(saves.count, 1)
            compare(saves.signalArguments[0][0], 57)
            compare(clicks.count, 0)
        }
        function test_fineControl() {
            mousePress(plate, 150, 45, Qt.MiddleButton)
            for (const delta of [4, 8, 20, 0, -4, -8, -20]) {
                mouseMove(plate, 150, 45 - delta, 10, Qt.MiddleButton)
                compare(handle.previewSize, 52 + delta / 4)
            }
            mouseRelease(plate, 150, 65, Qt.MiddleButton)
            compare(saves.signalArguments[0][0], 47)
        }
        function test_limitsAndGrabOutside() {
            mousePress(plate, 10, 45, Qt.MiddleButton)
            mouseMove(plate, 10, -100, 10, Qt.MiddleButton)
            compare(handle.previewSize, 84)
            mouseMove(plate, 10, 130, 10, Qt.MiddleButton)
            compare(handle.previewSize, 32)
            mouseRelease(plate, 10, 130, Qt.MiddleButton)
            compare(saves.signalArguments[0][0], 32)
        }
        function test_otherButtonsAndJitter() {
            mouseClick(tile, 30, 30, Qt.LeftButton)
            mouseClick(tile, 30, 30, Qt.RightButton)
            compare(clicks.count, 2)
            mousePress(plate, 150, 45, Qt.MiddleButton)
            mouseMove(plate, 200, 48, 10, Qt.MiddleButton)
            mouseRelease(plate, 200, 48, Qt.MiddleButton)
            compare(saves.count, 0)
        }
    }
}

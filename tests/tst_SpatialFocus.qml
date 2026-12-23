import QtQuick
import QtTest
import QtQuick.Controls.Basic
import "fixtures/controllers" // Links: beside the rest of the shell a component also loads its neighbours.

Item {
    id: root
    width: 600
    height: 400
    Component {
        id: navigation
        SpatialFocus { width: 1; height: 1; scope: panel }
    }
    Item {
        id: panel
        width: 480
        height: 320
        Item {
            id: widget
            x: 340; y: 20; width: 120; height: 96
            property int opened: 0
            function padContext() { opened++ }
            Button { id: child; width: 120; height: 40; text: qsTr("Widget") }
        }
        Button { id: first; width: 96; height: 40; text: qsTr("First") }
        Button { x: 107; width: 55; height: 40; enabled: false; text: qsTr("Skip") }
        Button { id: second; x: 180; width: 96; height: 40; text: qsTr("Second"); checkable: true }
        Button { x: 180; y: 52; width: 96; height: 40; visible: false; text: qsTr("Hidden") }
        Slider { id: slider; x: 180; y: 115; width: 120; height: 40; from: 0; to: 100; stepSize: 5 }
        TextField { id: field; x: 180; y: 168; width: 120; height: 40 }
    }
    Item {
        id: modal
        width: 200
        height: 70
        Button { id: dismiss; text: qsTr("Dismiss"); width: 96; height: 40 }
    }
    SignalSpy { id: edits; signalName: "textRequested" }
    TestCase {
        name: "SpatialFocus"
        when: windowShown
        function test_widgetMenu() {
            const nav=createTemporaryObject(navigation,root)
            verify(nav.targets().includes(child))
            verify(!nav.targets().includes(widget))
            nav.select(child)
            nav.navigate(2)
            compare(widget.opened,1)
            child.visible=false
            verify(nav.targets().includes(widget))
            nav.select(widget)
            nav.navigate(0)
            compare(widget.opened,2)
            child.visible=true
        }
        function test_horizontal() {
            const nav=createTemporaryObject(navigation,root)
            verify(!!nav,"Component exists")
            nav.select(first)
            nav.navigate(14)
            compare(nav.current,second)
            nav.navigate(0)
            compare(second.checked,true)
        }
        function test_slider() {
            const nav=createTemporaryObject(navigation,root)
            verify(!!nav,"Component exists")
            nav.select(second)
            nav.navigate(12)
            compare(nav.current,slider)
            nav.navigate(14)
            compare(slider.value,5)
        }
        function test_modalRestore() {
            const nav=createTemporaryObject(navigation,root)
            verify(!!nav,"Component exists")
            nav.select(second)
            nav.push(modal)
            compare(nav.current,dismiss)
            nav.navigate(1)
            compare(nav.current,second)
        }
        function test_text() {
            const nav=createTemporaryObject(navigation,root)
            verify(!!nav,"Component exists")
            edits.clear()
            edits.target=nav
            nav.select(field)
            nav.navigate(0)
            tryCompare(edits,"count",1)
            compare(edits.signalArguments[0][0],field)
        }
    }
}

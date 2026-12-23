import QtQuick
import QtTest
import "fixtures/controllers" // Links: beside the rest of the shell a component also loads its neighbours.

Item {
    id: root
    width: 320
    height: 180

    Component {
        id: clockComponent
        ControllerTimer {}
    }
    SignalSpy { id: dueSpy; signalName: "due" }
    TestCase {
        name: "ControllerTimer"
        when: windowShown

        function test_earlyFrame() {
            const clock = createTemporaryObject(clockComponent, root)
            verify(!!clock, "Component exists")
            dueSpy.target = clock
            dueSpy.clear()
            clock.schedule(380)
            const deadline = clock.deadline
            clock.check(deadline - 221)
            compare(clock.deadline, deadline)
            compare(dueSpy.count, 0)
            clock.check(deadline)
            clock.check(deadline + 800)
            compare(dueSpy.count, 1)
            compare(clock.deadline, 0)
        }

        function test_releaseBeforeHold() {
            const clock = createTemporaryObject(clockComponent, root)
            verify(!!clock, "Component exists")
            dueSpy.target = clock
            dueSpy.clear()
            clock.schedule(850)
            const deadline = clock.deadline
            clock.cancel()
            clock.check(deadline)
            compare(dueSpy.count, 0)
            compare(clock.deadline, 0)
        }

        function test_rearm() {
            const clock = createTemporaryObject(clockComponent, root)
            verify(!!clock, "Component exists")
            dueSpy.target = clock
            dueSpy.clear()
            clock.schedule(40)
            const first = clock.deadline
            clock.schedule(380)
            clock.check(first)
            compare(dueSpy.count, 0)
            tryCompare(dueSpy, "count", 1)
            compare(clock.deadline, 0)
            clock.schedule(40)
            tryCompare(dueSpy, "count", 2)
        }

        function test_clockCorrection() {
            const clock = createTemporaryObject(clockComponent, root)
            verify(!!clock, "Component exists")
            dueSpy.target = clock
            dueSpy.clear()
            clock.schedule(850)
            clock.check(clock.deadline - 2000)
            compare(clock.deadline, 0)
            compare(dueSpy.count, 0)
        }
    }
}

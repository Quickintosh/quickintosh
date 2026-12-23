import QtQuick
import QtTest
import "fixtures/controllers" // Links: beside the rest of the shell a component also loads its neighbours.

TestCase {
    name: "ControllerTravel"
    readonly property var limits:({center:[.04,.02,.1,-.1,.03,.01],reach:[1,1,.8,.9,.85,1]})
    Component {
        id:reader
        ControllerTravel {
            axes:[0,1,2,3,4,5]
            values:[0,0,0,0,0,0]
            resting:false
            moving:false
        }
    }
    function test_center_timer_stops_and_restarts() {
        const m=createTemporaryObject(reader,this)
        m.resting=true
        tryVerify(()=>m.neutral,3000)
        compare(m.samples,20)
        verify(!m.running)
        m.values=[.44,0,0,0,0,0]
        compare(m.samples,0)
        verify(m.running)
        m.resting=false
        verify(!m.running)
    }
    function test_displaced_and_noisy_center() {
        const m=createTemporaryObject(reader,this)
        m.resting=true
        m.values=[.31,0,0,0,0,0]
        m.observeRest()
        compare(m.samples,0)
        m.values=[.07,0,0,0,0,0]
        for(let n=0;n<19;n++)m.observeRest()
        verify(!m.neutral)
        m.values=[-.07,0,0,0,0,0]
        compare(m.samples,0)
        for(let n=0;n<20;n++)m.observeRest()
        verify(m.neutral)
        m.values=[.08,0,0,0,0,0]
        verify(!m.neutral)
        compare(m.samples,0)
    }
    function test_travel_preserves_unmeasured_and_partial_sticks() {
        const m=createTemporaryObject(reader,this)
        for(let i=0;i<20;i++)m.observeRest()
        m.moving=true
        m.values=[.8,.96,.75,.9,.29,0]
        compare(m.result(limits),null)
        m.values=[-.92,0,0,-.7,0,.93]
        compare(m.measured,[5])
        compare(m.result(limits).reach,[1,1,.8,.9,.85,.93])
        m.values=[0,-.88,0,0,0,0]
        compare(m.measured,[0,1,5])
        const output=m.result(limits)
        compare(output.center,[0,0,.1,-.1,.03,0])
        compare(output.reach,[.92,.96,.8,.9,.85,.93])
        compare(limits.center,[.04,.02,.1,-.1,.03,.01])
        m.clear()
        compare(m.result(limits),null)
    }
    function test_single_axis_and_reentry() {
        const m=createTemporaryObject(reader,this)
        m.axes=[1]
        m.values=[0,.01,0,0,0,0]
        for(let i=0;i<20;i++)m.observeRest()
        m.moving=true
        m.values=[0,.75,0,0,0,0]
        verify(!m.complete)
        m.values=[0,-.79,0,0,0,0]
        verify(m.complete)
        fuzzyCompare(m.result(limits).reach[1],.8,.001)
        m.moving=false
        m.resting=true
        verify(!m.complete)
        compare(m.samples,0)
    }
}

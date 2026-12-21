pragma ComponentBehavior: Bound
import QtQuick

// At most two surfaces are alive. Input always goes to the destination.
// No screenshots or copies of the desktop are needed for a transition.
Item {
    id: stage
    required property var resourcesModel
    required property var model
    property bool motion:true
    property bool whiteTest:false
    property var current:null
    property var previous:null
    property int serial:0
    property bool started:false
    signal command(string action,int index)
    readonly property bool animating:timeline.running
    property real clockMs:1100
    clip:true
    Component {
        id: frame
        ConsoleScene {
            id:layer
            property var frameState
            anchors.fill:parent
            resourcesModel:stage.resourcesModel
            selectedGame:frameState.selection
            itemIndex:frameState.index
            actionIndex:frameState.button
            region:frameState.focus
            headerFocus:frameState.focus==="header"
            preferences:frameState.preferences || ({})
            captureState:frameState.capture || sceneCapture
            readonly property var sceneCapture:({record:"off",indicator:false,enabled:false,recent:[]})
            runningGames:frameState.records
            targetId:frameState.target
            page:frameState.page
            whiteTest:stage.whiteTest
            motion:stage.motion
            clockMs:stage.clockMs
            onRequested:(action,index)=>stage.command(action,index)
            enabled:!departing
            opacity:customMotion||departing?1:Math.min(1,clockMs/410)
            z:departing?0:1
        }
    }
    function discard(item) {
        if(!item)return
        item.visible=false
        item.destroy()
    }
    function complete() {
        timeline.stop()
        clockMs=1100
        discard(previous)
        previous=null
        if(current)current.endTransition()
    }
    function apply() {
        if(!started || !model)return
        if(current && (!motion || current.page===model.page)) {
            if(!motion)complete()
            current.frameState=model
            return
        }
        const ticket=++serial
        const old=current
        const from=old?.page || ""
        const returning=old && old.frameState.visited.length>model.visited.length
        const isMoving=!!old && motion
        const next=frame.createObject(stage,{frameState:model,previousPage:from,backwards:!!returning})
        if(!next)throw Error("ConsoleScene failed to load")
        if(!isMoving) {
            current=next
            return
        }
        timeline.stop()
        discard(previous)
        previous=old
        previous.startExit(!!returning)
        current=next
        clockMs=0
        // Column and Row need one polish pass before their centers are usable.
        Qt.callLater(function() {
            if(stage.serial!==ticket || stage.current!==next || !stage.previous)return
            next.pair(stage.previous)
            timeline.restart()
        })
    }
    NumberAnimation {
        id:timeline
        target:stage;property:"clockMs";from:0;to:1100;duration:1100
        onFinished:stage.complete()
    }
    onMotionChanged:if(!motion && started)complete()
    onModelChanged:apply()
    Component.onCompleted:{started=true;apply()}
}

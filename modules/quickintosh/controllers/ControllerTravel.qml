pragma ComponentBehavior: Bound
import QtQuick

// The setup assistant and the desktop calibration tool must agree on
// which axes can be saved. No values are sent until the user confirms.
Timer {
    id:travel
    required property var axes
    required property var values
    required property bool resting
    required property bool moving
    property var center:[]
    property var positive:[0,0,0,0,0,0]
    property var negative:[0,0,0,0,0,0]
    property int samples:0
    readonly property bool stable:samples>=20 && center.length===6
    readonly property var peaks:positive.map((v,i)=>Math.max(v,-negative[i]))
    readonly property var covered:(axes || []).filter(i=>i>=0 && i<6 && positive[i]>=.45 && (i>=4 || negative[i]<=-.45))
    readonly property var measured:stable ? covered.filter(i=>i>=4 || !axes.includes(i^1) || covered.includes(i^1)) : []
    readonly property bool complete:measured.length>0 && measured.length===axes.length
    readonly property bool neutral:resting && stable && valid(values)
    // Sample only while establishing a center. A new outlier clears the
    // stable state below, which starts a fresh measurement automatically.
    running:travel.resting && travel.axes?.length>0 && !travel.stable
    repeat:true
    interval:33
    onTriggered:travel.observeRest()
    function clear() {
        center=[]
        samples=0
        positive=[0,0,0,0,0,0]
        negative=[0,0,0,0,0,0]
    }
    function valid(sample) {
        return sample?.length===6 && axes?.length>0 && axes.every(i=>Number.isFinite(sample[i]) &&
            Math.abs(sample[i])<=.3 && (!center.length || Math.abs(sample[i]-center[i])<=.04))
    }
    function observeRest() {
        if(!valid(values)){
            if(samples)clear()
            return
        }
        if(stable)return
        center=values.map((value,i)=>samples ? (center[i]*samples+value)/(samples+1):value)
        samples++
    }
    function observeRange() {
        if(!stable || values?.length!==6 || !axes?.length)return
        const high=positive.slice(),low=negative.slice()
        let changed=false
        for(const i of axes){
            const v=values[i]-center[i]
            if(!Number.isFinite(v))continue
            if(v>high[i]){high[i]=v;changed=true}
            if(v<low[i]){low[i]=v;changed=true}
        }
        if(changed){positive=high;negative=low}
    }
    function result(existing) {
        if(!measured.length || existing?.center?.length!==6 || existing?.reach?.length!==6)return null
        const previous=existing.center.slice(),reach=existing.reach.slice()
        for(const i of measured){
            previous[i]=center[i]
            reach[i]=Math.min(1.3,peaks[i])
        }
        return {center:previous,reach:reach}
    }
    onRestingChanged:if(resting)clear()
    onValuesChanged:{
        if(resting && samples && !valid(values))clear()
        if(moving)observeRange()
    }
}

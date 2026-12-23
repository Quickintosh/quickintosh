pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import qs.services
import qs.components
import qs.settingsapp

ControllerCard {
    id: editor
    required property var device
    property int axis:0
    property bool recording:false
    property real neutral:0
    property real low:0
    property real high:0
    readonly property int instance:device?.id || 0
    readonly property var defaults:({low:-1,high:1,center:0,deadzone:0,invert:false,pedal:false})
    readonly property var config:device?.rawCalibration?.[axis] || defaults
    readonly property bool rangeOK: high-low>=.15 && (config.pedal || (neutral-low>=.075 && high-neutral>=.075))
    readonly property real raw: Controllers.physicalAxes[axis] ?? 0
    readonly property real adjusted: Controllers.calibratedAxes[axis] ?? 0
    readonly property bool editable: !device?.conflict && Controllers.physicalAxes.length>axis
    visible:device?.standard===false && device.rawAxes>0
    title:I18n.tr("Axis calibration")
    footer:I18n.tr("These values apply to raw input in Quickintosh. Games use the driver settings.")
    onAxisChanged: recording=false
    onInstanceChanged: {recording=false;axis=0}
    onVisibleChanged: if(!visible)recording=false
    onRawChanged: if(recording) {
        low=Math.min(low,raw)
        high=Math.max(high,raw)
    }
    function change(fields) {
        if(!editable)return
        const next=Object.assign({},device.rawCalibration || {})
        if(fields) next[axis]=Object.assign({},config,fields)
        else delete next[axis]
        Controllers.device({rawCalibration:next})
    }
    function advance() {
        if(!recording) {
            neutral=low=high=raw
            recording=true
        } else if(rangeOK) {
            change({center:neutral,low:low,high:high})
            recording=false
        }
    }
    ControllerRow {
        label:"Input";kind:"choice"
        choices:Array.from({length:editor.device?.rawAxes || 0},(_,i)=>I18n.tr("Axis")+" "+(i+1))
        selection:editor.axis
        available:!editor.recording
        onPicked:index=>editor.axis=index
    }
    ControllerRow {
        label:"Input range";kind:"choice"
        choices:["Centered","Pedal or throttle"]
        selection:editor.config.pedal?1:0
        available:editor.editable && !editor.recording
        onPicked:i=>editor.change({pedal:i===1,low:-1,high:1,center:0})
    }
    ControllerRow {
        label:"Raw ○  ·  Adjusted ●"
        value:editor.raw.toFixed(3)+"  ·  "+editor.adjusted.toFixed(3)
    }
    ControllerRow {
        label:"Guided calibration";kind:"button"
        description:editor.recording ? I18n.tr("Move the axis to both limits.")+"  "+editor.low.toFixed(2)+" … "+editor.high.toFixed(2) :
            I18n.tr("Release the control before starting.")
        buttonText:editor.recording?"Save":"Start"
        available:editor.editable && (!editor.recording || editor.rangeOK)
        onActivated:editor.advance()
    }
    ControllerRow {
        label:"Axis calibration";kind:"button";buttonText:"Cancel"
        visible:editor.recording;onActivated:editor.recording=false
    }
    ControllerRow {
        label:"Invert axis";kind:"switch";checked:editor.config.invert
        available:editor.editable && !editor.recording
        onToggled:v=>editor.change({invert:v})
    }
    ControllerRow {
        label:"Inner deadzone";kind:"slider";minimum:0;maximum:40;step:1
        number:editor.config.deadzone;value:number+"%"
        available:editor.editable && !editor.recording
        onCommitted:n=>editor.change({deadzone:Math.round(n)})
    }
    ControllerRow {
        label:"Restore defaults";kind:"button";buttonText:"Reset"
        available:editor.editable && !editor.recording && !!editor.device?.rawCalibration?.[editor.axis]
        onActivated:editor.change(null)
    }
}

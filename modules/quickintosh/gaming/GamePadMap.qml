pragma ComponentBehavior: Bound
import QtQuick
import qs.services

Item {
    id:map
    required property var ui
    readonly property var host:ui.host
    readonly property alias photo:picture
    readonly property var shortcuts:[[2,"Detect input",host.controlsEnabled],[3,"Test",ui.tabs.some(r=>r.key==="test")]]
    readonly property string output:I18n.tr(host.editor.semantic.find(a=>a[0]===host.editor.output)?.[1] || "Disabled")
    readonly property var pad:ui.device
    readonly property var buttons:pad?.buttons || []
    readonly property string inputName:host.button>=11 && host.button<=14 ?
        I18n.tr("D-pad")+"  "+Controllers.nameFor(host.button,pad) : picture.description(host.button)
    function test(group) {
        if(!ui.tabs.some(r=>r.key==="test"))return
        host.open("test")
        if(group>=0 && ui.tuning)ui.tuning.selectGroup(group)
        else if(group>=0)host.tester.choose(group)
    }
    function move(code) {
        // Keep the order of the labels on each side. Horizontal moves pick
        // the nearest opposite row. Unlabelled buttons stay reachable below
        // the annotated rows and through the input picker/detection.
        const slots=[]
        for(let i=0;i<picture.markers.count;i++) {
            const marker=picture.markers.itemAt(i)
            if(!marker || !marker.showLabel || !buttons.includes(marker.code))continue
            slots.push({code:marker.code,side:marker.annotation[0],y:marker.annotation[1]})
        }
        slots.sort((a,b)=>a.side-b.side || a.y-b.y)
        buttons.forEach(key=>{if(!slots.some(p=>p.code===key))slots.push({code:key,side:2,y:1})})
        if(!slots.length)return
        const index=Math.max(0,slots.findIndex(p=>p.code===host.button))
        const current=slots[index]
        const left=code===13
        if((left && current.side===1) || (code===14 && current.side===0)) {
            const other=slots.filter(s=>s.side===1-current.side)
            if(other.length) {
                other.sort((a,b)=>Math.abs(a.y-current.y)-Math.abs(b.y-current.y))
                host.button=other[0].code
                return
            }
        }
        const delta=left || code===11 ? -1:1
        host.button=slots[(index+slots.length+delta)%slots.length].code
    }
    function handle(code) {
        if(code===1){host.back();return}
        if(code>=11 && code<=14)move(code)
        if(code===3)test(-1)
        if(code===6)host.back()
        if(code===2 && host.controlsEnabled)host.capture=true
        if(code===0 && buttons.length)ui.edit(host.button)
    }
    Text {
        x:map.ui.side;y:map.height*.14;width:map.width-2*x
        horizontalAlignment:Text.AlignHCenter;elide:Text.ElideRight
        font.family:"SF Pro Display";font.pixelSize:Math.round(36*map.ui.textUnit);font.weight:Font.DemiBold
        font.letterSpacing:-.016*36*map.ui.textUnit
        text:map.pad?.name || "";textFormat:Text.PlainText;color:"white"
    }
    PadView {
        id:picture
        width:Math.min(map.width-map.ui.side*2,1366*map.ui.unit)
        height:map.height*.553
        anchors.horizontalCenter:parent.horizontalCenter
        y:map.height*.213
        consoleStyle:true
        selected:map.host.button
        onPicked:code=>map.ui.edit(code)
        onTune:group=>map.test(group)
        onTouchRequested:{
            map.host.open("motion")
            if(map.ui.hardware)map.ui.hardware.openTouch()
        }
    }
    Text {
        id:selection
        y:map.height*.807;width:map.width*.88
        anchors.horizontalCenter:parent.horizontalCenter
        horizontalAlignment:Text.AlignHCenter
        font.family:"SF Pro Text";font.pixelSize:Math.round(22*map.ui.textUnit)
        color:"#edf3fd";elide:Text.ElideRight
        text:map.host.capture ? I18n.tr("Press a button on the controller.") :
            map.buttons.length ? map.inputName+"    →    "+map.output : I18n.tr("No buttons detected")
        textFormat:Text.PlainText
        Accessible.role:Accessible.StaticText
        TapHandler { onTapped:map.host.padAction(0) }
    }
}

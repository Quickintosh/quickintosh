pragma ComponentBehavior: Bound
import QtQuick
import qs.services

Item {
    id:list
    required property var ui
    property int current:-1
    property int moving:-1
    property string mode:""
    readonly property var devices:Controllers.devices.slice().sort((a,b)=>a.player-b.player)
    readonly property var device:devices.find(d=>d.id===current) || devices[0] || null
    readonly property var origin:devices.find(d=>d.id===moving) || null
    readonly property bool order:mode==="order"
    readonly property bool driver:mode==="driver"
    readonly property int columns:width<810*ui.textUnit ? 2 : width<1280*ui.textUnit ? 3:4
    readonly property int index:Math.max(0,devices.indexOf(device))
    readonly property int start:Math.floor(index/columns)*columns
    readonly property real offset:ui.side
    readonly property real gap:30*ui.unit
    readonly property real cell:(width-2*offset-(columns-1)*gap)/columns
    readonly property bool ready:ui.host.controlsEnabled
    readonly property bool photosNeeded:devices.some(d=>!ControllerPhotos.source(artwork(d)))
    readonly property var shortcuts:!device ? [[2,"Diagnostics"]] :
        [[2,"Identify",ready && Controllers.canIdentify(device)],
         [3,"Change order",ready && devices.length>1 && !mode],
         [9,"Navigation",ready && !mode && devices.some(d=>Controllers.eligible(d))],
         [10,"Pair",!mode],
         [6,photosNeeded?"Controller photos":"Diagnostics",!mode]]
    readonly property string accept:!device ? "Connect" : order ? "Swap" : driver ? "Select" : "Configure"
    function artwork(d) {
        return Controllers.artworkKey(Controllers.layoutFor(d))
    }
    function cancel() {
        if(origin)current=origin.id
        moving=-1
        mode=""
    }
    function openTools() {
        const rows=[{id:"diagnostics",label:I18n.tr("Diagnostics"),icon:"chart"}]
        if(!ControllerPhotos.complete) rows.unshift({id:"photos",label:I18n.tr("Controller photos"),icon:"download",
            value:I18n.tr(ControllerPhotos.busy?"Downloading…":ControllerPhotos.failed?"Retry":"Download"),disabled:ControllerPhotos.busy})
        ui.dialog={title:I18n.tr("Controllers and players"),rows:rows,icon:"game",description:ControllerPhotos.complete ? "" :
            I18n.tr("Download all product photos for offline use. No device information is sent."),
            action:key=>{
                if(key==="photos") ControllerPhotos.install()
                else ui.host.open("advanced")
            }}
    }
    function choose(id) {
        current=id
        if(!device)return
        if(order) {
            if(!origin || !ready)return
            if(origin.id===id)cancel()
            else ui.assignTo(origin,device.player)
        } else if(driver) {
            if(!ready || !Controllers.eligible(device)) {
                ui.host.fail(I18n.tr("This controller does not support this action."))
                return
            }
            ui.passNavigation(device)
        } else ui.host.select(device.id)
    }
    function handle(code) {
        if(code===1) {ui.host.back();return}
        if(code===6 && !mode) {openTools();return}
        if(code===10 && !mode) {ui.host.open("pair");return}
        if(!device) {
            if(code===0)ui.host.open("pair")
            if(code===2)ui.host.open("advanced")
            return
        }
        if(code>=11 && code<=14) {
            const step=code===11 || code===13 ? -1:1
            current=devices[(index+devices.length+step)%devices.length].id
        } else if(code===0) choose(device.id)
        else if(code===2)ui.test(device)
        else if(code===3 && !mode && ready && devices.length>1) {
            moving=device.id
            mode="order"
            current=devices[(index+1)%devices.length].id
        } else if(code===9 && !mode && ready && devices.some(d=>Controllers.eligible(d)))mode="driver"
    }
    Component.onCompleted:current=ui.device?.id || devices[0]?.id || -1
    onDevicesChanged: {
        if(!devices.some(d=>d.id===current))current=devices[0]?.id || -1
        if((order && (!devices.some(d=>d.id===moving) || devices.length<2)) || (driver && !devices.some(d=>Controllers.eligible(d))))cancel()
    }
    component TextLine: Text {
        font.family:"SF Pro Text";font.pixelSize:Math.round(20*list.ui.textUnit)
        color:"white";textFormat:Text.PlainText
        elide:Text.ElideRight
    }
    TextLine {
        x:list.offset;y:list.height*.163
        width:parent.width-x*2
        font.family:"SF Pro Display";font.weight:Font.DemiBold
        font.letterSpacing:-.016*53*list.ui.textUnit
        font.pixelSize:Math.round(53*list.ui.textUnit)
        minimumPixelSize:Math.round(32*list.ui.unit);fontSizeMode:Text.Fit
        height:list.height*.082
        text:I18n.tr(list.order ? "Player order":list.driver ? "Who controls the menus?" : "Controllers and players")
    }
    TextLine {
        x:list.offset;y:list.height*.249;width:parent.width-x*2
        height:list.height*.078
        text:!list.device ? I18n.tr("Connect a controller via USB or Bluetooth") :
            list.order ? I18n.tr("Choose the new position for %1.").arg(list.origin?.name || "") :
            I18n.tr(list.driver ? "One player at a time controls the QuickGaming menus." :
                "Choose a controller to adjust its buttons, profile and response.")
        wrapMode:Text.Wrap;maximumLineCount:2
        font.pixelSize:Math.round(22*list.ui.textUnit);color:"#cfd7e4"
    }
    Row {
        x:list.offset;y:list.height*.337;spacing:list.gap
        Repeater {
            model:Controllers.playerRows
            Item {
                id:tile
                required property int index
                required property int padId
                readonly property var pad:Controllers.devices.find(d=>d.id===padId)
                readonly property bool selected:padId===list.device?.id
                readonly property bool navigating:padId===(Controllers.driver || Controllers.devices.find(d=>Controllers.eligible(d)))?.id
                readonly property real margin:Math.round(25*list.ui.unit)
                visible:index>=list.start && index<list.start+list.columns
                width:list.cell
                height:list.height*.449
                opacity:list.driver && !Controllers.eligible(pad) ? .54:1
                Accessible.role:Accessible.Button;Accessible.name:player.text+", "+name.text+", "+connection.text
                Accessible.focused:selected;Accessible.onPressAction:list.choose(padId)
                TapHandler {onTapped:list.choose(tile.padId)}
                HoverHandler {id:hover;cursorShape:Qt.PointingHandCursor}
                Rectangle {
                    anchors.fill:parent;radius:25*list.ui.unit
                    color:tile.selected ? "#20ffffff" : hover.hovered ? "#18ffffff":"#0cffffff"
                    border.color:tile.selected ? "#f8fcff":list.order && tile.padId===list.moving ? "#98c5e7ff":"#1effffff"
                    border.width:tile.selected ? (list.ui.simple ? 3:2) : 1
                    Behavior on color {ColorAnimation {duration:GameMotion.duration(205)}}
                    Behavior on border.color {ColorAnimation {duration:GameMotion.duration(145)}}
                }
                TextLine {
                    id:player
                    x:tile.margin;y:height*.1+tile.margin*.9
                    width:parent.width-2*x-26
                    font.pixelSize:Math.round(23*list.ui.textUnit);font.weight:Font.DemiBold
                    text:I18n.tr("Player %1").arg(tile.pad?.player || tile.index+1)
                }
                GameSymbol {
                    visible:tile.navigating
                    iconName:"send";size:Math.round(21*list.ui.unit)
                    x:tile.width-size-tile.margin;y:player.y+(player.height-height)/2
                    foreground:"#bce4ff"
                }
                PadView {
                    device:tile.pad || null
                    width:Math.max(40,parent.width-78*list.ui.unit)
                    height:parent.height*.45;y:parent.height*.211
                    anchors.horizontalCenter:parent.horizontalCenter
                    live:false;consoleStyle:true
                }
                TextLine {
                    id:name
                    x:tile.margin;y:parent.height*.723;width:parent.width-2*x
                    text:tile.pad?.name || ""
                    font.weight:Font.DemiBold;font.pixelSize:Math.round(22*list.ui.textUnit)
                    minimumPixelSize:Math.round(16*list.ui.unit);fontSizeMode:Text.Fit
                }
                Row {
                    x:tile.margin;y:parent.height*.852;spacing:7*list.ui.unit
                    GameSymbol {
                        id:linkIcon
                        iconName:tile.pad?.connection==="Bluetooth" ? "bluetooth":"game"
                        size:Math.round(18*list.ui.unit)
                        anchors.verticalCenter:parent.verticalCenter
                    }
                    TextLine {
                        id:connection
                        width:tile.width-2*tile.margin-linkIcon.width-parent.spacing
                        font.pixelSize:Math.round(18*list.ui.textUnit)
                        text:[I18n.tr(tile.pad?.connection || "Unknown"),
                              tile.pad?.charging ? I18n.tr("Charging") : tile.pad?.battery>=0 ? tile.pad.battery+"%" : ""].filter(Boolean).join("  ·  ")
                        color:"#e1e7f3"
                    }
                }
            }
        }
    }
    TextLine {
        visible:!!list.device
        y:list.height*.83
        x:list.offset;width:parent.width-x*2;horizontalAlignment:Text.AlignHCenter
        text:[I18n.tr("Profile")+" "+Controllers.named(list.device?.profile),
              list.device?.id===(Controllers.driver || Controllers.devices.find(d=>Controllers.eligible(d)))?.id ? I18n.tr("Controls the menus") : "",
              list.devices.length>list.columns ? (list.index+1)+" / "+list.devices.length : ""].filter(Boolean).join("   ·   ")
        font.pixelSize:Math.round(18*list.ui.textUnit)
    }
    Column {
        visible:!list.device
        spacing:20*list.ui.unit
        anchors.centerIn:parent
        GameSymbol {iconName:"game";size:Math.round(130*list.ui.unit);anchors.horizontalCenter:parent.horizontalCenter}
        TextLine {
            text:I18n.tr(!Controllers.connected ? "Connecting…" : Controllers.status.ready===false ? "Controller service unavailable" :
                Controllers.status.permissions>0 ? "Controller access denied" : "No controllers connected")
        }
        TapHandler {onTapped:list.ui.host.open("pair")}
    }
    WheelHandler {onWheel:event=>list.handle(event.angleDelta.y<0 ? 14:13)}
}

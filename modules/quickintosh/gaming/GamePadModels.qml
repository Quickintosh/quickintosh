pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// Only the current page owns image decoders. The physical layout and
// automatic detection stay unchanged until a choice is accepted.
Item {
    id:grid
    required property var ui
    readonly property var catalog:[
        "dualsense","xbox","xbox360","switch","switch2","xboxOne","edge","elite",
        "adaptive","access","dualshock","dualshock3","joyPair","joyLeft","joyRight","steam",
        "gamecube","pro2","ultimate2","arcade","gameSirG7","f310","wheel","joystick"
    ]
    readonly property int columns:width<1050*ui.textUnit ? 3:4
    readonly property int capacity:columns*2
    readonly property int page:Math.floor(current/capacity)
    readonly property int pages:Math.ceil(catalog.length/capacity)
    readonly property real gap:Math.round(24*ui.unit)
    readonly property string selected:catalog[current] || ""
    property int current:0
    function title(key) {
        return key==="joyPair" ? "Joy-Con" : ControllerPhotos.titles[Controllers.artworkKey(key)] || key
    }
    function generic() {
        const owner=ui
        owner.dialog={decision:true,device:owner.picker.device,
            photos:["xbox","symmetric"].filter(k=>!!ControllerPhotos.source(k)),
            title:I18n.tr("Choose the stick layout"),
            rows:[{id:"asymmetric",label:I18n.tr("Asymmetric")},{id:"symmetric",label:I18n.tr("Symmetric")}],
            index:owner.picker.initial==="symmetric" ? 1:0,
            action:key=>owner.pickModel(key)}
    }
    function navigate(code) {
        if(code===1 || code===6){ui.dismiss();return}
        if(code===0){ui.pickModel(selected);return}
        if(code===2){ui.pickModel("");return}
        if(code===3){generic();return}
        const delta=({9:-capacity,10:capacity,11:-columns,12:columns,13:-1,14:1})[code]
        if(delta)current=(current+catalog.length+delta)%catalog.length
    }
    Component.onCompleted:{
        const initial=ui.picker?.initial
        current=Math.max(0,catalog.indexOf(initial==="symmetric"?"f310":initial==="asymmetric"?"xbox":initial))
    }
    Text {
        x:grid.ui.side;y:grid.height*.157
        width:grid.width-2*x;height:grid.height*.068
        text:I18n.tr("Choose model")
        font.family:"SF Pro Display";font.weight:Font.DemiBold
        font.pixelSize:Math.round(48*grid.ui.textUnit);font.letterSpacing:-.85*grid.ui.textUnit
        fontSizeMode:Text.Fit;minimumPixelSize:Math.round(27*grid.ui.unit)
        verticalAlignment:Text.AlignVCenter
        color:"white";elide:Text.ElideRight
    }
    Grid {
        id:tiles
        x:grid.ui.side;y:grid.height*.265
        width:grid.width-2*x;height:grid.height*.57
        columns:grid.columns;spacing:grid.gap
        Repeater {
            model:grid.capacity
            delegate:Item {
                id:tile
                required property int index
                readonly property int position:grid.page*grid.capacity+index
                readonly property bool focused:grid.current===position
                readonly property string key:grid.catalog[position] || ""
                readonly property string asset:Controllers.artworkKey(key)
                width:(tiles.width-(grid.columns-1)*grid.gap)/grid.columns
                height:(tiles.height-grid.gap)/2
                Accessible.role:Accessible.Button
                Accessible.name:caption.text
                Accessible.focused:focused
                Accessible.onPressAction:grid.ui.pickModel(key)
                HoverHandler {id:hover;cursorShape:Qt.PointingHandCursor}
                TapHandler {onTapped:grid.ui.pickModel(tile.key)}
                Rectangle {
                    anchors.fill:parent
                    radius:25*grid.ui.unit
                    color:tile.focused?"#1effffff":hover.hovered?"#19ffffff":"#0fffffff"
                    border.width:tile.focused?Math.max(2,Math.round(3*grid.ui.unit)):0
                    border.color:"#fbfdff"
                    scale:tile.focused?1.036:1
                    Behavior on scale {NumberAnimation {duration:GameMotion.duration(185);easing.type:Easing.OutCubic}}
                    Behavior on color {ColorAnimation {duration:GameMotion.duration(150)}}
                }
                Image {
                    id:product
                    width:parent.width*.8;height:parent.height*.636
                    anchors.horizontalCenter:parent.horizontalCenter
                    y:parent.height*.081
                    source:ControllerPhotos.source(tile.asset)
                    sourceSize.width:Math.round(width*Screen.devicePixelRatio*1.45)
                    asynchronous:true;smooth:true;mipmap:true;fillMode:Image.PreserveAspectFit
                    onStatusChanged:if(status===Image.Error)ControllerPhotos.missing(tile.asset)
                    opacity:status===Image.Ready?1:0
                    Behavior on opacity {NumberAnimation {duration:GameMotion.duration(180)}}
                }
                GameSymbol {
                    visible:product.status===Image.Null || product.status===Image.Error
                    anchors.centerIn:product
                    iconName:"game";size:Math.round(product.height*.57)
                }
                Text {
                    id:caption
                    text:grid.title(tile.key)
                    width:parent.width*.944;height:parent.height*.21
                    anchors.horizontalCenter:parent.horizontalCenter
                    y:parent.height*.749
                    color:"white";textFormat:Text.PlainText
                    font.family:"SF Pro Text";font.weight:Font.Medium
                    font.pixelSize:Math.round(19*grid.ui.textUnit);fontSizeMode:Text.Fit
                    minimumPixelSize:Math.round(14*grid.ui.unit);elide:Text.ElideRight
                    horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter
                }
            }
        }
    }
    WheelHandler {onWheel:event=>grid.navigate(event.angleDelta.y<0 ? 10:9)}
}

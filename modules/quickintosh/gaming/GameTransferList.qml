pragma ComponentBehavior: Bound
import QtQuick
import qs.services

ListView {
    id:list
    required property var panel
    readonly property var page:panel.page
    readonly property var market:panel.market
    readonly property real unit:panel.unit
    readonly property real grid:panel.grid
    readonly property bool short:panel.small || panel.playing
    readonly property real tall:Math.max(83*unit,Math.min(122*grid,(height-3*spacing)/4))
    readonly property var rows:page.rows
    model:rows.length
    clip:true
    boundsBehavior:Flickable.StopAtBounds
    currentIndex:Math.min(count-1,page.index)
    spacing:Math.max(5,6*grid)
    highlightMoveDuration:GameMotion.duration(260)
    function reveal(){
        if(currentIndex>=0 && currentIndex<count)positionViewAtIndex(currentIndex,ListView.Contain)
    }
    onHeightChanged:Qt.callLater(reveal)
    onCurrentIndexChanged:Qt.callLater(reveal)
    onCountChanged:Qt.callLater(reveal)
    component Label:Text {
        property int px:20
        color:"white"
        font.family:"SF Pro Text"
        font.pixelSize:Math.round(px*list.unit)
        textFormat:Text.PlainText
        elide:Text.ElideRight
    }
    delegate:Rectangle {
        id:tile
        required property int index
        readonly property var row:list.rows[index] || ({})
        readonly property var job:row.job
        readonly property bool selected:ListView.isCurrentItem
        readonly property bool progress:job?.total>0 && job.stage!=="complete" && job.stage!=="canceled"
        readonly property bool complete:job?.stage==="complete"
        readonly property real inset:Math.round(14*list.grid)
        width:list.width
        height:job?list.tall:Math.min(list.tall,64*list.unit)
        color:selected?"#2cffffff":hover.hovered?"#16ffffff":"transparent"
        border.color:selected?"#f6f9ff":"transparent"
        border.width:Math.max(2,Math.round(2*list.grid))
        radius:Math.min(height/4,20*list.grid)
        Behavior on color {ColorAnimation {duration:GameMotion.duration(155)}}
        Accessible.role:Accessible.ListItem
        Accessible.selected:selected
        Accessible.name:[row.label,row.detail,row.value].filter(Boolean).join(" · ")
        Accessible.onPressAction:list.panel.pick(index)
        HoverHandler {id:hover;cursorShape:Qt.PointingHandCursor}
        TapHandler {onTapped:list.panel.pick(tile.index)}
        TapHandler {acceptedButtons:Qt.RightButton;onTapped:{list.page.index=tile.index;list.panel.navigate(6)}}
        Loader {
            id:visual
            x:tile.inset
            anchors.verticalCenter:parent.verticalCenter
            height:tile.job?Math.min(tile.height-2*tile.inset,tile.width*.14):Math.round(24*list.unit)
            width:tile.job?Math.round(height*16/9):height
            sourceComponent:tile.job?cover:button
            Component {
                id:cover
                GameArt {
                    game:tile.row.game || null
                    fallback:"download"
                }
            }
            Component {id:button;GameSymbol {iconName:tile.row.icon || "plus";size:Math.round(23*list.unit)}}
        }
        Column {
            anchors.left:visual.right
            anchors.leftMargin:20*list.grid
            anchors.right:parent.right
            anchors.rightMargin:tile.inset*1.5
            anchors.verticalCenter:parent.verticalCenter
            spacing:Math.min(12*list.grid,tile.height*.065)
            Item {
                width:parent.width
                height:Math.max(title.height,value.height)
                Label {
                    id:title
                    width:Math.max(0,parent.width-value.width-15*list.unit)
                    text:tile.row.label || ""
                    px:tile.job?(list.short?21:25):19
                    font.weight:tile.job?Font.DemiBold:Font.Medium
                }
                Label {
                    id:value
                    text:tile.progress?tile.row.value || "":tile.job && tile.job.total?list.market.format(tile.job.total):""
                    anchors.right:parent.right
                    anchors.verticalCenter:title.verticalCenter
                    px:17
                    color:"#dae1ef"
                }
            }
            Rectangle {
                visible:tile.progress
                height:Math.round(6*list.grid)
                width:parent.width
                radius:height/2
                color:"#39ffffff"
                Rectangle {
                    height:parent.height
                    radius:parent.radius
                    color:tile.job?.stage==="active"?"white":"#b2d7ea"
                    width:parent.width*Math.max(0,Math.min(1,tile.row.progress || 0))
                    Behavior on width {enabled:!!tile.job && tile.job.stage==="active";NumberAnimation{duration:GameMotion.duration(325);easing.type:Easing.OutCubic}}
                }
            }
            Label {
                visible:!!tile.job
                width:parent.width
                px:list.short?16:18
                text:tile.job?[tile.job.source,tile.row.detail].filter(Boolean).join("   ·   "):""
                color:tile.complete?"#99ecc6":tile.job?.error?"#ffc5aa":"#d2d7e2"
            }
        }
    }
}

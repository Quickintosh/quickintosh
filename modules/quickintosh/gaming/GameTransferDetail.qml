pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.services

// One selection for the two primary actions and the rows below them. The
// queue can change phase while this page is open, including during a pause.
Column {
    id:panel
    required property var page
    readonly property var job:page.job
    readonly property var market:page.market
    readonly property bool decision:page.jobDecision
    readonly property bool compact:page.compact || page.height<645*page.unit
    readonly property real unit:Math.min(page.unit,page.height/(page.narrow?620:545),width/435)
    readonly property int actions:Math.min(2,page.rows.length)
    readonly property string phase:job?market.phase(job.stage):""
    readonly property bool complete:job?.stage==="complete"
    readonly property real ratio:complete?1:job?.total>0?Math.max(0,Math.min(1,job.done/job.total)):-1
    readonly property string progress:ratio>=0?Math.floor(ratio*100)+"%":""
    readonly property string detail:{
        if(market.error)return market.reason(market.error)
        if(!job)return I18n.tr("This download is no longer in the queue.")
        if(decision)return I18n.tr(page.mode==="cancelJob"?"You can resume this download later from History. Files on disk will be kept.":"Downloaded files stay on disk.")
        return [page.status(job,false),market.estimate(job)].filter(Boolean).join("    ·    ")
    }
    spacing:Math.round((compact?11:16)*unit)
    component Label:Text {
        color:"white"
        textFormat:Text.PlainText
        font.family:"SF Pro Text"
        font.pixelSize:Math.round(18*panel.unit)
        font.weight:Font.Medium
        elide:Text.ElideRight
        verticalAlignment:Text.AlignVCenter
    }
    RowLayout {
        width:parent.width
        spacing:14*panel.unit
        GameSymbol {
            visible:panel.decision || panel.job?.stage==="failed"
            iconName:"alert-triangle"
            size:Math.round(28*panel.unit)
            foreground:"#ffda9b"
        }
        Label {
            Layout.fillWidth:true
            text:panel.decision?panel.page.title:panel.phase || I18n.tr("Downloads")
            font.family:"SF Pro Display"
            font.pixelSize:Math.round((panel.compact?27:34)*panel.unit)
            font.letterSpacing:-.65*panel.unit
            font.weight:Font.DemiBold
            wrapMode:Text.Wrap
            maximumLineCount:2
        }
        Label {
            visible:!panel.decision && !!text
            text:panel.progress
            font.pixelSize:Math.round(25*panel.unit)
        }
    }
    Rectangle {
        visible:!panel.decision && panel.ratio>=0
        width:panel.width
        height:Math.max(4,Math.round(6*panel.unit))
        radius:height/2
        color:"#47ffffff"
        Accessible.role:Accessible.ProgressBar
        Accessible.name:panel.phase+" "+panel.progress
        Rectangle {
            radius:height/2
            color:panel.complete?"#83edbf":"white"
            height:parent.height
            width:parent.width*Math.max(0,panel.ratio)
            Behavior on width { NumberAnimation {duration:GameMotion.duration(305);easing.type:Easing.OutCubic} }
        }
    }
    Label {
        width:parent.width
        text:panel.detail
        visible:!!text
        lineHeight:1.2
        wrapMode:Text.Wrap
        maximumLineCount:panel.decision?3:2
        color:panel.market.error || panel.job?.error?"#ffd8b3":"#eef2fd"
    }
    Item {width:1;height:panel.compact?0:9*panel.unit}
    Row {
        spacing:15*panel.unit
        Repeater {
            model:panel.actions
            delegate:Button {
                id:choice
                required property int index
                readonly property var row:panel.page.rows[index] || ({})
                readonly property bool active:panel.page.index===index
                focusPolicy:Qt.NoFocus
                enabled:!panel.page.busy && !row.disabled
                text:row.label || ""
                Accessible.name:text
                Accessible.selected:active
                onClicked:panel.page.command(index,0)
                width:Math.min(contentItem.implicitWidth+43*panel.unit,(panel.width-parent.spacing)/Math.max(1,panel.actions))
                height:Math.round((panel.compact?48:58)*panel.unit)
                leftPadding:18*panel.unit
                rightPadding:leftPadding
                scale:pressed?.97:1
                Behavior on scale {NumberAnimation{duration:GameMotion.duration(125)}}
                background:Rectangle {
                    radius:height/2
                    color:choice.active?(choice.row.destructive?"#ffb4ac":"#fafbff"):choice.hovered?"#50ffffff":"#2effffff"
                    border.color:"#37ffffff"
                    Rectangle {
                        anchors.fill:parent
                        anchors.margins:-4
                        radius:height/2
                        color:"transparent"
                        border.width:Math.max(1,2*panel.unit)
                        border.color:"white"
                        visible:choice.active
                    }
                }
                contentItem:RowLayout {
                    spacing:9*panel.unit
                    GameSymbol {
                        visible:!!choice.row.icon
                        size:Math.round(21*panel.unit)
                        foreground:choice.active?"#12151f":"white"
                        iconName:choice.row.icon || ""
                    }
                    Label {
                        Layout.fillWidth:true
                        text:choice.text
                        horizontalAlignment:Text.AlignHCenter
                        color:choice.active?"#12151f":"white"
                        font.weight:Font.DemiBold
                        fontSizeMode:Text.HorizontalFit
                        minimumPixelSize:Math.round(14*panel.unit)
                    }
                }
            }
        }
    }
    Item {width:1;height:panel.compact?0:12*panel.unit;visible:!panel.decision}
    Column {
        visible:!panel.decision
        width:panel.width
        spacing:3*panel.unit
        Repeater {
            model:Math.min(3,Math.max(0,panel.page.rows.length-panel.actions))
            delegate:Button {
                id:extra
                required property int index
                readonly property int pos:index+panel.actions
                readonly property var row:panel.page.rows[pos] || ({})
                readonly property bool active:panel.page.index===pos
                width:parent.width
                height:Math.round((panel.compact?43:52)*panel.unit)
                focusPolicy:Qt.NoFocus
                text:row.label || ""
                Accessible.name:[text,row.value].filter(Boolean).join(" · ")
                Accessible.selected:active
                enabled:!panel.page.busy && !row.disabled
                onClicked:panel.page.command(pos,0)
                leftPadding:12*panel.unit
                rightPadding:leftPadding
                background:Rectangle {
                    radius:14*panel.unit
                    color:extra.active?"#30ffffff":extra.hovered?"#1fffffff":"transparent"
                    border.color:extra.active?"white":"transparent"
                    border.width:Math.max(1,2*panel.unit)
                }
                contentItem:RowLayout {
                    spacing:12*panel.unit
                    GameSymbol {size:Math.round(21*panel.unit);iconName:extra.row.icon || "info"}
                    Label {Layout.maximumWidth:parent.width*.68;text:extra.text}
                    Label {
                        Layout.fillWidth:true
                        font.pixelSize:Math.round(16*panel.unit)
                        color:"#dce5f4"
                        text:extra.row.value || ""
                        horizontalAlignment:Text.AlignRight
                        elide:Text.ElideMiddle
                    }
                    GameSymbol {size:Math.round(16*panel.unit);iconName:"chevron-down";rotation:-90}
                }
            }
        }
    }
}

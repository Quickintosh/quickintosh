pragma ComponentBehavior: Bound
import QtQuick

// A full-screen feature description and a single controller rail. A field
// can expose a destination, a local choice, a toggle, or read-only text.
Item {
    id:feature
    required property var ui
    required property string title
    property string description:""
    property string parentTitle:"Ajustes"
    property string note:""
    property string icon:""
    property var fields:[]
    property var actions:[]
    property var extra:[]
    property bool centered:false
    property bool compact:false
    property bool showHeader:true
    property bool showFooter:true
    property bool showSession:true
    property int selected:ui.itemIndex
    property Component visual
    property real visualHeight:190
    property bool busy:false
    property real railWidth:Math.min(773,(width-ui.side*2)*.515)
    property real leftWidth:width-2*ui.side-railWidth-90
    readonly property bool hasButtons:actions.length>0
    function value(row,index) {
        return ui.preferences[ui.page+"."+index]??row[2]??""
    }
    function entries() {
        return fields.map((f,i)=>[f[0]||"",f[1],value(f,i),f[4]||"",f[5]||"",f[6]===true,!!f[3]])
    }
    SectionHeader {
        visible:feature.showHeader
        ui:feature.ui;title:feature.parentTitle;note:feature.note;showSession:feature.showSession
    }
    Column {
        id:hero
        x:feature.centered?(feature.width-width)/2:feature.ui.side
        y:Math.max(123,(feature.height-height)*.5-1)
        width:feature.centered?Math.min(830,feature.width*.62):feature.leftWidth
        spacing:feature.compact?14:24
        Loader {
            width:parent.width
            height:feature.visualHeight
            active:!!feature.visual
            visible:active
            sourceComponent:feature.visual
        }
        Symbol {
            visible:!feature.visual&&!!name
            name:feature.icon;size:65
            x:feature.centered?(parent.width-width)/2:0
            color:"#ecf4fe"
            RotationAnimator on rotation {
                running:feature.busy && feature.ui.motion;from:0;to:360;duration:2200;loops:Animation.Infinite
            }
        }
        ConsoleText {
            text:feature.title
            width:parent.width;lineHeight:1.04;wrapMode:Text.WordWrap
            px:feature.compact?43:feature.centered?56:53;weight:Font.DemiBold
            horizontalAlignment:feature.centered?Text.AlignHCenter:Text.AlignLeft
        }
        ConsoleText {
            visible:!!text;text:feature.description
            width:parent.width-18;x:feature.centered?9:0
            wrapMode:Text.WordWrap;lineHeight:1.25;px:feature.compact?21:23;color:"#d5dce6"
            horizontalAlignment:feature.centered?Text.AlignHCenter:Text.AlignLeft
        }
        Item {width:1;height:11;visible:feature.hasButtons}
        SceneActions {
            ui:feature.ui;items:feature.actions
            visible:feature.hasButtons
            x:feature.centered?(parent.width-width)/2:0
        }
    }
    StreamList {
        id:lines
        visible:feature.fields.length>0
        x:parent.width-width-feature.ui.side-16
        width:feature.railWidth
        y:(feature.height-height)*.5
        compact:feature.fields.length>7
        lineHeight:compact?62:feature.fields.length>6?70:feature.fields.length>5?78:86
        gap:compact?8:feature.fields.length>6?15:19
        textSize:feature.compact?21:23
        rows:feature.entries()
        selected:feature.ui.headerFocus?-1:feature.selected
        onChosen:i=>feature.ui.command("row",i)
    }
    ConsoleFooter {
        visible:feature.showFooter
        ui:feature.ui
        extra:feature.extra
        actions:[["B","Voltar"],["A",feature.hasButtons?feature.actions[feature.ui.actionIndex]?.[0]||"Selecionar":"Selecionar"]]
    }
}

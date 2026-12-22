pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import qs.services
import qs.components

FocusScope {
    id: page
    required property var flow
    readonly property var market: flow.market
    readonly property real u: Math.max(.7, Math.min(width/1500, height/860, 2))
    readonly property real fontUnit: u*Math.min(1.35,SettingsPreferences.accessibility.textScale)
    readonly property real margin: Math.round(width*.056)
    readonly property int columns: width<920*fontUnit ? 3 : width<1260*fontUnit ? 4 : 5
    readonly property int pages: Math.ceil(market.count/24)
    readonly property int count: market.products.length
    readonly property bool loading: market.busy && ["catalog","refresh"].includes(market.task)
    readonly property bool inHeader: tool>=0
    property int tool: -1
    property int arrival: -1
    focus:true
    onVisibleChanged:if(visible)reveal.restart()
    Component.onCompleted:reveal.restart()
    NumberAnimation {
        id:reveal
        target:page;property:"opacity";from:.4;to:1
        duration:GameMotion.duration(240);easing.type:Easing.OutCubic
    }

    function select(index) {
        if(index<0 || index>=count)return
        tool=-1
        flow.index=index
        market.selectedId=flow.product?.uid || ""
        grid.positionViewAtIndex(index,GridView.Contain)
    }
    function turn(delta) {
        const next=market.offset+delta
        if(flow.busy || next<0 || next>=pages)return
        arrival=delta>0?0:23
        market.selectedId=""
        market.ask("catalog",{page:next})
    }
    function reset() {
        arrival=-1
        tool=-1
        grid.positionViewAtBeginning()
    }
    Connections {
        target:page.market
        function onResult(op,data) {
            if(!data.products)return
            const next=page.arrival
            page.arrival=-1
            Qt.callLater(()=>{
                if(!page.count)page.tool=1
                else page.select(next<0?page.flow.index:Math.min(next,page.count-1))
            })
        }
    }
    function activateTool(i) {
        if(i===0){market.error="";flow.back()}
        else if(i===1)flow.edit("search")
        else flow.open("filters")
    }
    function handle(b) {
        if(b===9 || b===10){turn(b===9?-1:1);return true}
        if(inHeader || !count || market.error){
            if(b===13 || b===14)tool=Math.max(0,Math.min(2,tool+(b===13?-1:1)))
            else if(b===12 && count)select(flow.index)
            else if(b===0)activateTool(tool<0?1:tool)
            else return b===11 || b===12 || b===2
            return true
        }
        if(b===8){flow.open("origins");return true}
        const i=flow.index
        if(b===11){
            if(i<columns)tool=1
            else select(i-columns)
        } else if(b===12){
            if(i+columns<count)select(i+columns)
            else if(Math.floor(i/columns)<Math.floor((count-1)/columns))select(count-1)
            else turn(1)
        } else if(b===13 || b===14){
            const next=i+(b===13?-1:1)
            if(next<0 || next>=count)turn(next<0?-1:1)
            else select(next)
        } else return false
        return true
    }
    Keys.onPressed:event=>{
        Controllers.method="keyboard"
        let b=[Qt.Key_Return,Qt.Key_Escape,Qt.Key_X,Qt.Key_Y,Qt.Key_Tab,Qt.Key_F1,Qt.Key_Menu,
               Qt.Key_O,Qt.Key_I,Qt.Key_PageUp,Qt.Key_PageDown,Qt.Key_Up,Qt.Key_Down,Qt.Key_Left,Qt.Key_Right].indexOf(event.key)
        if(event.key===Qt.Key_Enter || event.key===Qt.Key_Space)b=0
        if(event.key===Qt.Key_S)b=3
        if(event.key===Qt.Key_F)b=2
        if(event.key===Qt.Key_Q)b=9
        if(event.key===Qt.Key_E)b=10
        if(b>=0 && (!event.isAutoRepeat || b>=11))flow.navigate(b)
        event.accepted=true
    }
    component LabelText:Text {
        color:"white"
        font.family:"SF Pro Text"
        font.pixelSize:Math.round(20*page.fontUnit)
        elide:Text.ElideRight
        textFormat:Text.PlainText
    }
    Rectangle {
        anchors.fill:parent
        gradient:Gradient {
            GradientStop {position:0;color:"#19202b"}
            GradientStop {position:.48;color:"#0f131b"}
            GradientStop {position:1;color:"#080a10"}
        }
    }
    component Tool:Button {
        id:control
        required property int n
        required property string glyph
        readonly property bool marked:page.tool===n
        height:56*page.u
        padding:0
        hoverEnabled:true
        Accessible.name:n===1?I18n.tr("Edit search"):text
        onClicked:page.activateTool(n)
        background:Rectangle {
            radius:height/2
            color:control.marked?"#f4f6fb":control.hovered?"#36ffffff":"#19ffffff"
            border.color:"#24ffffff"
            Behavior on color {ColorAnimation {duration:GameMotion.duration(150)}}
        }
        contentItem:Item {
            GameSymbol {
                id:icon
                anchors.verticalCenter:parent.verticalCenter
                x:control.n===0?(parent.width-width)/2:20*page.u
                iconName:control.glyph
                rotation:control.n===0?180:0
                size:23*page.u
                foreground:control.marked?"#151820":"white"
            }
            LabelText {
                visible:control.n!==0
                anchors.verticalCenter:parent.verticalCenter
                x:icon.x+icon.width+12*page.u
                width:Math.max(0,parent.width-x-16*page.u)
                color:icon.foreground
                text:control.text
                font.weight:Font.Medium
            }
        }
    }
    Item {
        id:bar
        x:page.margin;y:page.height*.055
        width:page.width-2*x;height:56*page.u
        Tool {id:back;n:0;glyph:"back";text:I18n.tr("Back");width:height}
        Tool {
            n:1;glyph:"search";text:page.market.term
            anchors.left:back.right;anchors.leftMargin:20*page.u
            width:Math.min(bar.width*.63,655*page.u)
        }
        Tool {n:2;glyph:"sliders";text:I18n.tr("Filters");anchors.right:parent.right;width:168*page.fontUnit}
    }
    LabelText {
        id:heading
        x:page.margin
        anchors.top:bar.bottom;anchors.topMargin:page.height*.046
        text:I18n.tr("Search results")
        font.family:"SF Pro Display";font.weight:Font.DemiBold
        font.pixelSize:Math.round(39*page.fontUnit)
        width:page.width-2*x-total.width-20
    }
    LabelText {
        id:total
        anchors.right:bar.right;anchors.baseline:heading.baseline
        color:"#bbc2ce"
        text:page.loading?I18n.tr("Loading…"):page.market.count===1?I18n.tr("1 game"):page.market.count+" "+I18n.tr("games")
    }
    GridView {
        id:grid
        readonly property real gap:Math.round(24*page.u)
        x:page.margin-gap/2
        width:page.width-2*x
        anchors.top:heading.bottom;anchors.topMargin:page.height*.024
        anchors.bottom:footer.top;anchors.bottomMargin:16*page.u
        cellWidth:Math.floor(width/page.columns)
        cellHeight:Math.round((cellWidth-gap)*.57+100*page.fontUnit)
        clip:true
        boundsBehavior:Flickable.StopAtBounds
        highlightFollowsCurrentItem:false
        currentIndex:page.flow.index
        model:page.market.products
        visible:!page.loading && !!count && !page.market.error
        onVisibleChanged:if(visible)Qt.callLater(()=>positionViewAtIndex(currentIndex,GridView.Contain))
        delegate:AbstractButton {
            id:card
            required property var modelData
            required property int index
            readonly property bool marked:!page.inHeader && index===page.flow.index
            width:grid.cellWidth;height:grid.cellHeight
            focusPolicy:Qt.NoFocus
            hoverEnabled:true
            Accessible.name:modelData.name
            Accessible.selected:marked
            onClicked:{page.select(index);page.flow.open("product")}
            HoverHandler {onPointChanged:if(hovered && !grid.moving)page.select(card.index)}
            GameArt {
                id:art
                x:grid.gap/2;y:12*page.u
                width:parent.width-grid.gap;height:width*.57
                game:card.modelData
                scale:card.marked && !SettingsPreferences.accessibility.reduceMotion?1.025:1
                Behavior on scale {NumberAnimation {duration:GameMotion.duration(180);easing.type:Easing.OutCubic}}
            }
            Rectangle {
                anchors.fill:art;anchors.margins:-6*page.u
                radius:art.radius+6*page.u
                color:"transparent";border.color:"white";border.width:Math.max(2,3*page.u)
                opacity:card.marked?1:0
                Behavior on opacity {NumberAnimation {duration:GameMotion.duration(120)}}
            }
            LabelText {
                id:name
                anchors.left:art.left;anchors.top:art.bottom;anchors.topMargin:14*page.u
                width:art.width
                font.weight:Font.DemiBold
                text:card.modelData.name
                wrapMode:Text.Wrap
                maximumLineCount:2
                color:card.marked?"white":"#e0e4eb"
            }
            LabelText {
                anchors.left:art.left;anchors.top:name.bottom;anchors.topMargin:3*page.u
                width:art.width;color:"#adb5c2";font.pixelSize:Math.round(16*page.fontUnit)
                text:card.modelData.installed?I18n.tr("Installed locally"):card.modelData.freeSteam?I18n.tr("Free to play"):
                    card.modelData.favorite?I18n.tr("Wishlist"):""
            }
        }
    }
    Column {
        anchors.centerIn:grid
        visible:!page.loading && (!page.count || !!page.market.error)
        spacing:15*page.u
        LabelText {anchors.horizontalCenter:parent.horizontalCenter;text:page.market.error || page.market.offline?page.market.reason(page.market.error || "network"):I18n.tr("No games found");font.pixelSize:30*page.fontUnit}
        LabelText {anchors.horizontalCenter:parent.horizontalCenter;text:I18n.tr("Try another title or remove the filters.");color:"#b5becc"}
    }
    component Prompt:ControllerPrompt {
        factor:page.u;foreground:"white";actionable:true
        onActivated:page.flow.navigate(action)
    }
    Item {
        id:footer
        anchors.left:bar.left;anchors.right:bar.right
        anchors.bottom:parent.bottom;anchors.bottomMargin:page.height*.04;height:32*page.u
        Row {
            anchors.verticalCenter:parent.verticalCenter;spacing:26*page.u
            Prompt {action:3;caption:I18n.tr("Edit search")}
            Prompt {action:8;caption:I18n.tr("Game options");visible:page.pages<=1 && page.width>940*page.u && !!page.count && !page.inHeader}
            Prompt {action:9;caption:I18n.tr("Previous page");visible:page.pages>1 && page.width>1060*page.u}
            Prompt {action:10;caption:I18n.tr("Next page");visible:page.pages>1 && page.width>1060*page.u}
        }
        Row {
            anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter;spacing:25*page.u
            Prompt {action:1;caption:I18n.tr("Back")}
            Prompt {action:0;prominent:true;caption:page.inHeader?I18n.tr("Select"):I18n.tr("Details")}
        }
    }
}

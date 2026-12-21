pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import qs.services

FocusScope {
    id:shelf
    required property var flow
    readonly property var page:flow.sheet
    readonly property var service:flow.capture
    readonly property var host:flow.host
    readonly property var browser:flow.galleryOnly?host.browser:null
    readonly property var selected:page.selected
    readonly property var clip:selected?.clip || null
    readonly property var rows:page.rows
    readonly property real grid:Math.max(.52,Math.min(width/1600,height/900))
    readonly property real unit:Math.min(1.95,Math.max(.73,grid)*Math.min(1.42,page.prefs.textScale))
    readonly property bool small:width<1250*unit || height<750*unit
    readonly property bool narrow:width<890*unit || height<570*unit
    readonly property bool solid:page.simple
    readonly property real side:width*.058
    readonly property bool prompt:["review","trash","export"].includes(section)
    readonly property var editing:editor.item
    readonly property var trimming:cut.item
    readonly property var options:actions.item
    readonly property bool empty:!rows.length
    readonly property string art:clip?.preview || (selected?.draft?host.entry?.capsule || "":"")
    readonly property bool busy:service.indexing
    readonly property string status:service.galleryError?service.reason(service.galleryError):
        busy?I18n.tr(service.galleryTask==="gallery"?"Loading…":"Saving video…"):confirmation
    property string section:""
    property int region:1
    property int command:0
    property string confirmation:""
    property var target:null
    property string pending:""
    readonly property var controls:[
        {id:"play",icon:clip?"play":"save",label:I18n.tr(clip?"Play":"Finish saving")},
        {id:"filter",icon:"grid",label:filterLabel},
        {id:"options",icon:"more-horizontal",label:I18n.tr("Clip options")}
    ]
    readonly property string filterLabel:flow.galleryFilter===1?I18n.tr("Favorites"):flow.galleryFilter===2?host.activeTitle:I18n.tr("All games")
    readonly property string title:empty?I18n.tr("No captures yet"):selected?.label || ""
    readonly property string summary:empty?I18n.tr("Open Captures during a game to save a replay or start recording."):
        selected?.draft?I18n.tr("Unfinished recording"):[clip?.game,clip?.seconds?service.time(clip.seconds):"",
            clip?.height?clip.height+"p":"",clip?.bytes?host.commerce.format(clip.bytes):""].filter(Boolean).join("  ·  ")
    Accessible.role:Accessible.Pane
    Accessible.name:I18n.tr("My gallery")
    focus:true
    function dateLabel(row) {
        if(!row?.time)return ""
        const date=new Date(row.time*1000)
        const now=new Date()
        const yesterday=new Date(now.getFullYear(),now.getMonth(),now.getDate()-1)
        const day=date.toDateString()===now.toDateString()?I18n.tr("Today"):
            date.toDateString()===yesterday.toDateString()?I18n.tr("Yesterday"):I18n.date(date,"dd MMM")
        return day+", "+GamePresentation.time(date)
    }
    function closeChild() {
        if(busy && service.galleryTask!=="gallery")return true
        if(!section)return false
        if(section==="review"){section="trim";cut.item?.forceActiveFocus();return true}
        if(section==="trash" || section==="rename"){show("options");return true}
        if(section==="copy"){show("export");return true}
        section=""
        target=null
        forceActiveFocus()
        return true
    }
    function show(which) {
        service.galleryError=""
        confirmation=""
        if(which==="trim" && !clip?.seconds) {
            pending="trim"
            if(!service.edit("inspect",clip))pending=""
            return
        }
        if(which==="trim" && clip.seconds<.5){service.galleryError="range";return}
        if(which==="options" || which==="trim" || which==="export")target=clip
        section=which
        if(actions.active && actions.item){
            actions.item.index=0
            if(!prompt)actions.item.forceActiveFocus()
        }
    }
    function select(key) {
        const i=rows.findIndex(row=>row.clip?.key===key)
        page.index=i<0?Math.max(0,Math.min(page.index,rows.length-1)):i
    }
    function operate(key) {
        if(busy)return
        if(key==="back"){closeChild();return}
        if(key==="play") {page.command(page.index,0);return}
        if(key==="filter"){
            const id=clip?.key
            const modes=[0]
            if(service.clips.some(c=>c.favorite))modes.push(1)
            if(service.clips.some(c=>c.game===host.activeTitle) && service.clips.some(c=>c.game!==host.activeTitle))modes.push(2)
            if(modes.length===1)return
            flow.galleryFilter=modes[(modes.indexOf(flow.galleryFilter)+1)%modes.length]
            select(id)
            return
        }
        if(key==="all"){flow.galleryFilter=0;closeChild();return}
        if(!clip)return
        if(key==="favorite")service.edit(key,target || clip,{favorite:!clip.favorite})
        else if(key==="remove" && section==="trash")service.edit("trash",target,{confirmed:true})
        else if(key==="saveCut" && section==="review")service.edit("trim",target,{start:trimming.begin,end:trimming.finish})
        else if(key==="copy")show("export")
        else if(key==="directory")show("copy")
        else if(["trash","options","rename","trim","review"].includes(key))show(key)
    }
    function navigate(code) {
        if(browser && !busy && !editor.active && !chooser.active && !actions.active && !cut.active &&
           head.navigate(code,region===0 || empty))return
        if(code===1){flow.back();return}
        if(busy)return
        if(editor.active){editing?.navigate(code);return}
        if(chooser.active){chooser.item?.navigate(code);return}
        if(actions.active){options?.navigate(code);return}
        if(cut.active){trimming?.navigate(code);return}
        if(browser && (code===9 || code===10)){switchTab(code===9?2:4);return}
        if(code===4 && hasFilter){operate("filter");return}
        if(empty) {
            if(code===0){
                if(service.galleryError)service.refresh()
                else if(flow.galleryFilter)flow.galleryFilter=0
                else flow.back()
            }
            return
        }
        if(code===2 && clip)operate("trim")
        else if(code===3 && clip)operate("copy")
        else if(code===6 && clip)operate("options")
        else if(code===11){region=0;command=0}
        else if(code===12)region=1
        else if(code===0)operate(region===1?"play":controls[command].id)
        else if(code===13 || code===14) {
            const step=code===13?-1:1
            if(region===1)page.index=Math.max(0,Math.min(rows.length-1,page.index+step))
            else {
                const last=clip?2:1
                let next=command+step
                if(next===1 && !hasFilter)next+=step
                command=Math.max(0,Math.min(clip?last:hasFilter?1:0,next))
            }
        }
    }
    readonly property bool hasFilter:flow.galleryFilter>0 || service.clips.some(c=>c.favorite) ||
        (!!host.activeTitle && service.clips.some(c=>c.game===host.activeTitle) && service.clips.some(c=>c.game!==host.activeTitle))
    function switchTab(index){
        if(!browser)return
        const library=browser
        service.dismiss()
        library.changeTab(index)
    }
    Keys.onPressed:e=>{
        Controllers.method="keyboard"
        let code=[Qt.Key_Return,Qt.Key_Escape,Qt.Key_F,Qt.Key_S,Qt.Key_Tab,Qt.Key_F1,Qt.Key_Menu,
            Qt.Key_O,Qt.Key_I,Qt.Key_Q,Qt.Key_E,Qt.Key_Up,Qt.Key_Down,Qt.Key_Left,Qt.Key_Right].indexOf(e.key)
        if(e.key===Qt.Key_Enter || e.key===Qt.Key_Space)code=0
        if(e.key===Qt.Key_X)code=2
        if(e.key===Qt.Key_Y)code=3
        if(code!==-1 && (code>=11 || !e.isAutoRepeat))navigate(code)
        e.accepted=true
    }
    Component.onCompleted:forceActiveFocus()
    Connections {
        target:shelf.service
        function onLibraryUpdated(operation) {
            if(operation==="gallery")return
            const saved=shelf.service.editedKey
            if(shelf.empty || operation==="trim")shelf.flow.galleryFilter=0
            shelf.select(saved)
            shelf.section=""
            shelf.target=null
            if(operation==="inspect" && shelf.pending==="trim"){
                shelf.pending=""
                if(shelf.clip?.key===saved)shelf.show("trim")
                return
            }
            shelf.pending=""
            shelf.confirmation=shelf.service.galleryWarning ? I18n.tr("Clip moved to Trash. Some related files could not be moved."):I18n.tr(({copy:"Copy saved",rename:"Clip renamed",favorite:shelf.clip?.favorite?"Added to favorites":"Removed from favorites",
                trash:"Clip moved to Trash",trim:"Clip saved"})[operation] || "Clip saved")
            shelf.region=1
            shelf.forceActiveFocus()
            settle.restart()
        }
    }
    Timer {id:settle;interval:3200;onTriggered:shelf.confirmation=""}
    component Label:Text {
        property real px:20
        font.family:"SF Pro Text"
        font.pixelSize:Math.round(px*shelf.unit)
        font.weight:Font.Medium
        elide:Text.ElideRight
        color:"#f6f8ff"
        textFormat:Text.PlainText
    }
    component Hint:ControllerPrompt {
        foreground:"white"
        factor:shelf.unit*1.26
        actionable:true
        onActivated:shelf.navigate(action)
    }
    Item {
        id:main
        anchors.fill:parent
        visible:!shelf.section
        GameSceneBackground {
            id:scene
            motion:GameMotion.duration(1)>0
            picture:GameImages.enabled?shelf.art:""
            end:1;mass:1;leftEdge:.83
            Rectangle {
                anchors.fill:parent
                gradient:Gradient {
                    GradientStop {position:0;color:"#79060a12"}
                    GradientStop {position:.32;color:"#14060a12"}
                    GradientStop {position:.5;color:"#65060a12"}
                    GradientStop {position:.83;color:"#f3070a10"}
                    GradientStop {position:1;color:"#ff080a0e"}
                }
            }
        }
        GameHeader {
            id:head
            scene:scene
            x:shelf.side;y:39*shelf.grid;width:parent.width-2*x
            height:implicitHeight
            tabs:shelf.browser?.tabs || []
            current:3
            community:shelf.host.community
            factor:shelf.unit*1.08
            ink:"white"
            solid:true
            playing:!!shelf.browser?.playing
            runningEntry:shelf.browser?.runningEntry || null
            runningTitle:shelf.browser?.runningTitle || ""
            runningCount:shelf.host.running.games.length
            downloading:shelf.host.commerce.working.length
            seeking:false
            onChange:i=>shelf.switchTab(i)
            onCycle:next=>shelf.switchTab(next?4:2)
            onSettings:if(shelf.browser){const start=shelf.browser;shelf.service.dismiss();start.go(4)}
            onFindGames:if(shelf.browser){shelf.service.dismiss();shelf.host.audio.open("find")}
            onDownloads:{shelf.flow.back();shelf.host.commerce.open("downloads")}
            onResume:if(shelf.browser){shelf.service.dismiss();shelf.host.running.manage()}
            onSocial:{shelf.flow.back();shelf.host.community.open("me")}
        }
        Column {
            id:hero
            x:shelf.side
            width:parent.width-2*x
            y:Math.max(head.y+head.height+9*shelf.grid,(head.y+head.height+(shelf.empty?parent.height*.87:sectionHeading.y)-height)*.5+(shelf.small?0:14*shelf.grid))
            spacing:Math.round((shelf.narrow?9:shelf.small?15:29)*shelf.grid)
            Row {
                visible:!shelf.narrow || shelf.empty
                spacing:9*shelf.grid
                GameSymbol {iconName:shelf.clip?.favorite?"star":"video";size:Math.round(24*shelf.unit);anchors.verticalCenter:parent.verticalCenter}
                Label {text:shelf.status || I18n.tr("Recent captures");width:Math.min(implicitWidth,hero.width-50*shelf.unit);px:19}
            }
            Label {
                width:parent.width*.92
                text:shelf.title
                font.family:"SF Pro Display"
                font.weight:Font.DemiBold
                font.letterSpacing:-1.45*shelf.grid
                px:shelf.narrow?30:shelf.small?41:62
            }
            Label {
                width:parent.width
                visible:!!text
                text:shelf.narrow && shelf.status?shelf.status:shelf.summary
                px:shelf.small?16:21
                color:"#e2e5ed"
            }
            Row {
                spacing:15*shelf.grid
                GamePlayButton {
                    scene:scene
                    solid:true
                    factor:shelf.unit*(shelf.small?.91:1.06)
                    enabled:!shelf.busy
                    focusPolicy:Qt.NoFocus
                    symbol:shelf.empty?"back":shelf.clip?"play":"save"
                    marked:!head.cursor && (shelf.empty || (!shelf.region && !shelf.command))
                    text:shelf.empty?I18n.tr(shelf.service.galleryError?"Retry":shelf.flow.galleryFilter?"All games":"Back"):shelf.controls[0].label
                    onClicked:if(shelf.empty)shelf.navigate(0);else shelf.operate("play")
                }
                Repeater {
                    model:shelf.controls.slice(1)
                    delegate:Button {
                        id:button
                        required property int index
                        required property var modelData
                        visible:!shelf.empty && (index===1?!!shelf.clip:shelf.hasFilter)
                        enabled:!shelf.busy
                        text:modelData.label
                        Accessible.name:text
                        height:Math.round(57*shelf.unit*(shelf.small?.91:1.06))
                        width:index===1?height:Math.min(318*shelf.unit,group.implicitWidth+46*shelf.unit)
                        focusPolicy:Qt.NoFocus
                        padding:0
                        background:Rectangle {
                            radius:height/2
                            color:shelf.solid?"#34404c":button.hovered?"#4affffff":"#28ffffff"
                            border.color:!shelf.region && shelf.command===button.index+1?"white":"#32ffffff"
                            border.width:!shelf.region && shelf.command===button.index+1?2*shelf.unit:1
                        }
                        contentItem:Item {
                            Row {
                                id:group
                                anchors.centerIn:parent
                                spacing:10*shelf.grid
                                GameSymbol {anchors.verticalCenter:parent.verticalCenter;iconName:button.modelData.icon;size:Math.round(24*shelf.unit)}
                                Label {visible:button.index===0;width:Math.min(implicitWidth,210*shelf.unit);text:button.text;px:19;anchors.verticalCenter:parent.verticalCenter}
                            }
                        }
                        onClicked:shelf.operate(modelData.id)
                    }
                }
            }
        }
        Label {
            id:sectionHeading
            visible:!shelf.empty
            x:shelf.side
            y:rail.y-height-20*shelf.grid
            text:shelf.flow.galleryFilter?shelf.filterLabel:I18n.tr("My gallery")
            width:Math.min(implicitWidth,parent.width-2*x)
            px:shelf.small?22:28
            font.family:"SF Pro Display"
            font.weight:Font.DemiBold
        }
        ListView {
            id:rail
            x:shelf.side-8*shelf.grid
            width:parent.width-2*x
            height:tile*9/16+(shelf.narrow?42:69)*shelf.unit+20*shelf.grid
            readonly property int columns:shelf.narrow?3:4
            readonly property real gap:Math.round(22*shelf.grid)
            readonly property real tile:(width-16*shelf.grid-gap*(columns-1))/columns
            y:bottom.y-height-12*shelf.grid
            visible:!shelf.empty
            spacing:gap
            orientation:ListView.Horizontal
            clip:true
            boundsBehavior:Flickable.StopAtBounds
            model:shelf.rows.length
            currentIndex:shelf.page.index
            highlightMoveDuration:GameMotion.duration(260)
            highlightMoveVelocity:-1
            delegate:Item {
                id:tile
                required property int index
                readonly property var dataRow:shelf.rows[index]
                readonly property bool chosen:shelf.region===1 && rail.currentIndex===index
                width:rail.tile
                height:rail.height
                Accessible.role:Accessible.Button
                Accessible.name:[dataRow?.label,dataRow?.detail].filter(Boolean).join(", ")
                Accessible.selected:chosen
                Accessible.onPressAction:{shelf.page.index=index;shelf.operate("play")}
                HoverHandler {id:hover;onPointChanged:if(hovered && !rail.moving && !shelf.busy){shelf.region=1;shelf.page.index=tile.index}}
                TapHandler {onTapped:{shelf.page.index=tile.index;shelf.operate("play")}}
                GameCover {
                    id:thumbnail
                    x:8*shelf.grid;y:9*shelf.grid
                    width:parent.width
                    height:width*9/16
                    symbol:tile.dataRow?.draft?"save":"video"
                    picture:tile.dataRow?.clip?.preview || ""
                    radius:Math.round(17*shelf.grid)
                    pixels:Math.round(width*1.2)
                    Rectangle {
                        anchors {right:parent.right;bottom:parent.bottom;margins:11*shelf.grid}
                        visible:!!tile.dataRow?.clip?.seconds
                        width:length.implicitWidth+24*shelf.grid
                        height:length.implicitHeight+10*shelf.grid
                        radius:height/2
                        color:"#d6080c15"
                        Label {
                            id:length
                            anchors.centerIn:parent
                            text:shelf.service.time(tile.dataRow?.clip?.seconds || 0)
                            px:16
                        }
                    }
                    GameSymbol {
                        visible:!!tile.dataRow?.clip?.favorite
                        x:12*shelf.grid;y:x
                        iconName:"star"
                        foreground:"#ffe396"
                        size:23*shelf.unit
                    }
                    Rectangle {
                        anchors.fill:parent;anchors.margins:-6*shelf.grid
                        radius:parent.radius+4*shelf.grid
                        color:"transparent"
                        border.width:tile.chosen?Math.max(2,3*shelf.grid):0
                        border.color:"#ffffff"
                        opacity:tile.chosen?1:0
                        Behavior on opacity {NumberAnimation {duration:GameMotion.duration(190)}}
                    }
                }
                Label {
                    id:name
                    width:parent.width-8*shelf.grid
                    x:8*shelf.grid
                    y:thumbnail.y+thumbnail.height+16*shelf.grid
                    px:shelf.small?17:21
                    font.weight:Font.DemiBold
                    text:tile.dataRow?.clip?.game || tile.dataRow?.label || ""
                }
                Label {
                    visible:!shelf.narrow
                    x:name.x; width:name.width
                    y:name.y+name.height+4*shelf.grid
                    text:tile.dataRow?.clip?shelf.dateLabel(tile.dataRow.clip):tile.dataRow?.detail || ""
                    px:15;color:"#cdd4dd"
                }
            }
        }
        Row {
            id:bottom
            anchors {right:parent.right;rightMargin:shelf.side;bottom:parent.bottom;bottomMargin:46*shelf.grid}
            spacing:30*shelf.grid
            Hint {action:1;caption:I18n.tr("Back")}
            Hint {
                action:0;prominent:true
                visible:!shelf.empty && !shelf.busy
                caption:head.cursor?I18n.tr("Select"):shelf.region===1?shelf.controls[0].label:shelf.controls[shelf.command].label
            }
        }
        RowLayout {
            visible:!!shelf.clip && !shelf.busy
            x:shelf.side
            width:Math.max(0,Math.min(implicitWidth,bottom.x-x-12))
            anchors.verticalCenter:bottom.verticalCenter
            spacing:30*shelf.grid
            Hint {action:2;caption:I18n.tr("Trim clip")}
            Hint {action:3;visible:!shelf.narrow;caption:I18n.tr("Save a copy")}
            Hint {action:6;caption:I18n.tr("Clip options")}
        }
    }
    Loader {
        id:cut
        active:shelf.section==="trim" || shelf.section==="review"
        visible:shelf.section==="trim"
        focus:visible
        anchors.fill:parent
        sourceComponent:GameTrim {shelf:main.parent}
    }
    Loader {
        id:actions
        active:shelf.section==="options" || shelf.prompt
        anchors.fill:parent
        focus:active
        sourceComponent:GameSheet {
            id:dialog
            full:true;cinematic:true
            visible:!shelf.prompt
            breadcrumb:I18n.tr("Captures")
            statusText:shelf.target?.game || ""
            landscape:shelf.target?.preview || ""
            artwork:landscape
            symbol:"video"
            title:I18n.tr(({trash:"Delete clip?",review:"Save this trim?",export:"Export clip"})[shelf.section] || "Clip options")
            description:shelf.status || (shelf.section==="export"?I18n.tr("Choose a folder for the copy. The original will stay in the gallery."):shelf.section==="trash"?I18n.tr("Only this clip moves to the Trash. Exported copies stay in their folders."):
                shelf.section==="review"?I18n.tr("The new clip lasts %1. Your original will stay in the gallery.").arg(shelf.trimming?.lengthText || ""):
                shelf.target?.title || "")
            busy:shelf.busy
            rows:{
                const back={id:"back",icon:"back",label:I18n.tr("Cancel")}
                if(shelf.section==="trash")return [back,{id:"remove",icon:"trash",label:I18n.tr("Move to Trash"),tint:"#ffb3ab"}]
                if(shelf.section==="review")return [{id:"saveCut",icon:"check",label:I18n.tr("Save copy")},{id:"back",label:I18n.tr("Continue editing")}]
                if(shelf.section==="export")return [{id:"directory",icon:"folder",label:I18n.tr("Choose folder")},back]
                return [{id:"rename",icon:"edit",label:I18n.tr("Rename clip")},
                    {id:"favorite",icon:"star",label:I18n.tr(shelf.target?.favorite?"Remove favorite":"Favorite")},
                    {id:"trim",icon:"video",label:I18n.tr("Trim clip")},
                    {id:"copy",icon:"copy",label:I18n.tr("Save a copy")},
                    {id:"trash",icon:"trash",label:I18n.tr("Delete clip"),tint:"#ffb3ab"}]
            }
            onChoose:key=>shelf.operate(key)
            onDismissed:shelf.flow.back()
        }
    }
    Loader {
        active:shelf.prompt && !!shelf.options
        anchors.fill:parent
        focus:active
        sourceComponent:GameClipPrompt {flow:shelf}
    }
    Loader {
        id:editor
        active:shelf.section==="rename"
        focus:active
        anchors.fill:parent
        sourceComponent:GameTextEntry {
            title:shelf.status || I18n.tr("Clip name")
            inset:true
            context:I18n.tr("Captures")
            scene:shelf.target?.preview || GameImages.landscape(shelf.host.entry)
            fieldIcon:"edit"
            acceptLabel:I18n.tr("Save")
            initial:shelf.target?.title || ""
            limit:72
            onAccepted:value=>{if(!shelf.busy)shelf.service.edit("rename",shelf.target,{label:value})}
            onCanceled:shelf.flow.back()
        }
    }
    Loader {
        id:chooser
        active:shelf.section==="copy"
        focus:active
        anchors.fill:parent
        sourceComponent:ControllerFilePicker {
            consoleMode:true
            kind:"folder"
            title:shelf.status || I18n.tr("Save a copy")
            onAccepted:value=>{if(!shelf.busy)shelf.service.edit("copy",shelf.target,{directory:value})}
            onCanceled:shelf.flow.back()
        }
    }
}

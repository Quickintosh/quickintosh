pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// Local assets only. A selection is copied into private storage so that it
// survives removal of a game or clearing its cover cache.
FocusScope {
    id:gallery
    required property var hub
    required property real factor
    readonly property var page:hub.sheet
    readonly property var profile:hub.person
    readonly property bool wide:hub.mode==="background"
    readonly property int columns:wide?3:4
    readonly property var actions:page.rows.filter(r=>!r.id.startsWith("avatar:"))
    readonly property var tiles:{
        const games=hub.community.host.browser?.games || []
        let options=[]
        for(const game of games){
            if(game.hidden || game.media)continue
            const image=game.stills?.[wide?1:0] || game.banner || game.capsule
            if(typeof image==="string" && image.startsWith("file:") && !options.some(item=>item.image===image))
                options.push({image:image,label:game.name})
            if(options.length>=columns*3)break
        }
        if(!wide)for(const row of page.rows)if(row.avatar)options.push({icon:row.avatar,label:row.label,id:row.id})
        return options
    }
    property int choice:-1
    readonly property bool selecting:choice>=0 && choice<tiles.length
    readonly property var selected:tiles[choice]
    readonly property string candidate:selected?.image || ""
    readonly property string selectedIcon:selected?.icon || ""
    readonly property real space:Math.min(26*factor,width*.038)
    readonly property real slot:Math.min((width-2*space)/columns,(height-controls.height-2*space)/3*(wide?1.68:1))
    readonly property real row:Math.max(1,wide?slot*.59:slot)
    function useTile(i) {
        const item=tiles[i]
        if(!item || hub.community.busy)return
        choice=i
        if(item.id){hub.press(item.id);return}
        hub.submit(wide?"background":"portrait",item.image)
    }
    function navigate(code) {
        if(code===0){
            if(selecting)useTile(choice)
            else if(actions[page.index])hub.press(actions[page.index].id)
            return
        }
        if(code===1){hub.back();return}
        if(!selecting){
            if(code===11 && tiles.length)choice=Math.max(0,tiles.length-Math.min(columns,tiles.length))
            if(code===12 && tiles.length)choice=0
            if((code===13 || code===14) && actions.length>1)page.index=page.index===0?1:0
        } else if(code===11 || code===12){
            const next=choice+(code===11?-columns:columns)
            if(next<0 || next>=tiles.length){choice=-1;page.index=0}
            else choice=next
        } else if(code===13 || code===14){
            choice=(choice+tiles.length+(code===13?-1:1))%tiles.length
        } else if(code===9 || code===10){
            choice=Math.max(0,Math.min(tiles.length-1,choice+(code===9?-1:1)*columns*3))
        }
    }
    onWideChanged:choice=-1
    onTilesChanged:if(choice>=tiles.length)choice=-1
    GridView {
        id:images
        width:parent.width
        height:Math.max(0,Math.min(3*cellHeight,controls.y-gallery.space*.7))
        cellWidth:Math.max(1,Math.floor(width/gallery.columns))
        cellHeight:gallery.row
        clip:true
        boundsBehavior:Flickable.StopAtBounds
        highlightMoveDuration:GameMotion.duration(230)
        model:gallery.tiles
        currentIndex:gallery.choice
        onCurrentIndexChanged:if(currentIndex>=0)positionViewAtIndex(currentIndex,GridView.Contain)
        delegate:Item {
            id:tile
            required property int index
            required property var modelData
            readonly property bool chosen:index===gallery.choice
            width:images.cellWidth
            height:images.cellHeight
            Accessible.name:modelData.label
            Accessible.role:Accessible.Button
            Accessible.selected:chosen
            Accessible.onPressAction:gallery.useTile(index)
            TapHandler {onTapped:gallery.useTile(tile.index)}
            HoverHandler {id:hover;cursorShape:Qt.PointingHandCursor}
            Loader {
                id:frame
                anchors.centerIn:parent
                width:Math.max(1,gallery.slot*.84)
                height:gallery.wide?width*9/16:width
                sourceComponent:tile.modelData.icon?badge:photo
                Component {id:badge;GameAvatar {icon:tile.modelData.icon || "game"}}
                Component {
                    id:photo
                    GameCover {
                        picture:tile.modelData.image || ""
                        symbol:"image"
                        radius:gallery.wide?width*.08:width/2
                        pixels:Math.min(512,Math.max(128,Math.round(width*1.5)))
                    }
                }
            }
            Rectangle {
                anchors.fill:frame
                anchors.margins:-Math.min(7*gallery.factor,frame.height*.064)
                radius:gallery.wide?width*.09:width/2
                color:"transparent"
                border.width:tile.chosen?Math.max(2,3*gallery.factor):1
                border.color:tile.chosen?"white":hover.hovered?"#9effffff":"transparent"
            }
        }
    }
    Row {
        id:controls
        y:Math.min(3*gallery.row+gallery.space,parent.height-height-8*gallery.factor)
        x:gallery.space*.5
        spacing:16*gallery.factor
        Repeater {
            model:gallery.actions
            Rectangle {
                id:button
                required property var modelData
                required property int index
                readonly property bool chosen:!gallery.selecting && gallery.page.index===index
                radius:height/2
                height:Math.round(56*gallery.factor)
                width:Math.min((gallery.width-gallery.space*1.5-(gallery.actions.length-1)*controls.spacing)/Math.max(1,gallery.actions.length),
                               text.implicitWidth+82*gallery.factor)
                color:chosen?"#32ffffff":"#18ffffff"
                border.color:chosen?"white":"#29ffffff"
                border.width:chosen?2:1
                Accessible.name:modelData.label
                Accessible.role:Accessible.Button
                Accessible.selected:chosen
                Accessible.onPressAction:gallery.hub.press(modelData.id)
                TapHandler {onTapped:{gallery.choice=-1;gallery.page.index=button.index;gallery.hub.press(button.modelData.id)}}
                GameSymbol {
                    anchors.left:parent.left;anchors.leftMargin:20*gallery.factor;anchors.verticalCenter:parent.verticalCenter
                    iconName:button.modelData.icon || "folder"
                    size:Math.round(21*gallery.factor)
                }
                Text {
                    id:text
                    anchors.verticalCenter:parent.verticalCenter
                    x:54*gallery.factor
                    width:Math.max(0,parent.width-x-20*gallery.factor)
                    text:button.modelData.label
                    font.pixelSize:Math.round(20*gallery.factor)
                    color:"white"
                    elide:Text.ElideRight
                    textFormat:Text.PlainText
                }
            }
        }
    }
}

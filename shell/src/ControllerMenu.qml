pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.services
import qs.components
import qs.components.glass

FocusScope {
    id: menu
    property int position: 0
    readonly property bool radial: Controllers.quickMenu==="radial" && width>=550 && height>=480
    readonly property real factor: SettingsPreferences.accessibility.textScale
    readonly property int rowHeight: Math.round(48*factor)
    readonly property real diameter: Math.min(width-36,height-70,500*factor)
    readonly property var entries: [
        ["library","QuickGaming","games"],["controlCenter","Control Center","controlcenter"],
        ["spotlight","Spotlight","spotlight"],["notifications","Notifications","notifications"],
        ["dock","Dock","desktop"],["controllers","Game Controllers","game"],
        ["launchpad","Launchpad","launchpad"],["more","More","add"],
        ["switcher","App switcher","compositor"],["windows","Window switcher","displays"],
        ["island","Dynamic Island","island"],["menus","Application menus","menubar"],
        ["widgets","Widgets","widgets"],["gallery","Edit Widgets","appearance"],
        ["system","System menu","about"],["settings","Settings","general"]
    ]
    readonly property bool contrast:SettingsPreferences.accessibility.increaseContrast
    readonly property bool solid:contrast || SettingsPreferences.accessibility.reduceTransparency || Theme.gameMode
    readonly property int group: Math.floor(position/8)
    signal chosen(string name)
    function choose(index) {
        const item=entries[index]
        if(!item) return
        if(item[0]==="more") position=group?0:8
        else chosen(item[0])
    }
    function navigate(code) {
        if(code===1 || code===5 || code===109 || code===111) {Controllers.quickMenu="";return}
        if(code===0) {choose(position);return}
        if(code===9 || code===10) {
            position=(position+8)%16
            if(!radial && position===7)position=6
            return
        }
        if(code<11 || code>14) return
        if(radial) {
            const target=[0,4,6,2][code-11]
            const index=position%8
            const delta=(target+8-index)%8
            // Opposite directions cross the wheel. Perpendicular presses
            // advance one sector, including the four diagonal sectors.
            const step=delta===0 ? 0 : delta===4 ? 4 : delta<4 ? 1 : -1
            position=8*group+(index+step+8)%8
        } else {
            position=(position+(code===11 || code===13?15:1))%16
            if(position===7) position=code===11 || code===13?6:8
        }
    }
    Connections {
        target:Controllers
        function onMenuAction(code) { menu.navigate(code) }
    }
    Keys.onPressed: event=>{
        const code=({[Qt.Key_Escape]:1,[Qt.Key_Return]:0,[Qt.Key_Enter]:0,[Qt.Key_Up]:11,
            [Qt.Key_Down]:12,[Qt.Key_Left]:13,[Qt.Key_Right]:14,[Qt.Key_Tab]:10})[event.key]
        if(code!==undefined) {Controllers.method="keyboard";navigate(code);event.accepted=true}
    }
    Rectangle {
        anchors.fill:parent
        color:"#60000000"
        MouseArea {anchors.fill:parent;onClicked:Controllers.quickMenu=""}
    }
    Rectangle {
        id:glass
        anchors.centerIn:parent
        width:menu.radial?menu.diameter:Math.min(menu.width-24,400*menu.factor)
        height:menu.radial ? width : Math.max(1,Math.min(menu.height-38,
            30+Math.min(15,Math.max(1,Math.floor((menu.height-68)/(menu.rowHeight+2))))*(menu.rowHeight+2)))
        radius:menu.radial?width/2:26
        color:menu.solid ? Theme.window : Qt.alpha(Theme.window,.88)
        GalleryMaterial {
            anchors.fill:parent
            radius:glass.radius
            visible:!menu.solid
            tintAlpha:Theme.isLight ? .78:.45
            fallback:Theme.window
        }
        border.width:1
        border.color:menu.contrast ? Theme.textSecondary : Theme.panelRim
        HoverHandler { onPointChanged: Controllers.method="pointer" }
        component Entry: AbstractButton {
            id: button
            required property int entryIndex
            required property bool compact
            readonly property bool selected: menu.position===entryIndex
            readonly property var item:menu.entries[entryIndex]
            text:I18n.tr(item[1])
            hoverEnabled:true
            onClicked:menu.choose(entryIndex)
            onHoveredChanged:if(hovered && menu.radial && Controllers.method==="pointer")menu.position=entryIndex
            Accessible.name:text
            Accessible.selected:selected
            readonly property color ink:selected && !compact ? (Theme.luma(Theme.accent)>.46?"#11121a":"white"):Theme.textPrimary
            background:Rectangle {
                radius:button.compact?height/2:12
                border.width:button.selected && button.compact ? 3:1
                border.color:button.selected ? (button.compact ? Theme.textPrimary:Theme.accent) : menu.contrast ? Theme.textSecondary : Qt.alpha(Theme.textPrimary,.08)
                color:button.selected ? (button.compact ? Qt.alpha(Theme.textPrimary,.2):Theme.accent) : Qt.alpha(Theme.textPrimary,button.hovered?.14:button.compact?.07:.025)
                Behavior on color { ColorAnimation{duration:ShellMotion.duration(130)} }
            }
            contentItem:Item {
                Rectangle {
                    visible:icon.mono
                    width:icon.width
                    height:width
                    x:icon.x
                    radius:width*.25
                    anchors.verticalCenter:parent.verticalCenter
                    color:button.item[2]==="add" ? "#656973":"#8361e2"
                }
                Image {
                    id:icon
                    readonly property bool mono:["game","add"].includes(button.item[2])
                    visible:!mono
                    width:button.compact ? Math.round(Math.min(button.width*.55,64)) : Math.round(30*menu.factor)
                    height:width
                    source:visible ? Quickshell.shellDir+"/assets/icons/settings-png/"+button.item[2]+".png":""
                    sourceSize: Qt.size(128,128)
                    fillMode: Image.PreserveAspectFit
                    anchors.verticalCenter:parent.verticalCenter
                    x:button.compact ? (parent.width-width)/2 : 12
                }
                GalleryPngIcon {
                    visible:icon.mono
                    iconName:button.item[2]==="add" ? "plus" : "game"
                    size:Math.round(icon.width*.77)
                    x:icon.x+(icon.width-width)/2
                    anchors.verticalCenter:parent.verticalCenter
                    foreground:"white"
                }
                Text {
                    visible:!button.compact
                    anchors.verticalCenter:parent.verticalCenter
                    x:icon.x+icon.width+14
                    width:Math.max(1,parent.width-x-12)
                    maximumLineCount:button.compact?2:1
                    font.family:"SF Pro Text"
                    font.pixelSize: Math.round(15*menu.factor)
                    font.weight:Font.DemiBold
                    color:button.ink
                    horizontalAlignment:Text.AlignLeft
                    text:button.text
                    wrapMode:Text.Wrap
                    elide:Text.ElideRight
                }
            }
        }
        Repeater {
            model:menu.radial?8:0
            Entry {
                required property int index
                property real angle:(index*45-90)*Math.PI/180
                entryIndex:menu.group*8+index
                compact:true
                width:menu.diameter*.235;height:width
                x:(glass.width-width)/2+Math.cos(angle)*menu.diameter*.35
                y:(glass.height-height)/2+Math.sin(angle)*menu.diameter*.35
                scale:selected && !SettingsPreferences.accessibility.reduceMotion?1.065:1
                Behavior on scale { NumberAnimation {duration:ShellMotion.duration(125);easing.type:Easing.OutCubic} }
            }
        }
        ColumnLayout {
            visible:menu.radial
            anchors.centerIn:parent
            width:glass.width*.39
            spacing:14
            Text {
                Layout.fillWidth:true
                text:I18n.tr(menu.entries[menu.position][1])
                font.family:"SF Pro Display"
                font.pixelSize: Math.round(Math.min(24*menu.factor,menu.diameter/20))
                font.weight:Font.Bold
                color:Theme.textPrimary
                fontSizeMode:Text.Fit
                minimumPixelSize:13
                wrapMode:Text.WordWrap
                maximumLineCount:3
                horizontalAlignment:Text.AlignHCenter
            }
            RowLayout {
                Layout.alignment:Qt.AlignHCenter
                ControllerPrompt {action:9;caption:""; TapHandler{onTapped:menu.navigate(9)}}
                Text {text:(menu.group+1)+" / 2";font.family:"SF Pro Text";font.pixelSize:Math.round(13*menu.factor);color:Theme.textSecondary}
                ControllerPrompt {action:10;caption:"";TapHandler{onTapped:menu.navigate(10)}}
            }
        }
        ListView {
            visible:!menu.radial
            anchors.fill:parent
            anchors.margins:16
            spacing:2
            clip:true
            currentIndex:menu.position-(menu.position>=7 ? 1:0)
            snapMode:ListView.SnapToItem
            boundsBehavior:Flickable.StopAtBounds
            ScrollBar.vertical:ScrollBar {policy:ScrollBar.AsNeeded}
            highlightMoveDuration:ShellMotion.duration(140)
            model:menu.radial ? 0:menu.entries.length-1
            delegate:Entry {
                required property int index
                entryIndex:index>=7 ? index+1:index
                width:ListView.view.width
                height:menu.rowHeight
                compact:false
            }
        }
    }
}

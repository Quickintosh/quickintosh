pragma ComponentBehavior: Bound
import QtQuick

Window {
    id: root
    Fixture { id: sample }
    readonly property var albumData: sample.data
    width: albumData.width
    height: albumData.height
    visible: true
    color: "#080b10"
    flags: Qt.FramelessWindowHint
    Repeater {
        model: ["displayRegular","displayMedium","displaySemibold","displayBold","textRegular","textMedium","textSemibold","textBold","icons"]
        Item {
            id: fontEntry
            required property string modelData
            FontLoader { source: root.albumData[fontEntry.modelData] }
        }
    }
    property int index: 0
    readonly property bool motionEnabled:scene.motion
    SessionDemo {
        id:demo
        art:root.albumData.art
        name:root.albumData.scenes[root.index]
        touring:root.albumData.tour
        cards:root.albumData.cards
    }
    ConsoleStage {
        id: scene
        anchors.fill: parent
        resourcesModel: root.albumData
        model:demo.current
        onCommand:(action,index)=>demo.press(action,index)
        Keys.onPressed:event=>{
            const bindings={[Qt.Key_Left]:"left",[Qt.Key_Right]:"right",[Qt.Key_Up]:"up",[Qt.Key_Down]:"down",
                [Qt.Key_Return]:"ok",[Qt.Key_Enter]:"ok",[Qt.Key_Escape]:"back",[Qt.Key_Y]:"y",
                [Qt.Key_C]:"capture",[Qt.Key_R]:"replay",[Qt.Key_X]:"x",[Qt.Key_Q]:"prev",[Qt.Key_E]:"next",[Qt.Key_F1]:"guide",[Qt.Key_Home]:"home"}
            const action=bindings[event.key]
            if(!action)return
            event.accepted=true
            if(!event.isAutoRepeat||["left","right","up","down"].includes(action))demo.press(action)
        }
        whiteTest: root.albumData.scenes[root.index].endsWith("-white")
        motion: root.albumData.live || root.albumData.tour
        focus: true
    }
    function inspect(item) {
        if (!item || !item.visible) return
        if (item instanceof Symbol && item.name && !item.text)console.error("Missing symbol",root.albumData.scenes[root.index],item.name)
        if (item instanceof Loader && item.active && item.status!==Loader.Ready) {
            console.error("Erro ao carregar", root.albumData.scenes[root.index], item.source, item.status)
            Qt.exit(2)
        }
        for (let i=0; i<item.children.length; i++) inspect(item.children[i])
    }
    Timer {
        id: settle
        interval: root.albumData.live?1260:root.index===0 ? 390 : 145
        running: !root.albumData.tour
        onTriggered: {
            root.inspect(scene)
            scene.grabToImage(result=>{
            const name = root.albumData.scenes[root.index]
            if (!result.saveToFile(root.albumData.out+"/"+name+".png")) Qt.exit(1)
            else if (root.index+1===root.albumData.scenes.length) Qt.quit()
            else { root.index++; settle.restart() }
            })
        }
    }
}

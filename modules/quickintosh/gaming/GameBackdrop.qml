pragma ComponentBehavior: Bound
import QtQuick
import qs.services

Rectangle {
    id: back
    required property var game
    required property bool immersive
    required property bool artwork
    property bool previewEnabled: false
    property bool browsing: false
    readonly property real depth: browsing ? .62 : .805
    readonly property real mass: browsing ? .85 : .72
    readonly property real shadow: videoPlaying ? .94 : browsing ? .76 : .57
    readonly property var preferences: SettingsPreferences.accessibility
    readonly property bool videoPlaying: !!movie.item?.showing
    readonly property bool videoLoaded:movie.active || !!movie.item
    readonly property string film: visible && immersive && previewEnabled && preferences.gamingVideos &&
        !preferences.reduceMotion && !Controllers.protectedGame && game?.video ? game.video : ""
    property string currentFilm: ""
    readonly property string selection: (game?.uid || "") + "|" + film
    function resetVideo() {
        settle.stop()
        currentFilm = ""
        if (film) settle.restart()
    }
    onSelectionChanged: resetVideo()
    Timer {
        id: settle
        interval: Math.max(600, Math.min(10000, back.preferences.gamingPreviewDelay))
        onTriggered: back.currentFilm = back.film
    }
    readonly property string desired: artwork ? GameImages.landscape(game,browsing) : ""
    readonly property bool settled: !immersive || !desired || (layers[front].source.toString()===desired &&
        layers[front].status===Image.Ready) || layers.some(layer=>layer.source.toString()===desired && layer.status===Image.Error)
    property int front: 0
    readonly property var layers: [first, second]
    color: immersive ? "#0b0d15" : Theme.window
    clip: true

    function update() {
        const next = layers[1-front]
        if (layers[front].source.toString() === desired) return
        if (reveal.running) {
            reveal.stop()
            layers[front].opacity = 1
        }
        if (desired) {
            next.source = desired
            if (next.status === Image.Ready) show(next)
        } else {
            first.source = ""
            second.source = ""
        }
    }
    function failed(item) {
        // A late error from a previous selection must not clear the new scene.
        if(item.source.toString()!==desired)return
        reveal.stop()
        layers[item===first?1:0].source=""
        layers[front].opacity=1
    }
    function show(item) {
        if (item.source.toString() !== desired || item === layers[front]) return
        layers[front].z = 0
        item.z = 1
        item.opacity = 0
        front = 1-front
        reveal.target = item
        reveal.restart()
    }
    Component.onCompleted: {update(); resetVideo()}
    onDesiredChanged: delay.restart()
    Timer {id: delay; interval: 95; onTriggered: back.update()}
    NumberAnimation {
        id: reveal
        property: "opacity"
        to: 1
        duration: GameMotion.duration(390)
        easing.type: Easing.OutCubic
    }
    component Landscape: Image {
        width: back.width
        height: back.height * back.depth
        sourceSize: Qt.size(Math.round(Math.min(3840, back.width * 1.43)), 0)
        asynchronous: true
        fillMode: Image.PreserveAspectCrop
        clip: true
        smooth: true
        visible: back.immersive && status === Image.Ready
        onStatusChanged: {
            if(status===Image.Ready)back.show(this)
            else if(status===Image.Error)back.failed(this)
        }
    }
    Image {
        anchors.fill: parent
        source: back.layers[back.front].source
        asynchronous: true
        retainWhileLoading: true
        sourceSize: Qt.size(10, 8)
        smooth: true
        fillMode: Image.Stretch
        opacity: back.immersive ? .35 : Theme.isLight ? .17 : .28
    }
    Item {
        anchors.fill: parent
        Landscape {id: first}
        Landscape {id: second}
    }
    Loader {
        id: movie
        anchors.top: parent.top
        width: back.width
        height: back.height * back.depth
        active: back.currentFilm !== "" && back.currentFilm === back.film
        asynchronous: true
        sourceComponent: GamePreview {
            id: playing
            file: back.currentFilm
            repeat: back.preferences.gamingLoop
            onComplete: Qt.callLater(() => {
                if (movie.item === playing) back.currentFilm = ""
            })
        }
    }
    Rectangle {
        anchors.fill: parent
        visible: back.immersive
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop {position: 0; color: Qt.rgba(.027,.04,.075,back.shadow)}
            GradientStop {position: .31; color: Qt.rgba(.03,.04,.07,back.shadow*(back.videoPlaying?.85:.68))}
            GradientStop {position: .65; color: "#03080a10"}
            GradientStop {position: 1; color: "#22080a10"}
        }
    }
    Rectangle {
        anchors.fill: parent
        visible: back.immersive
        gradient: Gradient {
            GradientStop {position: 0; color: "#c8060b16"}
            GradientStop {position: .09; color: "#83060b16"}
            GradientStop {position: .23; color: "#08080e1a"}
            GradientStop {position: back.depth*.49; color: Qt.rgba(.03,.04,.08,back.mass*.1)}
            GradientStop {position: back.depth*.74; color: Qt.rgba(.03,.04,.075,back.mass*.77)}
            GradientStop {position: back.depth*.94; color: "#f1090d15"}
            GradientStop {position: back.depth; color: "#ff090d15"}
            GradientStop {position: 1; color: "#ff080b12"}
        }
    }
}

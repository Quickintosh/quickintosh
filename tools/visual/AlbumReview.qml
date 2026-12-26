import QtQuick
import Quickshell
import ReviewClock 1.0
import qs.ui.lockscreen.mac as Lock

ShellRoot {
    id: review
    readonly property string theme: Quickshell.env("REVIEW_THEME")
    readonly property var times: [0, 163, 275, 325, 488, 550, 650, 825, 1100]
    property int sample: -2
    property real pulse: 0
    NumberAnimation on pulse { from: 0; to: 1; duration: 5000; loops: Animation.Infinite }
    QtObject {
        id: fixture
        property string trackTitle: "Horizonte"
        property string trackArtist: "Quickintosh"
        property string trackArtUrl: Qt.resolvedUrl("assets/wallpapers/daniel-leone.jpg")
        property bool canGoPrevious: true
        property bool canGoNext: true
        property bool canTogglePlaying: true
        property bool canSeek: false
        property bool isPlaying: false
    }
    PanelWindow {
        implicitWidth: 480
        implicitHeight: 560
        anchors { top: true; left: true }
        Item {
            id: scene
            anchors.fill: parent
            Rectangle {
                id: background
                anchors.fill: parent
                color: review.theme === "light" ? "#abaec4" : "#141722"
            }
            Item { id: clockItem }
            Item { id: loginItem; y: 544 }
            Lock.MacNowPlaying {
                id: panel
                clock: clockItem
                login: loginItem
                sceneParent: background
                player: fixture
                onCoverNewChanged: if (review.sample === -1) {
                    review.sample = 0
                    driver.step(0)
                }
            }
        }
    }
    function advance() {
        if (sample === -2) {
            if (panel.coverNew.status !== Image.Ready) { driver.step(100); return }
            panel.st.artBg = theme === "dark"
            panel.st.npMode = "art"
            sample = -3
            driver.step(1600)
            return
        }
        if (sample === -3) {
            sample = -1
            fixture.trackArtUrl = Qt.resolvedUrl("assets/wallpapers/jonatan.jpg")
            return
        }
        const time = times[sample]
        const t = time / 1100
        const burn = t < 0.5 ? 4*t*t*t : 1 - 4*(1-t)*(1-t)*(1-t)
        const fade = 1 - Math.pow(1 - Math.min(1, time / 650), 3)
        console.log("ALBUM", time, panel.coverProg, panel.bgProg)
        if (Math.abs(panel.coverProg - burn) > 0.00001 || Math.abs(panel.bgProg - fade) > 0.00001 ||
                panel.coverNew.status !== Image.Ready || panel.coverOld.status !== Image.Ready) {
            Qt.exit(4)
            return
        }
        const path = Quickshell.env("REVIEW_PATH") + "/" + theme + "-" + time + ".png"
        if (!scene.grabToImage(result => {
            if (!result.saveToFile(path)) { Qt.exit(2); return }
            if (++sample === times.length) Qt.quit()
            else driver.step(times[sample] - time)
        })) Qt.exit(3)
    }
    ReviewTime { id: driver; onReady: review.advance() }
    Component.onCompleted: driver.step(500)
}

import QtQuick
import QtTest
import Quickshell
import ReviewClock 1.0
import qs.ui.lockscreen.mac as Lock

ShellRoot {
    id: review
    readonly property string theme: Quickshell.env("REVIEW_THEME")
    readonly property var times: [0, 163, 275, 325, 488, 550, 650, 825, 1100]
    readonly property bool placement: Quickshell.env("REVIEW_SCENE") === "PlacementReview"
    readonly property bool playback: Quickshell.env("REVIEW_SCENE") === "PlaybackReview"
    TestCase { id: pointer; when: false; name: "PlaybackPointer" }
    property int phase: 0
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
        property bool canSeek: review.playback
        property bool positionSupported: review.playback
        property bool lengthSupported: review.playback
        property real length: 3900
        property real position: 72
        property int skips: 0
        function previous() { --skips }
        function next() { ++skips }
        function togglePlaying() { isPlaying = !isPlaying }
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
    function control(offset) {
        const timeline = panel.timeline
        pointer.mouseClick(timeline, timeline.width / 2 + offset * panel.u, timeline.height + 23 * panel.u)
    }
    function playStep() {
        const timeline = panel.timeline
        if (sample < 0) {
            if (panel.coverNew.status !== Image.Ready) { driver.step(100); return }
            sample = 0
            if (phase === 0) {
                pointer.mouseClick(timeline, timeline.width * 0.72, timeline.height / 2)
                if (fixture.position < 2400 || fixture.position > 3400) { Qt.exit(6); return }
            } else {
                control(0)
                if (fixture.isPlaying !== (phase === 1)) { Qt.exit(7); return }
            }
            driver.step(0)
            return
        }
        const label = ["seek", "pause", "resume"][phase]
        const file = theme + "-" + label + "-" + sample * 25 + ".png"
        if (!scene.grabToImage(result => {
            if (!result.saveToFile(Quickshell.env("REVIEW_PATH") + "/" + file)) { Qt.exit(2); return }
            if (++sample < 5) { driver.step(phase === 0 ? 120 : 90); return }
            if (++phase < 3) { sample = -1; driver.step(400); return }
            control(-61)
            if (fixture.skips !== -1) { Qt.exit(8); return }
            control(61)
            if (fixture.skips !== 0) { Qt.exit(9); return }
            fixture.canGoNext = false
            fixture.canTogglePlaying = false
            fixture.canSeek = false
            const saved = fixture.position
            control(61)
            control(0)
            pointer.mouseClick(timeline, timeline.width / 2, timeline.height / 2)
            if (fixture.skips || fixture.isPlaying || fixture.position !== saved) { Qt.exit(10); return }
            Qt.quit()
        })) Qt.exit(3)
    }
    function artwork(visible, backdrop) {
        // Older sealed packages expose the panel modes through a state object.
        if ("showArtwork" in panel) {
            panel.useBackdrop = backdrop
            panel.showArtwork = visible
        } else {
            panel.st.artBg = backdrop
            panel.st.npMode = visible ? "art" : ""
        }
    }
    function placeStep() {
        const card = panel.timeline.parent
        const times = [0, 163, 325, 488, 650]
        if (sample < 0) {
            if (panel.coverNew.status !== Image.Ready) { driver.step(100); return }
            sample = 0
            if (phase < 2) {
                const start = Math.round(card.y) + 10
                const goal = phase ? 455 : 28
                pointer.mousePress(scene, 240, start)
                pointer.mouseMove(scene, 240, start + (phase ? 35 : -35))
                pointer.mouseMove(scene, 240, goal)
                if (!card.dragging) { Qt.exit(11); return }
                pointer.mouseRelease(scene, 240, goal)
            } else {
                artwork(phase === 2, false)
            }
            driver.step(0)
            return
        }
        const mode = ["top", "bottom", "expand", "collapse"][phase]
        console.log("PLACEMENT", mode, sample, card.y, card.scale, panel.squash)
        if (sample === 4 && ((phase === 0 && card.y > 70) || (phase === 1 && card.y < 390) ||
            (phase === 2 && panel.squash !== 1) || (phase === 3 && panel.squash !== 0))) { Qt.exit(12); return }
        const file = theme + "-" + mode + "-" + sample * 25 + ".png"
        if (!scene.grabToImage(result => {
            if (!result.saveToFile(Quickshell.env("REVIEW_PATH") + "/" + file)) { Qt.exit(2); return }
            if (++sample < 5) driver.step(times[sample] - times[sample - 1])
            else if (++phase === 4) Qt.quit()
            else { sample = -1; driver.step(500) }
        })) Qt.exit(3)
    }
    function advance() {
        if (placement) { placeStep(); return }
        if (playback) { playStep(); return }
        if (sample === -2) {
            if (panel.coverNew.status !== Image.Ready) { driver.step(100); return }
            artwork(true, theme === "dark")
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
    Component.onCompleted: driver.step(playback || placement ? 1600 : 500)
}

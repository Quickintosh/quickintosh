pragma Singleton

import Quickshell
import Quickshell.Io
import QtQuick
import qs.rosa.services

Singleton {
    id: root

    readonly property int bars: 12

    property string lastFrame:""
    property var levels: root.zeros()

    property var smooth: root.zeros()

    readonly property real follow: 0.42

    function zeros() {
        const out = [];
        for (let i = 0; i < root.bars; i++) out.push(0);
        return out;
    }

    property int watchers: 0

    function hold()    { root.watchers++; }
    function release() { root.watchers = Math.max(0, root.watchers - 1); }

    property bool active: Media.has && Media.playing && root.watchers > 0 && !Stage.gaming

    readonly property string config:
        Quickshell.shellDir + "/rosa/cava.conf"

    Process {
        id: proc
        running: root.active
        command: ["setpriv", "--pdeathsig", "TERM", "cava", "-p", root.config]

        stdout: SplitParser {
            splitMarker: "\n"
            onRead: data => {
                if(data===root.lastFrame)return;root.lastFrame=data
                const parts = data.split(";");
                const n = root.bars;
                const out = new Array(n);
                for (let i = 0; i < n; i++) {
                    const v = +parts[i] / 100;
                    out[i] = v > 0 ? (v < 1 ? v : 1) : 0;
                }
                const prev = root.smooth;
                const eased = new Array(n);
                for (let i = 0; i < n; i++) {
                    const p = prev[i] === undefined ? 0 : prev[i];
                    eased[i] = p + (out[i] - p) * root.follow;
                }

                root.levels = out;
                root.smooth = eased;
            }
        }
    }

    onActiveChanged: {
        if (active)
            return;
        root.lastFrame="";
        root.levels = root.zeros();
        root.smooth = root.zeros();
    }
}

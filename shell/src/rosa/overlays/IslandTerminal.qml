import Quickshell
import Quickshell.Hyprland
import QtQuick
import qs.rosa.services

// Commands reported by the terminal: the ones still running and the result of the last one.
Scope {
    id: root
    required property var hub

    property var cmd: ({ ok: true, code: 0, secs: 0, line: "", win: "", big: false })

    function took(secs) {
        const m = Math.floor(secs / 60);
        const h = Math.floor(m / 60);
        if (h > 0)
            return h + ":" + String(m % 60).padStart(2, "0") + ":"
                 + String(secs % 60).padStart(2, "0");
        return m > 0 ? m + ":" + String(secs % 60).padStart(2, "0") : secs + "s";
    }

    function bareAddr(a) {
        return String(a || "").toLowerCase().replace(/^0x/, "");
    }

    function watching(win) {
        const t = Hyprland.activeToplevel;
        return win !== "" && t && root.bareAddr(t.address) === root.bareAddr(win);
    }

    function focusWindow(win) {
        if (win === "")
            return;
        Quickshell.execDetached(["hyprdo", "dispatch", "focuswindow",
                                 "address:0x" + root.bareAddr(win)]);
    }

    function shellDone(id, code, secs, line, win) {
        root.taskEnd(id, code, secs);
        if (!IslandConfig.on("shell"))
            return;
        if (code === 130 || code === 141 || code === 148)
            return;
        const ok = code === 0;
        if (ok && secs < 10)
            return;
        const what = line.trim().replace(/\s+/g, " ");
        const short = what.length > 42 ? what.slice(0, 41) + "…" : what;
        root.cmd = {
            ok: ok, code: code, secs: secs, line: what, win: win,
            big: secs >= 10 && !root.watching(win)
        };
        root.hub.flash("cmd", ok ? "󰄬" : "󰅙",
                   short + " · " + (ok ? root.took(secs) : code), -1, true);
        if (ok) {
            if (!root.cmd.big)
                root.hub.sparked();
        } else {
            root.hub.shook();
        }
    }

    property var tasks: ({})
    property bool taskShown: false
    property bool taskLong: false
    property string taskResult: ""
    property string taskGlyph: "󰣪"
    property string taskWin: ""
    property string taskLine: ""

    function taskGlyphFor(line) {
        const w = line.trim().split(/\s+/);
        const first = w[0] === "sudo" ? (w[1] || "") : w[0];
        if (first === "git")
            return "󰊢";
        if (/^(yay|paru|pacman|makepkg|pip3?|uv|poetry|npm|pnpm|yarn|bun)$/.test(first)
            && /(^|\s)(install|add|sync|-S\S*)(\s|$)/.test(line))
            return "󰏗";
        if (/^(docker|podman)$/.test(first))
            return "󰡨";
        if (/^(rsync|scp|wget|curl)$/.test(first))
            return "󰇚";
        if (/^(pytest|cargo)$/.test(first) && /\btest\b/.test(line) || first === "pytest")
            return "󰙨";
        return "󰣪";
    }

    function taskBegin(id, win, line) {
        if (!IslandConfig.s("enabled") || !IslandConfig.on("task"))
            return;
        const next = Object.assign({}, root.tasks);
        next[id] = { line: line, win: win, at: Date.now() };
        root.tasks = next;
        root.taskGlyph = root.taskGlyphFor(line);
        root.taskWin = win;
        root.taskLine = line;
        root.taskResult = "";
        taskResultLife.stop();
        taskReveal.restart();
        taskLongWait.restart();
    }

    function reveal() {
        root.taskShown = true;
        root.taskLong = true;
        taskReveal.stop();
        taskLongWait.stop();
    }

    function taskEnd(id, code, secs) {
        if (!(id in root.tasks))
            return;
        const next = Object.assign({}, root.tasks);
        delete next[id];
        root.tasks = next;
        const any = Object.keys(next).length > 0;
        if (root.taskShown && !any) {
            if (code === 130 || code === 148) {
                root.taskShown = false;
                return;
            }
            root.taskResult = code === 0 ? "ok" : "bad";
            taskResultLife.restart();
        }
        if (!any) {
            taskReveal.stop();
            taskLongWait.stop();
            root.taskShown = false;
            root.taskLong = false;
        }
    }

    Timer {
        interval: 30000
        repeat: true
        running: Object.keys(root.tasks).length > 0
        onTriggered: {
            const alive = {};
            for (const t of Hyprland.toplevels.values)
                alive[root.bareAddr(t.address)] = true;
            const now = Date.now();
            for (const id of Object.keys(root.tasks)) {
                const t = root.tasks[id];
                if ((t.win !== "" && !alive[root.bareAddr(t.win)])
                    || now - t.at > 6 * 3600 * 1000)
                    root.taskEnd(id, 130, 0);
            }
        }
    }

    Timer {
        id: taskReveal
        interval: 1200
        onTriggered: root.taskShown = Object.keys(root.tasks).length > 0
    }

    Timer {
        id: taskLongWait
        interval: 8000
        onTriggered: root.taskLong = Object.keys(root.tasks).length > 0
    }

    Timer {
        id: taskResultLife
        interval: 1700
        onTriggered: root.taskResult = ""
    }
}

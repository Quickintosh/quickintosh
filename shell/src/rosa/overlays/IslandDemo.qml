import Quickshell
import Quickshell.Hyprland
import QtQuick
import qs.rosa.services

// Sample events for every kind the Island can show, one at a time or as a tour.
Scope {
    id: root
    required property var hub

    property var demo: ({})
    property string demoKind: ""
    property bool demoWide: false
    readonly property bool showing: demoLife.running

    readonly property var demoKinds: [
        "media", "osd", "notif", "timer", "alarm", "record", "bt", "btoff",
        "peri", "power", "low", "net", "vpn", "print", "clip", "clipimg",
        "keys", "desk", "route", "focus", "cmd", "cmdfail", "task", "taskfail",
        "shot", "fail", "done", "gta", "rain", "snow", "stack", "call", "chat", "urgent", "photo"
    ]

    Timer {
        id: demoLife
        interval: 5200
        onTriggered: root.endDemo()
    }

    function hold(kind) {
        root.demoKind = kind;
        root.demoWide = true;
        demoLife.restart();
    }

    function endDemo() {
        root.demo = ({});
        root.demoKind = "";
        root.demoWide = false;
    }

    property int tourAt: -1

    Timer {
        id: tour
        interval: 4400
        repeat: true
        onTriggered: {
            root.tourAt++;
            if (root.tourAt >= root.demoKinds.length) {
                tour.stop();
                root.tourAt = -1;
                root.endDemo();
                return;
            }
            root.showDemo(root.demoKinds[root.tourAt]);
        }
    }

    function runDemo(kind) {
        switch (kind) {
        case "list":
            return root.demoKinds.join(" ") + "  |  all stop";
        case "all":
            root.tourAt = -1;
            tour.restart();
            tour.triggered();
            return "tour: " + root.demoKinds.length + " kinds, "
                 + Math.round(tour.interval / 1000) + " s each";
        case "stop":
            tour.stop();
            root.tourAt = -1;
            demoLife.stop();
            root.endDemo();
            root.hub.dismiss();
            root.hub.calls.endCall();
            return "stopped";
        }
        if (root.demoKinds.indexOf(kind) < 0)
            return "unknown: " + kind + " (try: demo list)";
        root.showDemo(kind);
        return "ok";
    }

    function showDemo(kind) {
        root.endDemo();
        root.hub.dismiss();
        let card = true;
        let held = kind;
        switch (kind) {
        case "media":
            root.demo = { media: { title: "Night Express", artist: "Island · Demo",
                                   art: "", progress: 0.36, length: 214 } };
            break;
        case "osd":
            Feedback.pulse++;
            held = "";
            break;
        case "notif":
            root.hub.notices.demoAfterComet = IslandConfig.s("comet");
            root.hub.notices.arrive({ app: "Telegram", summary: "Quickintosh", image: "",
                          body: "A notification with a title, two lines of text and an app color.",
                          icon: "org.telegram.desktop", live: null });
            if (root.hub.notices.demoAfterComet) {
                held = "";
                card = false;
            }
            break;
        case "stack":
            root.hub.notices.pushNotif({ app: "Mail", summary: "GitHub", image: "", icon: "",
                             body: "Review requested on #5708", live: null });
            root.hub.notices.pushNotif({ app: "discord", summary: "#general · Alex", image: "", icon: "discord",
                             body: "Who is joining the raid at nine?", live: null });
            root.hub.notices.pushNotif({ app: "Telegram", summary: "Sam", image: "", icon: "org.telegram.desktop",
                             body: "We are here already. Where are you?", live: null });
            root.hub.flash("notif", "󰂚", root.hub.notices.notifSummary, -1, true);
            held = "notif";
            break;
        case "chat":
            root.hub.notices.pushNotif({ app: "Telegram", summary: "Sam", image: "", icon: "org.telegram.desktop",
                             body: "Hey! Are you free today?", live: null });
            root.hub.flash("notif", "󰂚", root.hub.notices.notifSummary, -1, true);
            chatDemo.step = 0;
            chatDemo.restart();
            held = "notif";
            break;
        case "urgent":
            root.hub.notices.pushNotif({ app: "System", summary: "Low battery",
                             image: "", icon: "battery-caution", critical: true,
                             body: "4% remaining. Connect your charger.", live: null });
            root.hub.flash("notif", "󰂚", root.hub.notices.notifSummary, -1, true);
            held = "notif";
            break;
        case "photo":
            root.hub.notices.pushNotif({ app: "Telegram", summary: "Alex sent a photo", icon: "org.telegram.desktop",
                             image: Quickshell.shellDir + "/rosa/assets/demo-photo.jpg",
                             body: "Look at that sunset!", live: null });
            root.hub.flash("notif", "󰂚", root.hub.notices.notifSummary, -1, true);
            held = "notif";
            break;
        case "call":
            root.hub.calls.startCall({ name: "Mom", app: "Telegram", image: "",
                             icon: "org.telegram.desktop", live: null });
            held = "";
            card = false;
            break;
        case "timer":
            root.demo = { timer: { label: "Tea", left: 173, progress: 0.58 } };
            break;
        case "alarm":
        case "gta":
            break;
        case "record":
            root.demo = { record: { clock: "01:24" } };
            break;
        case "bt":
            root.demo = { bt: { name: "Sony Pulse Elite", battery: 0.82, on: true } };
            root.hub.btOn = true;
            root.hub.flash("bt", "󰋋", "Sony Pulse Elite", -1, true);
            break;
        case "btoff":
            root.demo = { bt: { name: "Sony Pulse Elite", battery: -1, on: false } };
            root.hub.btOn = false;
            root.hub.flash("bt", "󰂲", I18n.t("isle.bt.gone"), -1, true);
            held = "bt";
            break;
        case "power":
            root.demo = { power: { pct: 64, charging: true } };
            root.hub.flash("power", "󰂄", "64%", 0.64, true);
            root.hub.poured(0.64);
            break;
        case "rain":
        case "snow":
            root.hub.sky(kind, Date.now() + (kind === "rain" ? 40 : 130) * 60000,
                     kind === "rain" ? 72 : 64, true);
            held = "weather";
            break;
        case "low":
            root.demo = { power: { pct: 9, charging: false } };
            root.hub.flash("power", "󰂃", "9%", 0.09, true);
            held = "power";
            break;
        case "peri":
            root.demo = { peri: { pct: 12, model: "MX Master 3S" } };
            root.hub.flash("peri", "󰍽", "MX Master 3S  12%", 0.12, true);
            break;
        case "net":
            root.hub.flash("net", "󰤨", Network.ssid !== "" ? Network.ssid : "Home", -1, true);
            break;
        case "vpn":
            root.hub.flash("vpn", "󰦝", "wg0", -1, true);
            break;
        case "print":
            root.demo = { print: { queue: 2, printer: "Canon LBP6000" } };
            break;
        case "clip":
            root.hub.clipImage = "";
            root.hub.flash("clip", "󰅌", "git push origin main", -1, true);
            card = false;
            break;
        case "clipimg":
            root.hub.clipImage = "file://" + Quickshell.shellDir + "/rosa/assets/grain.png";
            root.hub.flash("clip", "󰋩", I18n.t("isle.clip.image"), -1, true);
            held = "clip";
            break;
        case "keys":
            root.hub.flash("keys", "󰌌", Keyboard.code.toUpperCase(), -1, true);
            card = false;
            break;
        case "desk": {
            const w = Hyprland.focusedWorkspace;
            root.hub.deskDir = 1;
            root.hub.deskMoved(1);
            root.hub.flash("desk", "󰧨", w ? String(w.id) : "1", -1, true);
            card = false;
            break;
        }
        case "route":
            root.hub.flash("route", "󰋋", "Sony Pulse Elite", -1, true);
            card = false;
            break;
        case "focus":
            root.hub.flash("focus", "󰂛", I18n.t("isle.focus.on"), -1, true);
            card = false;
            break;
        case "cmd":
            root.hub.terminal.cmd = { ok: true, code: 0, secs: 252, line: "cargo build --release",
                         win: "", big: true };
            root.hub.flash("cmd", "󰄬", "cargo build --release · 4:12", -1, true);
            break;
        case "cmdfail":
            root.hub.terminal.cmd = { ok: false, code: 2, secs: 37, line: "make -j8 install",
                         win: "", big: true };
            root.hub.flash("cmd", "󰅙", "make -j8 install · 2", -1, true);
            root.hub.shook();
            held = "cmd";
            break;
        case "task":
        case "taskfail": {
            const id = "demo";
            root.hub.terminal.taskBegin(id, "", kind === "task" ? "cargo build" : "git push origin main");
            root.hub.terminal.reveal();
            demoTaskEnd.code = kind === "task" ? 0 : 1;
            demoTaskEnd.restart();
            card = false;
            held = "";
            break;
        }
        case "shot":
            root.hub.shotPath = Quickshell.shellDir + "/rosa/assets/grain.png";
            root.hub.shotAt = Date.now();
            root.hub.takeShot("2026-10-07_12-00-00.png", true);
            if (IslandConfig.s("suck")) {
                held = "";
                card = false;
            }
            break;
        case "fail":
            root.hub.fail("󰅙", "polkit · wrong password");
            card = false;
            break;
        case "done":
            root.hub.done("󰄬", "yay -Syu · 4:12");
            card = false;
            break;
        }
        root.demoKind = held;
        root.demoWide = card && held !== "";
        demoLife.restart();
    }

    Timer {
        id: chatDemo
        property int step: 0
        interval: 1600
        repeat: true
        onTriggered: {
            const lines = ["How about a movie at eight?", "I already got tickets. See you there!"];
            if (chatDemo.step >= lines.length || root.demoKind !== "notif") {
                chatDemo.stop();
                return;
            }
            root.hub.notices.pushNotif({ app: "Telegram", summary: "Sam", image: "", icon: "org.telegram.desktop",
                             body: lines[chatDemo.step], live: null });
            root.hub.flash("notif", "󰂚", root.hub.notices.notifSummary, -1, true);
            demoLife.restart();
            chatDemo.step++;
        }
    }

    Timer {
        id: demoTaskEnd
        property int code: 0
        interval: 4800
        onTriggered: root.hub.terminal.taskEnd("demo", demoTaskEnd.code, 3)
    }
}

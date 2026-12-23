import Quickshell
import QtQuick

// A call announced by a messaging app, from the first ring to the end.
Scope {
    id: root
    required property var hub

    property var call: null
    property string callState: ""
    property real callStart: 0
    property int callSecs: 0

    Timer {
        running: root.callState === "live"
        interval: 1000
        repeat: true
        onTriggered: root.callSecs = Math.floor((Date.now() - root.callStart) / 1000)
    }

    Timer {
        running: root.callState === "ring"
        interval: 60000
        onTriggered: root.endCall()
    }

    Connections {
        target: root.call ? root.call.live : null
        ignoreUnknownSignals: true
        function onClosed() {
            if (root.callState === "ring")
                root.endCall();
        }
    }

    readonly property string callIconUrl: {
        const i = root.call ? root.call.icon : "";
        return i === "" ? "" : i.startsWith("/") || i.startsWith("image:")
            ? i : Quickshell.iconPath(i, true);
    }

    readonly property string callClock: {
        const t = root.callSecs;
        const h = Math.floor(t / 3600), m = Math.floor(t / 60) % 60, s2 = t % 60;
        const pad = (n) => (n < 10 ? "0" : "") + n;
        return (h > 0 ? h + ":" + pad(m) : pad(m)) + ":" + pad(s2);
    }

    function startCall(c) {
        root.call = c;
        root.callSecs = 0;
        root.callState = "ring";
    }

    function callAction(re) {
        const n = root.call ? root.call.live : null;
        const a = n ? n.actions : null;
        for (let i = 0; a && i < a.length; i++) {
            if (re.test(a[i].identifier) || re.test(a[i].text || "")) {
                a[i].invoke();
                return true;
            }
        }
        return false;
    }

    function acceptCall() {
        if (!root.callAction(/accept|answer|pick|принять|ответить/i))
            root.callAction(/^default$/);
        root.callStart = Date.now();
        root.callSecs = 0;
        root.callState = "live";
    }

    function declineCall() {
        if (!root.callAction(/decline|reject|hang|отклон|сбросить/i)) {
            const n = root.call ? root.call.live : null;
            if (n && n.tracked)
                n.dismiss();
        }
        root.endCall();
    }

    function endCall() {
        const n = root.call ? root.call.live : null;
        root.callState = "";
        root.call = null;
        if (n && n.tracked)
            n.expire();
    }
}

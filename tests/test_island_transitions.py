"""Run generated Island bindings offscreen, without a Discord client or desktop."""
import os
from pathlib import Path
import tempfile
import unittest

import test_qml_interface as qml

SOURCE = os.environ.get("QUICKINTOSH_TEST_SOURCE")


@unittest.skipUnless(SOURCE and qml.QS, "Requires built shell and Quickshell")
class IslandTransitions(unittest.TestCase):
    def test_no_echo_on_open_or_reversal(self):
        window = (Path(SOURCE)/"rosa/overlays/IslandWindow.qml").read_text()
        start = window.index("        Item {\n            id: trail")
        end = window.index("\n        }", start) + len("\n        }")
        with tempfile.TemporaryDirectory() as tmp:
            result = qml.Interface.run_qml(self, tmp, """
import QtQuick
import Quickshell
Scope {
    Item {
        id: win
        Timer { running:true; interval:500; onTriggered:Qt.exit(7) }
        width: 400; height: 60
        property bool wide: false
        property bool opened: false
        property bool bigMotion: false
        property color tint: "yellow"
        property var hub: ({kind:"timer",demos:{demoWide:false}})
        property string wideKind: hub.kind
        QtObject { id: stage; property int head:0 }
        Item { id: surface; width: 120; height: 40 }
        QtObject { id: morph; property real velocity: 0; property bool running: false }
        QtObject {
            id: pillWidth
            property real target: 220
            property real value: 120
            property real velocity: 800
            property bool running: true
        }
""" + window[start:end].replace('IslandConfig.s("trail")','true').replace('IslandConfig.s("radius")','24') + """
        Timer { running:true; interval:20; onTriggered: {
            for (const kind of ["timer","record","power","download","voice","media"]) {
                win.hub = {kind:kind,demos:{demoWide:false}}
                if (trail.visible || trail.chasing) return Qt.exit(1)
                win.wide = win.opened = true
                morph.running = true
                morph.velocity = 2
                if (trail.visible || trail.chasing) return Qt.exit(2)
                win.wide = win.opened = false
                morph.velocity = -2
                if (kind !== "media" && !trail.chasing) return Qt.exit(3)
                trail.samples = [{w:100,h:20,at:0}]
                morph.velocity = 2
                if (trail.visible || trail.chasing || (kind !== "media" && trail.samples.length)) return Qt.exit(4)
                morph.running = false
            }
            console.log("TRANSITIONS_OK")
            Qt.quit() }
        }
    }
}
""")
            self.assertIn("TRANSITIONS_OK",result)
            self.assertNotIn("TypeError",result)
            self.assertNotIn("ReferenceError",result)

    def test_call_restart_and_streamer_preference(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            services = root/"rosa/services"
            services.mkdir(parents=True)
            voice = (Path(SOURCE)/"rosa/services/VoiceCalls.qml").read_text()
            # Replace both live processes with synthetic snapshots.
            voice = voice.replace("ringtone:IncomingRingtone","ringtone:null")
            voice = voice[:voice.index("    Process{")] + "}"
            (services/"VoiceCalls.qml").write_text(voice)
            (services/"IslandConfig.qml").write_text("""pragma Singleton
import QtQuick
QtObject {
    property bool privacy: true
    function s(k) {return k==="voicePrivacy" ? privacy : k==="voiceClient" ? "auto" : true}
}""")
            (services/"qmldir").write_text("module qs.rosa.services\nsingleton VoiceCalls VoiceCalls.qml\nsingleton IslandConfig IslandConfig.qml\n")
            (root/"services").mkdir()
            (root/"services/qmldir").write_text("module qs.services\nsingleton ShellConfig ShellConfig.qml\n")
            (root/"services/ShellConfig.qml").write_text("pragma Singleton\nimport QtQuick\nQtObject{property var options:({session:{focus:false}})}")
            result = qml.Interface.run_qml(self,tmp,"""
import QtQuick
import Quickshell
import qs.rosa.services
Scope {
    Timer { running:true; interval:20; onTriggered: {
        VoiceCalls.enabled=true
        const snap = (image,streamer)=>({stable:{active:true,client:"stable",channel:"QA",streamer:streamer,
            participants:[{self:false,avatar:image,speaking:false,muted:false}]}})
        VoiceCalls.clients=snap("",false)
        if (!VoiceCalls.active || VoiceCalls.image) return Qt.exit(1)
        VoiceCalls.clients=snap("file:///peer.png",false)
        if (VoiceCalls.image!=="file:///peer.png") return Qt.exit(2)
        VoiceCalls.clients=snap("file:///peer.png",true)
        if (VoiceCalls.active || VoiceCalls.image) return Qt.exit(3)
        IslandConfig.privacy=false
        if (!VoiceCalls.active || VoiceCalls.image!=="file:///peer.png") return Qt.exit(4)
        VoiceCalls.clients=({})
        if (VoiceCalls.active || VoiceCalls.image) return Qt.exit(5)
        console.log("CALL_OK")
        Qt.quit() }
    }
}
""")
            self.assertIn("CALL_OK",result)
            self.assertNotIn("ReferenceError",result)

    def test_async_portrait_at_zero_size_then_visible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            services = root/"rosa/services"
            services.mkdir(parents=True)
            (services/"qmldir").write_text("module qs.rosa.services\nsingleton IslandConfig IslandConfig.qml\n")
            (services/"IslandConfig.qml").write_text("pragma Singleton\nimport QtQuick\nQtObject {function s(k){return true}}")
            avatar = (Path(SOURCE)/"rosa/overlays/VoiceAvatar.qml").read_text()
            (root/"services").mkdir()
            (root/"services/qmldir").write_text("module qs.services\nsingleton RenderingState RenderingState.qml\n")
            (root/"services/RenderingState.qml").write_text("pragma Singleton\nimport QtQuick\nQtObject {}")
            avatar = avatar.replace("id: root", "id: root\n    readonly property bool ready: photo.status===Image.Ready && photo.layer.enabled",1)
            (root/"VoiceAvatar.qml").write_text(avatar)
            image = Path(__file__).resolve().parents[1]/"modules/quickintosh/layered-icons/artwork/discord-canary.png"
            (root/"peer.png").write_bytes(image.read_bytes())
            result = qml.Interface.run_qml(self,tmp,"""
import QtQuick
import Quickshell
Scope {
    VoiceAvatar { id: avatar; width:0; height:width; name:"Sample" }
    Timer { running:true; interval:2500; onTriggered:Qt.exit(1) }
    Timer {
        running:true; repeat:true; interval:20
        property int step:0
        onTriggered: {
            if (step===0) avatar.image="file://"+Quickshell.shellDir+"/peer.png"
            if (step===1) avatar.width=20
            if (step>1 && avatar.ready) {
                console.log("PORTRAIT_OK")
                Qt.quit()
            }
            step++
        }
    }
}
""")
            self.assertIn("PORTRAIT_OK",result)
            self.assertNotIn("ReferenceError",result)

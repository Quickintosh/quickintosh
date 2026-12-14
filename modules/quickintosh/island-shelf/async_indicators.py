"""Keep sysfs reads off the shell's pointer event loop."""
from pathlib import Path


def integrate(root):
    services = Path(root) / "rosa/services"
    keyboard = services / "Keyboard.qml"
    text = keyboard.read_text()
    start = text.index("            blockLoading: true", text.index("id: leds"))
    end = text.index("    readonly property string code:", start)
    keyboard.write_text(text[:start] + '''            blockLoading: false
            property bool lit: false
            onLoaded: lit = Number(text().trim()) > 0
            onLoadFailed: lit = false
            onLitChanged: Qt.callLater(root.updateCaps)
        }
    }

    function updateCaps() {
        for (let i = 0; i < leds.count; i++) {
            const led = leds.objectAt(i)
            if (led && led.lit) {
                root.caps = true
                return
            }
        }
        root.caps = false
    }

    Timer {
        interval: 300
        repeat: true
        running: root.capsLeds.length > 0
        onTriggered: {
            for (let i = 0; i < leds.count; i++) {
                const led = leds.objectAt(i)
                if (led) led.reload()
            }
        }
    }

''' + text[end:])

    network = services / "Network.qml"
    text = network.read_text()
    for direction in ("rx", "tx"):
        last = "root.last" + direction.capitalize()
        start = text.index("        blockLoading: true", text.index("id: " + direction + "File"))
        end = start + len("        blockLoading: true")
        text = text[:start] + f'''        blockLoading: false
        property double sampledAt: 0
        onLoaded: {{
            if (!root.counting || !root.iface) return
            const bytes = parseFloat(text())
            if (!isFinite(bytes)) return
            const now = Date.now()
            if ({last} >= 0 && now > sampledAt)
                root.{direction}Rate = Math.max(0, bytes - {last}) * 1000 / (now - sampledAt)
            {last} = bytes
            sampledAt = now
        }}''' + text[end:]
    start = text.index("            const rx = parseFloat(rxFile.text());")
    end = text.index("            root.lastTx = tx;", start) + len("            root.lastTx = tx;\n")
    network.write_text(text[:start] + text[end:])

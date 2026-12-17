    readonly property list<AccessPoint> realNetworks: []
    readonly property list<AccessPoint> realKnown: []
    property bool radioEnabled: false
    property bool adapterPresent: false
    property string preview: ""
    readonly property bool simulating: preview !== ""
    onSimulatingChanged: if (!simulating) radioCheck.restart() // signals were ignored meanwhile
    readonly property bool wifiAvailable: simulating || adapterPresent
    // nmcli monitor can miss radio changes when there is no Wi-Fi device.
    // Both shell processes follow NetworkManager's system bus directly. The
    // monitor also reports the service itself when either of them restarts.
    Process {
        id: radioEvents
        running: true
        command: ["gdbus", "monitor", "--system", "--dest", "org.freedesktop.NetworkManager",
                  "--object-path", "/org/freedesktop/NetworkManager"]
        environment: ({ LC_ALL: "C" })
        stdout: SplitParser {
            onRead: line => {
                if (root.simulating) return
                if (line.includes("PropertiesChanged") && line.includes("'WirelessEnabled'")) {
                    const value = line.match(/'WirelessEnabled': <(true|false)>/)
                    if (value) root.radioEnabled = value[1] === "true"
                    radioCheck.restart()
                } else if (line.includes(" is owned by ")) radioCheck.restart()
            }
        }
        onExited: radioReconnect.restart()
    }
    Timer {
        id: radioReconnect
        interval: 3000
        onTriggered: radioEvents.running = true
    }
    Timer {
        id: radioCheck
        interval: 50
        onTriggered: {
            if (_wifiStatus.running) restart()
            else _wifiStatus.running = true
        }
    }
    readonly property bool wifiEnabled: simulating ? preview !== "off" : radioEnabled
    readonly property list<AccessPoint> networks: !wifiEnabled || !wifiAvailable ? [] : simulating ? samples : realNetworks
    readonly property list<AccessPoint> networksKnown: !wifiEnabled || !wifiAvailable ? [] : simulating ? samples : realKnown
    readonly property string emptyMessage: {
        const pt = I18n.lang === "pt_BR"
        if (!wifiEnabled) return I18n.tr("Wi-Fi désactivé")
        if (!wifiAvailable) return I18n.tr("Aucune carte Wi-Fi disponible")
        if (scanning) return pt ? "Procurando redes…" : "Scanning…"
        return pt ? "Nenhuma rede encontrada" : "No networks found"
    }
    readonly property list<AccessPoint> samples: [
        AccessPoint { lastIpcObject: root.sample("Casa_5G", 95) },
        AccessPoint { lastIpcObject: root.sample("Casa_2.4G", 78) },
        AccessPoint { lastIpcObject: root.sample("Visitantes", 54) },
        AccessPoint { lastIpcObject: root.sample("Apartamento_302", 28) }
    ]
    function sample(name, strength) {
        return {ssid:name, strength:strength, active:preview === name}
    }
    FileView {
        id: demo
        path: Quickshell.env("XDG_RUNTIME_DIR") + "/quickintosh-wifi-demo"
        blockLoading: true
        watchChanges: true
        onFileChanged: reload()
        onLoadFailed: root.preview = ""
        onLoaded: {
            const name = text().trim()
            root.preview = ["off","idle"].includes(name) || root.samples.some(n => n.ssid === name) ? name : ""
        }
    }
    function selectPreview(name) {
        if (!simulating) return
        preview = name
        demo.setText(name + "\n")
    }

    readonly property list<AccessPoint> realNetworks: []
    readonly property list<AccessPoint> realKnown: []
    property bool radioEnabled: false
    property bool adapterPresent: false
    property string preview: ""
    readonly property bool simulating: preview !== ""
    readonly property bool wifiAvailable: simulating || adapterPresent
    // Settings and the panel can run in separate processes. Recheck the
    // actual radio as a fallback for drivers that omit nmcli monitor events.
    Timer {
        interval: 5000
        running: !root.simulating && root.adapterPresent
        repeat: true
        onTriggered: if (!_wifiStatus.running) _wifiStatus.running = true
    }
    readonly property bool wifiEnabled: simulating ? preview !== "off" : adapterPresent && radioEnabled
    readonly property list<AccessPoint> networks: !wifiEnabled ? [] : simulating ? samples : realNetworks
    readonly property list<AccessPoint> networksKnown: !wifiEnabled ? [] : simulating ? samples : realKnown
    readonly property string emptyMessage: {
        const pt = I18n.lang === "pt_BR"
        if (!wifiAvailable) return I18n.tr("Aucune carte Wi-Fi disponible")
        if (!wifiEnabled) return I18n.tr("Wi-Fi désactivé")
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

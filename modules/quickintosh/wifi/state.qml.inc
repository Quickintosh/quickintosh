    readonly property list<AccessPoint> realNetworks: []
    readonly property list<AccessPoint> realKnown: []
    property bool radioEnabled: true
    property bool adapterPresent: true
    property string preview: ""
    readonly property bool simulating: preview !== ""
    readonly property bool wifiEnabled: simulating ? preview !== "off" : radioEnabled
    readonly property list<AccessPoint> networks: !wifiEnabled ? [] : simulating ? samples : realNetworks
    readonly property list<AccessPoint> networksKnown: !wifiEnabled ? [] : simulating ? samples : realKnown
    readonly property string emptyMessage: {
        const pt = I18n.lang === "pt_BR"
        if (!wifiEnabled) return I18n.tr("Wi-Fi désactivé")
        if (!simulating && !adapterPresent) return I18n.tr("Aucune carte Wi-Fi disponible")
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

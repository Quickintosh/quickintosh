    readonly property var profileCommand: ["@PYTHON@", Quickshell.shellDir + "/services/wifi_profiles.py"]
    property var savedWifi: []
    signal profilesRefreshed()
    property bool profilesReady: false
    property bool profileError: false
    Timer {
        id: profileBatch
        interval: 120
        onTriggered: {
            if (root.simulating || !root.adapterPresent) return
            if (_getKnown.running || editProfile.running) restart()
            else _getKnown.running = true
        }
    }
    readonly property bool marking: editProfile.running
    property double holdUntil: 0
    FileView {
        id: manualPause
        path: Quickshell.env("XDG_RUNTIME_DIR") + "/quickintosh-wifi-pause"
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        onLoaded: root.holdUntil = Number(text()) || 0
    }
    function markPersonal(uuid, personal) {
        if (simulating || marking || !savedWifi.some(p => p.uuid === uuid)) return
        editProfile.command = profileCommand.concat([personal ? "mark" : "unmark", uuid])
        editProfile.running = true
    }
    Process {
        id: editProfile
        onExited: code => {
            if (code !== 0) root.profileError = true
            root.refreshKnownNetworks()
        }
    }
    Process {
        id: _getKnown
        command: root.profileCommand
        stdout: StdioCollector {
            onStreamFinished: {
                if (root.simulating) return
                try {
                    const profiles = JSON.parse(text)
                    root.profileError = false
                    root.profilesReady = true
                    if (JSON.stringify(profiles) !== JSON.stringify(root.savedWifi)) root.savedWifi = profiles
                    root.profilesRefreshed()
                    const newKnown = root.realNetworks.filter(n => profiles.some(p => p.ssid === n.ssid))
                    const known = root.realKnown
                    if (known.length !== newKnown.length || newKnown.some((n,i) => known[i] !== n)) {
                        known.splice(0, known.length)
                        for (const network of newKnown) known.push(network)
                    }
                } catch (error) {
                    root.profilesReady = false
                    root.profileError = true
                }
            }
        }
    }

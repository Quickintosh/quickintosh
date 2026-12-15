    property var topConsumers: []
    property bool hasCollectedOnce: false
    readonly property bool energyLoading: energyVisible && !hasCollectedOnce
    function formatMemory(mb) {
        return mb >= 1024 ? (mb / 1024).toFixed(1) + " GB" : Math.round(mb) + " MB"
    }
    onEnergyVisibleChanged: {
        if (energyVisible) energyStart.restart()
        else {
            energyStart.stop()
            _sampleProc.running = false
        }
    }
    // Skip pages crossed during navigation and let the opening frame finish.
    Timer {
        id: energyStart
        interval: 120
        onTriggered: if (root.energyVisible) _sampleProc.running = true
    }
    Process {
        id: _sampleProc
        command: ["python3", Quickshell.shellDir + "/tools/energy-usage/sample-processes.py"]
        stdout: SplitParser {
            onRead: line => {
                if (!root.energyVisible) return
                const top = JSON.parse(line)
                for (const item of top) {
                    const prior = root.topConsumers.find(row => row.name === item.name)
                    item.icon = prior ? prior.icon : IconResolver.byName(item.name)
                }
                root.topConsumers = top
                root.hasCollectedOnce = true
            }
        }
        onExited: {
            if (root.energyVisible) energyRetry.restart()
        }
    }
    Timer {
        id: energyRetry
        interval: 3000
        onTriggered: if (root.energyVisible && !_sampleProc.running) energyStart.restart()
    }
    Component.onCompleted: {

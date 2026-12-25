pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

// How much this computer can spare: what is prepared, kept and decoded. The look of the desktop stays with the
// profiles in RenderingState, which only the user changes; there too, only smallMotion asks for the tier.
Singleton {
    id: root
    readonly property var names: ["low", "balanced", "high"]
    readonly property string chosen: ShellConfig.options.performance.tier
    property real memoryGb: 0
    property int cores: 0
    // Until both files are read, and when they cannot be, the middle one.
    readonly property string detected: {
        if (memoryGb <= 0 || cores <= 0) return "balanced"
        // A machine sold with 4 or 8 GB reports a little less than that.
        if (memoryGb < 4.5 || cores <= 2) return "low"
        return memoryGb < 9 || cores <= 4 ? "balanced" : "high"
    }
    readonly property string tier: names.includes(chosen) ? chosen : detected

    // The applications need nearly all of the memory. What is only prepared or kept is given back then, before
    // the system swaps. It takes twice as much free memory, for a minute, to prepare it again.
    property bool scarce: false
    property int plentiful: 0
    function measure(totalKb, availableKb) {
        if (!totalKb || availableKb === undefined || chosen === "high") { scarce = false; return }
        const need = Math.max(409600, totalKb * .08)
        if (availableKb < need) { plentiful = 0; scarce = true }
        else if (scarce) {
            plentiful = availableKb > need * 2 ? plentiful + 1 : 0
            if (plentiful >= 6) scarce = false
        }
    }
    onScarceChanged: if (scarce) gc()

    // Limits for quicklook/preview_job.py, where the names are explained.
    readonly property var preview: ({
        low: {chunk: 32768, text: 2097152, direct: 8000000, animation: 300000, page: 1200, pageLimit: 2800, memory: 536870912, disk: 67108864, neighbours: 0},
        balanced: {},
        high: {direct: 40000000, animation: 800000, memory: 3221225472, disk: 536870912}
    })[scarce ? "low" : tier]
    // Prepared panels open faster and stay in memory, which a small machine needs for the applications.
    readonly property bool prepares: tier !== "low"

    FileView {
        id: memory
        path: "/proc/meminfo"
        onLoaded: {
            const total = Number(/^MemTotal:\s*(\d+)/m.exec(text())?.[1] || 0)
            root.memoryGb = total / 1048576
            root.measure(total, Number(/^MemAvailable:\s*(\d+)/m.exec(text())?.[1] || 0) || undefined)
        }
    }
    Timer { interval: 10000; running: true; repeat: true; onTriggered: memory.reload() }
    FileView {
        path: "/proc/cpuinfo"
        onLoaded: root.cores = (text().match(/^processor\s*:/gm) || []).length
    }
    IpcHandler {
        target: "tier"
        function status(): string { return JSON.stringify({tier: root.tier, detected: root.detected, chosen: root.chosen, scarce: root.scarce, memoryGb: root.memoryGb, cores: root.cores}) }
    }
}

import QtQuick
import Quickshell
import Quickshell.Io
import qs.services

// The user's files, newest first. The complete list stays on disk, where a worker searches it.
Scope {
    id: root

    property var newest: []
    // The search for a query has finished; its files are in matches(query).
    signal found(string query)

    readonly property var options: ShellConfig.options.spotlight
    readonly property int kept: 300
    readonly property string cache: "~/.cache/quickintosh/spotlight_file_index.txt"
    readonly property string excluded: {
        const names = Array.from(options.indexing.excludePaths, name => String(name).replace(/'/g, "")).filter(Boolean)
        return "\\( " + [".*", ...names].map(name => "-name '" + name + "'").join(" -o ") + " \\) -prune -o"
    }
    property bool loaded: false
    property string finishedQuery: ""
    property var finishedPaths: []

    function search(query, types) {
        const allowed = options.sources.files
        worker.extensions = allowed ? types : []
        worker.excludes = Array.from(options.indexing.excludePaths)
        finishedQuery = ""
        finishedPaths = []
        worker.queue(allowed ? query : "")
    }
    function matches(query) { return query === finishedQuery ? finishedPaths : [] }
    function rebuild() { scan.running = true }

    function load(text) {
        newest = text.trim().split("\n").filter(Boolean)
        loaded = true
    }
    function merge(text) {
        if (!loaded) return
        const fresh = new Set(text.trim().split("\n").filter(Boolean))
        if (fresh.size) newest = [...fresh, ...newest.filter(path => !fresh.has(path))].slice(0, kept)
    }

    onNewestChanged: worker.invalidate()

    SpotlightSearch {
        id: worker
        onResults: (query, paths) => {
            root.finishedQuery = query
            root.finishedPaths = paths
            root.found(query)
        }
    }

    Process {
        running: true
        command: ["bash", "-c", "idx=" + root.cache + "; [ -s \"$idx\" ] && head -n " + root.kept + " \"$idx\" || echo __EMPTY__"]
        stdout: StdioCollector { id: stored }
        onExited: {
            const text = stored.text.trim()
            if (text === "" || text === "__EMPTY__") root.rebuild()
            else root.load(text)
        }
    }

    // Reading a whole home folder must not hold up what the user does: it yields the processor and the
    // disk to everything else, and the list is replaced only when the new one is complete. The date of
    // the list says when the scan behind it began.
    readonly property string quietly: "renice -n 19 $$ >/dev/null 2>&1; ionice -c 3 -p $$ >/dev/null 2>&1; " +
        "idx=" + root.cache + "; mkdir -p ~/.cache/quickintosh; began=$(date +%s); tmp=$(mktemp \"$idx.XXXXXX\") || exit 1; trap 'rm -f \"$tmp\"' EXIT; "

    Process {
        id: scan
        command: ["bash", "-c", root.quietly +
            "find ~ " + root.excluded + " -type f -printf '%T@ %p\\n' 2>/dev/null | sort -rn | cut -d' ' -f2- > \"$tmp\"; " +
            "touch -d @$began \"$tmp\"; mv \"$tmp\" \"$idx\"; head -n " + root.kept + " \"$idx\""
        ]
        stdout: StdioCollector { id: scanned }
        onExited: code => { if (!code) root.load(scanned.text) }
    }

    // What changed since the last scan, and one minute more. That may have been before the last logout.
    Process {
        id: recentScan
        command: ["bash", "-c", root.quietly +
            "[ -e \"$idx\" ] || touch \"$idx\"; since=$(($(stat -c %Y \"$idx\") - 60)); " +
            "new=$(find ~ " + root.excluded + " -type f -newermt @$since -printf '%T@ %p\\n' 2>/dev/null | sort -rn | cut -d' ' -f2-); " +
            "if [ -n \"$new\" ]; then " +
            "printf '%s\\n' \"$new\" > \"$tmp\"; " +
            "grep -vFxf <(printf '%s\\n' \"$new\") \"$idx\" >> \"$tmp\"; " +
            "touch -d @$began \"$tmp\"; mv \"$tmp\" \"$idx\"; " +
            "head -n " + root.kept + " \"$idx\"; " +
            "else touch -d @$began \"$idx\"; fi"
        ]
        stdout: StdioCollector { id: recentlyScanned }
        onExited: code => { if (!code) root.merge(recentlyScanned.text) }
    }

    // While the memory is short, a game runs or nobody can see the desktop, the scan waits. It then
    // looks back over all of that time.
    readonly property bool mayScan: !HardwareTier.scarce && !GameMode.enabled && !SettingsPreferences.locked
    property bool due: false
    function lookForRecent() {
        due = !mayScan
        if (!due && !scan.running) recentScan.running = true
    }
    onMayScanChanged: if (mayScan && due) lookForRecent()

    Timer {
        interval: root.options.indexing.incrementalMinutes * 60 * 1000
        running: true
        repeat: true
        onTriggered: root.lookForRecent()
    }

    Timer {
        interval: root.options.indexing.fullReindexHours * 60 * 60 * 1000
        running: true
        repeat: true
        onTriggered: root.rebuild()
    }
}

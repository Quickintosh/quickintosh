pragma Singleton
import QtQuick

QtObject {
    readonly property string script: "/repo/setup.fish"
    readonly property string projectUrl: "https://example.invalid/quickintosh"
    readonly property string dataDir: "/data"
    readonly property string stateDir: "/state"
    property bool installed: false
    property bool busy: false
    property string runKind: ""
    property string notice: ""
    property var logLines: []
    readonly property bool logEmpty: !logLines.length
    property string action: ""
    function openPath(path) { action = path }
    function doctor() { action = "doctor" }
    function update() { action = "update" }
}

import QtQml

QtObject {
    property string version: ""
    readonly property list<string> command: [
        "notify-send", "--print-id", "--app-name=Quickintosh",
        "--action=default=Software Update", "--action=open=Software Update",
        "Quickintosh " + version, "A software update is available."
    ]
    signal delivered(string release)
    signal openRequested()

    function readLine(line: string): void {
        const value = line.trim()
        if (/^[1-9][0-9]*$/.test(value)) delivered(version)
        else if (value === "default" || value === "open") openRequested()
    }
}

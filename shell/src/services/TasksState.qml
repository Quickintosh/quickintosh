pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    id: model
    reloadableId: "tasksState"
    readonly property string directory: Quickshell.env("HOME") + "/.cache/quickshell"
    property var tasks: []
    // Resolve the first read before a shortcut can add a task to a cold model.
    Component.onCompleted: cache.text()
    readonly property var pending: tasks.filter(row => !row.done)
    readonly property var done: tasks.filter(row => row.done)

    // Keep the existing array format shared by Spotlight, widgets and the Island.
    FileView {
        id: cache
        path: model.directory + "/spotlight_todos.json"
        blockLoading: true
        watchChanges: true
        printErrors: false
        onLoaded: {
            try {
                const rows = JSON.parse(text())
                model.tasks = Array.isArray(rows) ? rows.filter(row => row && typeof row.text === "string") : []
            } catch (error) {
                model.tasks = []
            }
        }
        onFileChanged: reload()
        onLoadFailed: model.tasks = []
    }

    // Batch edits in a single event loop turn into one atomic replacement.
    function commit(rows) {
        tasks = rows
        Qt.callLater(persist)
    }
    function persist() { cache.setText(JSON.stringify(tasks)) }

    function addTask(text) {
        if (!text?.trim()) return
        let id = Date.now()
        while (tasks.some(row => row.id === id)) ++id
        commit([{id, text, done: false}, ...tasks])
    }
    function removeTask(id) { commit(tasks.filter(row => row.id !== id)) }
    function toggleTask(id) {
        commit(tasks.map(row => row.id === id ? Object.assign({}, row, {done: !row.done}) : row))
    }
}

pragma Singleton
pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    id: history

    property var chats: []
    property bool loaded: false
    // Retain the original on-disk location and schema across upgrades.
    readonly property string directory: Quickshell.env("HOME") + "/.config/macos-shell/ai-chats/"
    property var pending: []
    property bool active: false
    property int serial: 0

    function validId(id) {
        return typeof id === "string" && /^chat_[0-9]+_[0-9]+$/.test(id)
    }

    function readIndex(items) {
        const existing = Array.isArray(items) ? items.filter(row => row && validId(row.id)) : []
        const added = new Set(chats.map(row => row.id))
        chats = chats.concat(existing.filter(row => !added.has(row.id)))
        for (const job of pending) {
            if (job.name === "index") job.body = JSON.stringify(chats)
        }
        loaded = true
        pump()
    }

    Process {
        command: ["mkdir", "-p", "--", history.directory]
        running: true
        onExited: code => {
            if (code !== 0) {
                console.warn("Cannot create conversation directory")
                history.readIndex([])
                return
            }
            history.pending.unshift({name: "index", receive: rows => history.readIndex(rows)})
            history.pump()
        }
    }

    // One ordered stream keeps a read or deletion behind any writes to that chat.
    // Each write snapshots its input before the conversation can mutate again.
    function enqueue(job) {
        pending.push(job)
        if (loaded) pump()
    }

    function pump() {
        if (active || !pending.length) return
        active = true
        const job = pending.shift()
        if (job.remove) {
            removal.command = ["rm", "-f", "--"].concat(job.remove)
            removal.running = true
        } else {
            const file = document.createObject(history, {job})
            if (!job.receive) file.setText(job.body)
        }
    }

    function advance() {
        active = false
        Qt.callLater(history.pump)
    }

    Process {
        id: removal
        onExited: code => {
            if (code !== 0) console.warn("Could not remove a conversation file")
            history.advance()
        }
    }

    Component {
        id: document
        FileView {
            required property var job
            path: history.directory + job.name + ".json"
            preload: !!job.receive
            printErrors: false
            atomicWrites: true
            blockWrites: false

            function finish(value) {
                destroy()
                try {
                    if (job.receive) job.receive(value)
                } finally {
                    history.advance()
                }
            }
            onLoaded: {
                if (!job.receive) return
                let value = null
                try { value = JSON.parse(text()) } catch (_) {}
                finish(value)
            }
            onLoadFailed: if (job.receive) finish(null)
            onSaved: finish(null)
            onSaveFailed: {
                console.warn("Could not save conversation data")
                finish(null)
            }
        }
    }

    function persistIndex() {
        const last = pending[pending.length - 1]
        if (last && last.name === "index" && !last.receive) pending.pop()
        enqueue({name: "index", body: JSON.stringify(chats)})
    }

    function shorten(text) {
        return text.length <= 48 ? text : text.slice(0, 48) + "…"
    }

    function initialTitle(messages) {
        const prompt = messages.find(message => message.role === "user")
        if (!prompt) return "Nouvelle conversation"
        return shorten(prompt.content.trim().replace(/\s+/g, " ")) || "Sans titre"
    }

    function saveChat(messages, model, existingId) {
        if (!messages || !messages.length) return ""
        const now = Date.now()
        let id = existingId
        if (!validId(id)) {
            do { id = "chat_" + now + "_" + (++serial) }
            while (chats.some(row => row.id === id))
        }
        const previous = chats.find(row => row.id === id)
        const entry = {id, title: previous ? previous.title : initialTitle(messages),
                       updatedAt: now, messageCount: messages.length, titlePending: !previous}
        chats = [entry].concat(chats.filter(row => row.id !== id))
        // Only supersede an unsent snapshot when no read or deletion intervenes.
        const last = pending[pending.length - 1]
        const prior = pending[pending.length - 2]
        if (last && last.name === "index" && prior && prior.name === id && !prior.receive)
            pending.splice(pending.length - 2, 2)
        enqueue({name: id, body: JSON.stringify({messages, model: model || "", savedAt: now})})
        persistIndex()
        return id
    }

    function updateChatTitle(id, title) {
        const label = shorten(title.trim().replace(/\s+/g, " ").replace(/^["'“”]+|["'“”]+$/g, ""))
        const index = chats.findIndex(row => row.id === id)
        if (!label || index < 0) return
        const next = chats.slice()
        next[index] = Object.assign({}, next[index], {title: label, titlePending: false})
        chats = next
        persistIndex()
    }

    function loadChat(id, callback) {
        if (!validId(id)) { Qt.callLater(() => callback(null)); return }
        enqueue({name: id, receive: data => callback(data && Array.isArray(data.messages) ? data : null)})
    }

    function discard(rows) {
        if (!rows.length) return
        const files = rows.map(row => directory + row.id + ".json")
        persistIndex()
        for (let start = 0; start < files.length; start += 128)
            enqueue({remove: files.slice(start, start + 128)})
    }

    function deleteChat(id) {
        const removed = chats.filter(row => row.id === id)
        chats = chats.filter(row => row.id !== id)
        discard(removed)
    }

    function clearAllChats() {
        const removed = chats
        chats = []
        discard(removed)
    }
}

pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

// Keep the on-disk list compatible with existing clocks and the Island.
Singleton {
    id: schedule
    reloadableId: "alarmState"
    readonly property string filePath: [Quickshell.env("HOME"), ".config/quickintosh/core/alarms.json"].join("/")
    property alias alarms: store.list
    property string firingAlarmId: ""
    property double lastSlot: -1
    readonly property bool expecting: alarms.some(entry => entry.enabled)

    FileView {
        path: schedule.filePath
        adapter: JsonAdapter {
            id: store
            property list<var> list: []
        }
        watchChanges: true
        onAdapterUpdated: Qt.callLater(writeAdapter)
        onFileChanged: reload()
        onLoadFailed: error => {
            if (error === FileViewError.FileNotFound) writeAdapter()
        }
    }

    ClockChime { id: ringer; alarm: true }

    Timer {
        running: schedule.expecting
        repeat: true
        triggeredOnStart: true
        interval: 5000
        onTriggered: schedule.look()
    }

    // Each minute counts once, from the moment the saved alarms are there.
    function look() {
        const stamp = Date.now()
        const slot = Math.trunc(stamp / 60000)
        if (lastSlot === slot) return
        lastSlot = slot
        checkDue(new Date(stamp))
    }

    function checkDue(time) {
        const due = alarms.filter(entry =>
            entry.enabled && entry.minute === time.getMinutes() && entry.hour === time.getHours()
            && (!entry.repeatDays.length || entry.repeatDays.includes(time.getDay())))
        if (!due.length) return
        const once = new Set(due.filter(entry => !entry.repeatDays.length).map(entry => entry.id))
        if (once.size)
            alarms = alarms.map(entry => once.has(entry.id) ? Object.assign({}, entry, {enabled: false}) : entry)
        firingAlarmId = due[due.length - 1].id
        ringer.running = true
    }

    function addAlarm(hour, minute, label, repeatDays) {
        look() // One set for the minute that already runs is for tomorrow.
        let serial = Date.now()
        while (alarms.some(entry => entry.id === "alarm_" + serial)) ++serial
        const entry = {hour, minute, enabled: true, repeatDays: repeatDays || [],
                       label: label || "", id: "alarm_" + serial}
        alarms = [...alarms, entry]
    }

    function setAlarmEnabled(key, value) {
        if (value) look()
        alarms = alarms.map(entry => entry.id === key ? Object.assign({}, entry, {enabled: value}) : entry)
    }

    function removeAlarm(key) { alarms = alarms.filter(entry => entry.id !== key) }
    function dismissFiringAlarm() { firingAlarmId = "" }

    function snoozeFiringAlarm(minutes) {
        const later = new Date(Date.now() + 60000 * (minutes || 9))
        dismissFiringAlarm()
        addAlarm(later.getHours(), later.getMinutes(), "Rappel", [])
    }
}

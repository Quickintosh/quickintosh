import QtQuick
import QtTest
import "../modules/quickintosh/settings" as Settings

TestCase {
    id: testCase
    name: "UpdateNotice"

    Settings.UpdateNotice {
        id: notice
        version: "2026.12.13.2"
    }
    SignalSpy { id: delivered; target: notice; signalName: "delivered" }
    SignalSpy { id: opened; target: notice; signalName: "openRequested" }

    function init() {
        delivered.clear()
        opened.clear()
    }

    function test_activation_data() {
        return [{tag: "banner", action: "default"}, {tag: "button", action: "open"}]
    }

    function test_activation(data) {
        verify(notice.command.includes("--action=" + data.action + "=Software Update"))
        notice.readLine(data.action + "\n")
        compare(opened.count, 1)
        compare(delivered.count, 0)
    }

    function test_serverAcknowledgement() {
        verify(notice.command.includes("--print-id"))
        verify(notice.command.includes("Quickintosh " + notice.version))
        for (const line of ["", "0", "-1", "failed", "open settings", "13a"]) notice.readLine(line)
        compare(delivered.count, 0)
        notice.readLine(" 17\n")
        compare(delivered.count, 1)
        compare(delivered.signalArguments[0][0], notice.version)
        compare(opened.count, 0)
    }
}

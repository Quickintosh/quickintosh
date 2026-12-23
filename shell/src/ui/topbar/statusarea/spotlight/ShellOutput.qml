import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.services

// Runs the command typed after ">$" and shows what it wrote. One that needs a password goes to a terminal.
ColumnLayout {
    id: root

    property bool showing: false
    signal sentToTerminal()

    property string command: ""
    property string output: ""

    function run(text) {
        if (/^\s*sudo\b/.test(text)) {
            runInTerminal(text)
            sentToTerminal()
            return
        }
        command = text
        capture.command = ["bash", "-c", text]
        capture.running = true
    }

    function runInTerminal(text) {
        const script = "#!/usr/bin/env bash\n" + text + "\nstatus=$?\necho\nif [ $status -eq 0 ]; then echo '[terminé]'; else echo \"[erreur, code $status]\"; fi\nread -p 'Appuyez sur Entrée pour fermer'\n"
        terminal.command = ["bash", "-c",
            "script=~/.cache/quickshell/spotlight_shell_run.sh; mkdir -p ~/.cache/quickshell && printf %s \"$1\" > \"$script\" && chmod +x \"$script\" && " +
            "term=$(command -v foot || command -v kitty || command -v alacritty || command -v wezterm || command -v xterm); " +
            "\"$term\" -e \"$script\"", "bash", script]
        terminal.running = true
    }

    spacing: 6
    visible: showing

    Process { id: terminal }

    Process {
        id: capture
        stdout: StdioCollector { id: written }
        stderr: StdioCollector { id: complaints }
        onExited: {
            let text = written.text
            if (complaints.text.trim() !== "") text += (text.trim() !== "" ? "\n\n--- erreurs ---\n" : "") + complaints.text
            root.output = text.trim() === "" ? "(aucune sortie)" : text
            root.showing = true
        }
    }

    component Button: Rectangle {
        id: button
        property alias text: label.text
        signal clicked()
        width: label.implicitWidth + 16
        height: 24
        radius: 12
        color: Theme.fillControl
        Text {
            id: label
            anchors.centerIn: parent
            color: Theme.textPrimary
            opacity: 0.75
            font.pixelSize: 11
        }
        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: button.clicked()
        }
    }

    RowLayout {
        Layout.fillWidth: true
        spacing: 8

        Text {
            Layout.fillWidth: true
            text: I18n.tr("$ ") + root.command
            color: Theme.textPrimary
            font.family: "SF Pro Text"
            font.pixelSize: 13
            font.weight: Font.DemiBold
            elide: Text.ElideRight
        }

        Button {
            text: I18n.tr("Copier")
            onClicked: Quickshell.execDetached(["bash", "-c", "printf %s \"$1\" | wl-copy", "bash", root.output])
        }

        Button {
            text: I18n.tr("Fermer (Échap)")
            onClicked: root.showing = false
        }
    }

    Rectangle {
        Layout.fillWidth: true
        Layout.fillHeight: true
        radius: 12
        color: "#20000000"
        clip: true

        Flickable {
            anchors.fill: parent
            anchors.margins: 10
            contentWidth: width
            contentHeight: content.implicitHeight
            boundsBehavior: Flickable.StopAtBounds
            clip: true

            Text {
                id: content
                width: parent.width
                text: root.output
                color: Theme.textPrimary
                font.family: "SF Mono"
                font.pixelSize: 12
                wrapMode: Text.Wrap
                textFormat: Text.PlainText
            }
        }
    }
}

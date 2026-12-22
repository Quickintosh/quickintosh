// Quickintosh setup window. It runs before anything but Nix is installed, on the person's current
// desktop (GNOME, KDE, Cinnamon, Xfce…; Wayland or X11) with Qt's software renderer, so no host GPU
// driver matters. It only writes the plan; the installer does the work after "Install".
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import "Strings.js" as S

ShellRoot {
    id: app

    property string lang: ["pt", "en", "es"].indexOf(Quickshell.env("QUICKINTOSH_INSTALL_LANG")) >= 0
        ? Quickshell.env("QUICKINTOSH_INSTALL_LANG") : "en"
    property var host: ({})
    property int page: 0
    property string mode: "default"
    property var remove: []
    property bool autologin: false
    property var apps: ({ ardia: false, spotify: true, discord: true, kdeconnect: false, bluetooth: true })
    property bool finishing: false

    readonly property var others: Object.keys(host.desktops || {}).filter(d => d !== "quickintosh").sort()
    readonly property var removable: (host.removable || []).filter(d => others.indexOf(d) >= 0)
    readonly property var kept: others.filter(d => removable.indexOf(d) < 0)
    readonly property var pages: ["welcome", "system", "desktop", "login", "apps", "summary"]

    // Quickintosh's light look: system-gray surfaces, the shell's default blue accent, Inter (fonts.conf).
    QtObject {
        id: look
        readonly property color paper: "#f5f5f7"
        readonly property color mist: "#e8e8ed"
        readonly property color ink: "#1d1d1f"
        readonly property color muted: "#6e6e73"
        readonly property color sea: "#0a84ff"
        readonly property color line: "#d2d2d7"
        function title(size) { return Qt.font({ family: "Inter", pixelSize: size, weight: Font.DemiBold }) }
        function body(size, strong) { return Qt.font({ family: "Inter", pixelSize: size, weight: strong ? Font.Medium : Font.Normal }) }
    }

    function tr(key) { return S.tr(lang, key) }
    function desktopName(d) { return S.desktops[d] || d }
    function managerName(m) { return m === "none" ? tr("no_login_screen") : (S.managers[m] || m) }
    function setApp(name, on) { var a = Object.assign({}, apps); a[name] = on; apps = a }
    function toggleRemove(d) {
        var r = remove.slice(), i = r.indexOf(d)
        if (i >= 0) r.splice(i, 1); else r.push(d)
        remove = r
    }

    // The same list the terminal prints (installer/engine/apply.py summary).
    function summary() {
        var lines = ["• " + tr("s_packages").replace("{}", host.name || "Linux")]
        var switches = mode === "replace" && remove.some(d => (S.owned[d] || []).indexOf(host.display_manager) >= 0)
        lines.push("• " + (mode === "add" ? tr("s_add") : switches ? tr("s_switch").replace("{0}", managerName(host.display_manager)).replace("{1}", S.managers[S.replacement[host.family] || "lightdm"])
                           : host.display_manager === "none" ? tr("s_default_tty")
                           : tr("s_default").replace("{}", managerName(host.display_manager))))
        if (autologin && mode !== "add") lines.push("• " + tr("s_autologin"))
        if (others.indexOf("omarchy") >= 0 && mode !== "add") lines.push("• " + tr("omarchy_stays"))
        if (mode === "replace") remove.forEach(d => lines.push("• " + tr("s_remove").replace("{}", desktopName(d))))
        if (host.userns_restricted) lines.push("• " + tr("s_apparmor"))
        var chosen = Object.keys(apps).filter(a => apps[a]).map(a => S.apps[a])
        if (chosen.length) lines.push("• " + tr("s_apps").replace("{}", chosen.join(", ")))
        return lines
    }

    function finish(install) {
        if (finishing) return
        finishing = true
        var plan = install ? {
            schema: 1, user: Quickshell.env("QUICKINTOSH_USER"), lang: lang,
            desktop: mode === "replace" && remove.length === 0 ? "default" : mode,
            remove: mode === "replace" ? remove : [], autologin: mode !== "add" && autologin,
            apps: apps, host: host
        } : { cancel: true }
        planFile.setText(JSON.stringify(plan, null, 1))
    }

    FileView {
        path: Quickshell.env("QUICKINTOSH_HOST")
        blockLoading: true
        onLoaded: app.host = JSON.parse(text())
    }
    FileView {
        id: planFile
        path: Quickshell.env("QUICKINTOSH_PLAN")
        atomicWrites: true
        printErrors: false  // the plan does not exist until it is written
        onSaved: Qt.quit()
        onSaveFailed: Qt.quit()
    }

    // Tests only: QUICKINTOSH_WIZARD_SHOTS=DIR saves every page as DIR/LANG-N.png, then presses Install.
    Timer {
        id: shots
        readonly property string folder: Quickshell.env("QUICKINTOSH_WIZARD_SHOTS") || ""
        running: folder !== ""
        interval: 700
        repeat: true
        onTriggered: {
            running = false
            if (app.removable.length) { app.mode = "replace"; app.remove = [app.removable[0]] }
            app.autologin = true
            var page = app.page
            pageArea.grabToImage(r => {
                r.saveToFile(folder + "/" + app.lang + "-" + page + ".png")
                if (page === app.pages.length - 1) app.finish(true)
                else { app.page = page + 1; shots.restart() }
            })
        }
    }

    FloatingWindow {
        id: window
        title: "Quickintosh"
        implicitWidth: 860
        implicitHeight: 580
        minimumSize: Qt.size(760, 540)
        color: look.paper
        onVisibleChanged: if (!visible) app.finish(false)

        Rectangle {
            id: pageArea
            anchors.fill: parent
            color: look.paper

        RowLayout {
            anchors.fill: parent
            spacing: 0

            // Steps, like the macOS installer.
            Rectangle {
                Layout.fillHeight: true
                Layout.preferredWidth: 220
                color: look.mist
                Column {
                    anchors { fill: parent; margins: 28; topMargin: 36 }
                    spacing: 6
                    Text { text: "Quickintosh"; font: look.title(22); color: look.ink; bottomPadding: 22 }
                    Repeater {
                        model: app.pages
                        delegate: Row {
                            required property int index
                            required property string modelData
                            spacing: 10
                            height: 30
                            Rectangle {
                                width: 9; height: 9; radius: 4.5
                                anchors.verticalCenter: parent.verticalCenter
                                color: index < app.page ? look.sea : index === app.page ? look.ink : look.line
                            }
                            Text {
                                anchors.verticalCenter: parent.verticalCenter
                                text: app.tr("step_" + modelData)
                                font: look.body(14, index === app.page)
                                color: index <= app.page ? look.ink : look.muted
                            }
                        }
                    }
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.margins: 36
                spacing: 18

                Text {
                    Layout.fillWidth: true
                    text: app.tr("title_" + app.pages[app.page])
                    font: look.title(26)
                    color: look.ink
                    wrapMode: Text.WordWrap
                }

                Loader {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    sourceComponent: [welcomePage, systemPage, desktopPage, loginPage, appsPage, summaryPage][app.page]
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 10
                    Button { label: app.tr("cancel"); onClicked: app.finish(false) }
                    Item { Layout.fillWidth: true }
                    Button { label: app.tr("back"); visible: app.page > 0; onClicked: app.page -= 1 }
                    Button {
                        primary: true
                        label: app.page === app.pages.length - 1 ? app.tr("install") : app.tr("continue")
                        enabled: !(app.page === 2 && app.mode === "replace" && app.remove.length === 0)
                        onClicked: {
                            if (app.page === app.pages.length - 1) app.finish(true)
                            else app.page += (app.page === 2 && app.mode === "add") ? 2 : 1
                        }
                    }
                }
            }
        }
        }
    }

    Component {
        id: welcomePage
        Column {
            spacing: 16
            Paragraph { text: app.tr("welcome_text") }
            Text { text: app.tr("language"); font: look.body(13, true); color: look.muted; topPadding: 8 }
            Row {
                spacing: 8
                Repeater {
                    model: [["pt", "Português"], ["en", "English"], ["es", "Español"]]
                    delegate: Choice {
                        required property var modelData
                        width: 150
                        label: modelData[1]
                        checked: app.lang === modelData[0]
                        onClicked: app.lang = modelData[0]
                    }
                }
            }
        }
    }

    Component {
        id: systemPage
        Column {
            spacing: 10
            Fact { name: app.tr("system"); value: app.host.name || "" }
            Fact { name: app.tr("found"); value: app.others.map(app.desktopName).join(", ") || app.tr("none") }
            Fact { name: app.tr("login_screen"); value: app.managerName(app.host.display_manager) }
            Fact { name: app.tr("graphics"); value: (app.host.gpus || []).map(g => ({ intel: "Intel", amd: "AMD", nvidia: "NVIDIA" })[g] || g).join(" + ") || "—" }
            Fact { name: app.tr("free_space"); value: (app.host.free_gib || 0) + " GB" }
            Paragraph { visible: (app.host.free_gib || 0) < 25; text: app.tr("low_space"); color: "#a23a2a" }
        }
    }

    Component {
        id: desktopPage
        Column {
            spacing: 10
            Choice {
                width: parent.width; label: app.tr("mode_default"); detail: app.tr("mode_default_detail")
                badge: app.tr("recommended"); checked: app.mode === "default"; onClicked: app.mode = "default"
            }
            Choice {
                width: parent.width; label: app.tr("mode_add"); detail: app.tr("mode_add_detail")
                checked: app.mode === "add"; onClicked: app.mode = "add"
            }
            Choice {
                visible: app.removable.length > 0
                width: parent.width; label: app.tr("mode_replace"); detail: app.tr("mode_replace_detail")
                checked: app.mode === "replace"; onClicked: app.mode = "replace"
            }
            Flow {
                visible: app.mode === "replace"
                width: parent.width
                spacing: 8
                leftPadding: 16
                Repeater {
                    model: app.removable
                    delegate: Toggle {
                        required property string modelData
                        width: 220
                        label: app.desktopName(modelData)
                        checked: app.remove.indexOf(modelData) >= 0
                        onClicked: app.toggleRemove(modelData)
                    }
                }
            }
            Paragraph {
                visible: app.mode === "replace" && app.kept.length > 0
                text: app.kept.map(d => app.tr("not_removable").replace("{}", app.desktopName(d))).join(" ")
                color: look.muted
            }
        }
    }

    Component {
        id: loginPage
        Column {
            spacing: 12
            Paragraph { text: app.tr("login_text").replace("{}", app.managerName(app.host.display_manager)) }
            Toggle { width: parent.width; label: app.tr("q_autologin"); checked: app.autologin; onClicked: app.autologin = !app.autologin }
        }
    }

    Component {
        id: appsPage
        Column {
            spacing: 8
            Repeater {
                model: ["ardia", "spotify", "discord", "kdeconnect", "bluetooth"]
                delegate: Toggle {
                    required property string modelData
                    width: parent.width
                    label: app.tr("q_" + modelData)
                    checked: app.apps[modelData]
                    onClicked: app.setApp(modelData, !app.apps[modelData])
                }
            }
        }
    }

    Component {
        id: summaryPage
        Column {
            spacing: 8
            Repeater {
                model: app.summary()
                delegate: Paragraph { required property string modelData; text: modelData }
            }
            Paragraph { topPadding: 12; text: app.tr("s_undo"); color: look.muted; font: look.body(12) }
        }
    }

    // --- Small controls ---------------------------------------------------------------------------
    component Paragraph: Text {
        width: parent ? parent.width : 400
        wrapMode: Text.WordWrap
        font: look.body(15)
        color: look.ink
        lineHeight: 1.25
    }
    component Fact: Row {
        property string name
        property string value
        spacing: 12
        Text { width: 170; text: name; font: look.body(14); color: look.muted }
        Text { text: value; font: look.body(14, true); color: look.ink }
    }
    component Button: Rectangle {
        id: button
        property string label
        property bool primary: false
        signal clicked
        implicitWidth: Math.max(110, caption.implicitWidth + 36)
        implicitHeight: 36
        radius: 9
        opacity: enabled ? 1 : 0.45
        color: primary ? (area.pressed ? Qt.darker(look.sea, 1.2) : look.sea) : (area.pressed ? look.line : look.mist)
        border.color: primary ? "transparent" : look.line
        Text { id: caption; anchors.centerIn: parent; text: button.label; font: look.body(14, true); color: button.primary ? "white" : look.ink }
        MouseArea { id: area; anchors.fill: parent; enabled: button.enabled; cursorShape: Qt.PointingHandCursor; onClicked: button.clicked() }
        Keys.onReturnPressed: clicked()
    }
    component Choice: Rectangle {
        id: choice
        property string label
        property string detail
        property string badge
        property bool checked
        signal clicked
        implicitHeight: content.implicitHeight + 24
        radius: 12
        color: checked ? "#e8f2ff" : "white"
        border.color: checked ? look.sea : look.line
        border.width: checked ? 2 : 1
        Column {
            id: content
            anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 16 }
            spacing: 3
            Row {
                spacing: 8
                Text { text: choice.label; font: look.body(15, true); color: look.ink }
                Text { visible: choice.badge !== ""; text: choice.badge; font: look.body(12, true); color: look.sea }
            }
            Text { visible: choice.detail !== ""; width: parent.width; text: choice.detail; wrapMode: Text.WordWrap; font: look.body(13); color: look.muted }
        }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: choice.clicked() }
    }
    component Toggle: Rectangle {
        id: toggle
        property string label
        property bool checked
        signal clicked
        implicitHeight: 48
        radius: 10
        color: "white"
        border.color: look.line
        Text {
            anchors { left: parent.left; leftMargin: 16; right: knob.left; rightMargin: 12; verticalCenter: parent.verticalCenter }
            text: toggle.label; elide: Text.ElideRight; font: look.body(14); color: look.ink
        }
        Rectangle {
            id: knob
            anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
            width: 40; height: 24; radius: 12
            color: toggle.checked ? look.sea : look.line
            Rectangle {
                width: 20; height: 20; radius: 10; y: 2
                x: toggle.checked ? parent.width - width - 2 : 2
                color: "white"
                Behavior on x { NumberAnimation { duration: 120 } }
            }
        }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: toggle.clicked() }
    }
}

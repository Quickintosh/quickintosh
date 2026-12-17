    ContentSection {
        id: desktopOptions
        title: I18n.tr("Windows & Apps")
        readonly property var prefs: SettingsPreferences.stageManager
        readonly property string http: "x-scheme-handler/http"
        readonly property var browsers: (SettingsState.data.apps?.apps || []).filter(a => a.browser)
        readonly property int browserIndex: browsers.findIndex(a => a.id === SettingsState.data.apps?.defaults?.[http])
        function refresh() { if (visible && SettingsState.ready) SettingsState.query("apps", true) }
        Component.onCompleted: refresh()
        onVisibleChanged: refresh()
        Connections {
            target: SettingsState
            function onReadyChanged() { desktopOptions.refresh() }
            function onCompleted(name, result) {
                if (name !== "default-app") return
                const next = Object.assign({}, SettingsPreferences.defaultApps)
                next[result.mime] = result.app
                SettingsPreferences.defaultApps = next
                desktopOptions.refresh()
            }
            function onFailed(name, message) { if (name === "default-app") desktopOptions.refresh() }
        }
        Connections {
            target: DesktopEntries
            ignoreUnknownSignals: true
            function onApplicationsChanged() { desktopOptions.refresh() }
        }
        component ActionButton: Button {
            id: action
            property bool primary: false
            implicitHeight: 26
            implicitWidth: Math.max(68, contentItem.implicitWidth + 24)
            background: Rectangle {
                radius: 6
                color: action.primary ? Theme.accent : action.hovered ? Theme.fillHover : Theme.fillRow
                border.color: action.visualFocus ? Theme.accent : "#26808080"
                opacity: action.down ? .7 : 1
            }
            contentItem: Text {
                text: action.text
                font.family: "SF Pro Text"; font.pixelSize: 13
                color: action.primary ? "white" : Theme.textPrimary
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
            }
        }
        RowLayout {
            Layout.fillWidth: true
            ConfigSwitch {
                text: "Stage Manager"
                checked: desktopOptions.prefs.enabled
                onToggled: v => desktopOptions.prefs.enabled = v
            }
            ActionButton {
                objectName: "customize-stage"
                property bool dialogVisible: customize.visible
                text: I18n.tr("Customize…")
                onClicked: customize.open()
            }
        }
        RowLayout {
            Layout.fillWidth: true
            CFText { text: I18n.tr("Default web browser"); Layout.fillWidth: true; wrapMode: Text.WordWrap; font.pixelSize: 13 }
            TahoeCombo {
                Layout.maximumWidth: 230
                iconSources: desktopOptions.browsers.map(browser => {
                    const custom = Dock.DockIcons.overrideFor(browser.id)
                    if (custom || browser.iconPng) return custom || browser.iconPng
                    const path = Dock.DockIcons.forApp(browser)
                    return /\.png$/i.test(path) ? path : ""
                })
                objectName: "desktop-browser"
                model: desktopOptions.browsers.map(a => a.name)
                currentIndex: desktopOptions.browserIndex
                displayText: currentIndex >= 0 ? currentText : I18n.tr("None")
                enabled: count > 0 && !SettingsState.changing
                onActivated: i => {
                    const browser = desktopOptions.browsers[i]
                    if (browser) SettingsState.change("default-app", {mime: desktopOptions.http, app: browser.id})
                }
            }
        }
        Popup {
            id: customize
            objectName: "stage-customization"
            parent: Overlay.overlay
            anchors.centerIn: parent
            width: Math.min(448, parent.width - 24)
            padding: 18
            implicitHeight: contentItem.implicitHeight + 36
            modal: true; focus: true
            closePolicy: Popup.CloseOnEscape
            Overlay.modal: Rectangle { color: "#66000000" }
            background: Rectangle {
                radius: 15
                color: Theme.isLight ? "#f5f5f7" : "#23252b"
                border.color: Theme.isLight ? "#28000000" : "#32ffffff"
            }
            contentItem: ColumnLayout {
                spacing: 14
                Rectangle {
                    Layout.alignment: Qt.AlignHCenter
                    Layout.preferredWidth: 184; Layout.preferredHeight: 112
                    radius: 5; color: "#385aaa"
                    Image {
                        anchors { top: parent.top; right: parent.right; topMargin: 9; rightMargin: 5 }
                        source: desktopOptions.prefs.desktopItems ? "file://" + Quickshell.shellDir + "/assets/control-gallery/stageManager.png" : ""
                        fillMode: Image.PreserveAspectFit; sourceSize: Qt.size(28,28)
                        width: 16; height: 16
                    }
                    Repeater {
                        model: 3
                        Rectangle {
                            required property int index
                            x: desktopOptions.prefs.recents ? 7 : -2
                            y: 12 + index * 30; width: 25; height: 21; radius: 3
                            color: ["#99c6ee","#c0a4e9","#97ddc9"][index]
                            opacity: desktopOptions.prefs.recents ? 1 : 0
                            Behavior on opacity { NumberAnimation { duration: ShellMotion.duration(180) } }
                            Behavior on x { NumberAnimation { duration: ShellMotion.duration(180) } }
                        }
                    }
                    Repeater {
                        model: 2
                        Rectangle {
                            required property int index
                            x: (desktopOptions.prefs.recents ? 43 : 29) + index * 12
                            y: 10 + index * 10; width: 102; height: 76; radius: 5
                            color: index ? "#202d56" : "#a1b3e8"
                            border.color: "#48ffffff"
                            opacity: index || desktopOptions.prefs.together ? 1 : 0
                            Behavior on opacity { NumberAnimation { duration: ShellMotion.duration(180) } }
                            Behavior on x { NumberAnimation { duration: ShellMotion.duration(180) } }
                        }
                    }
                }
                ConfigSwitch {
                    text: I18n.tr("Recent applications")
                    checked: desktopOptions.prefs.recents
                    onToggled: v => desktopOptions.prefs.recents = v
                }
                ConfigSwitch {
                    text: I18n.tr("Desktop items")
                    checked: desktopOptions.prefs.desktopItems
                    onToggled: v => desktopOptions.prefs.desktopItems = v
                }
                RowLayout {
                    Layout.fillWidth: true
                    CFText { Layout.fillWidth: true; text: I18n.tr("Show windows from an application"); font.pixelSize: 13; wrapMode: Text.WordWrap }
                    TahoeCombo {
                        model: [I18n.tr("All at Once"), I18n.tr("One at a Time")]
                        currentIndex: desktopOptions.prefs.together ? 0 : 1
                        onActivated: i => desktopOptions.prefs.together = i === 0
                    }
                }
                ActionButton {
                    Layout.alignment: Qt.AlignRight
                    primary: true; text: I18n.tr("OK")
                    onClicked: customize.close()
                }
            }
        }
    }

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
        RowLayout {
            Layout.fillWidth: true
            ConfigSwitch {
                text: "Stage Manager"
                checked: desktopOptions.prefs.enabled
                onToggled: v => SettingsPreferences.requestStageManager(v)
            }
            TahoeButton {
                objectName: "customize-stage"
                property bool dialogVisible: customize.visible
                text: I18n.tr("Customize…")
                onClicked: customize.present()
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Text {
                text: I18n.tr("Default web browser")
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                font.family: "SF Pro Text"
                font.pixelSize: 13
                color: Theme.textPrimary
            }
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
        StageManagerDialog {
            id: customize
            owner: desktopOptions
        }
    }

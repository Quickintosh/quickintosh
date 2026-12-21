        SettingsRow {
            objectName: "wifi-join-networks"
            label: I18n.tr("Ask to Join Networks")
            description: I18n.tr("Notify me when no known network is available.")
            kind: "choice"
            choices: [I18n.tr("Off"), I18n.tr("Notify")]
            selection: ShellConfig.options.wifiJoin.notify ? 1 : 0
            onPicked: index => ShellConfig.options.wifiJoin.notify = index === 1
        }
        SettingsRow {
            objectName: "wifi-join-personal"
            label: I18n.tr("Join Personal Hotspots")
            description: I18n.tr("Use a saved personal hotspot when no other known network is available.")
            kind: "choice"
            choices: [I18n.tr("Never"), I18n.tr("Ask"), I18n.tr("Automatic")]
            selection: Math.max(0, ["never", "ask", "auto"].indexOf(ShellConfig.options.wifiJoin.personal))
            onPicked: index => ShellConfig.options.wifiJoin.personal = ["never", "ask", "auto"][index]
        }
    }

    component PersonalProfile: ConfigSwitch {
        id: personalRow
        required property var profile
        readonly property string profileName: profile.name === profile.ssid ? profile.name : profile.ssid + " (" + profile.name + ")"
        text: profileName
        description: I18n.tr("Personal Hotspot")
        checked: profile.personal
        enabled: !NetworkManager.marking && !NetworkManager.simulating
        onToggled: value => NetworkManager.markPersonal(profile.uuid, value)
        Connections {
            target: NetworkManager
            function onMarkingChanged() {
                if (!NetworkManager.marking) personalRow.checked = Qt.binding(() => personalRow.profile.personal)
            }
        }
    }
    ContentSection {
        title: I18n.tr("Saved Networks")
        visible: !NetworkManager.simulating && NetworkManager.savedWifi.length > 0
        Repeater {
            model: NetworkManager.savedWifi
            delegate: PersonalProfile {
                required property var modelData
                profile: modelData
            }
        }
    }
    Connections {
        target: NetworkManager
        function onProfileErrorChanged() {
            if (NetworkManager.profileError) SettingsState.error = I18n.tr("Could not update the saved network.")
        }
    }
    Component.onCompleted: NetworkManager.refreshKnownNetworks()

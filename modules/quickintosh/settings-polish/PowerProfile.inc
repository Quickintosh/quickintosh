    readonly property string powerProfile: options.battery.powerProfile
    readonly property bool profileBusy: _getProfileProc.running || _setProfileProc.running || pendingProfile !== ""
    property string pendingProfile: ""
    property string pendingRule: ""
    property string profileError: ""
    property bool profileAvailable: false
    function setPowerProfile(profileId,rule) {
        if (profileBusy || !["balanced","performance","power-saver"].includes(profileId)) return
        profileError = ""
        pendingProfile = profileId
        pendingRule = rule || ""
        _setProfileProc.running = true
    }
    function profileFailed() {
        pendingProfile = ""
        pendingRule = ""
        profileError = "Could not confirm the power profile."
    }
    function verifyProfile() {
        if (!_getProfileProc.running && !_setProfileProc.running) _getProfileProc.running = true
    }
    Process {
        id: _setProfileProc
        command: ["sh","-c",'exec powerprofilesctl set "$1"',"profile",root.pendingProfile]
        onExited: code => {
            if (code !== 0) root.profileFailed()
            else _getProfileProc.running = true
        }
    }
    Process {
        id: _getProfileProc
        command: ["sh","-c","exec powerprofilesctl get"]
        stdout: StdioCollector { id: profileOutput }
        onExited: code => {
            const reported = profileOutput.text.trim()
            root.profileAvailable = code === 0 && ["balanced","performance","power-saver"].includes(reported)
            if (root.profileAvailable) root.options.battery.powerProfile = reported
            if (!root.pendingProfile) { if (root.profileAvailable) root.profileError = ""; return }
            if (!root.profileAvailable || root.pendingProfile !== reported) {
                root.profileFailed()
                return
            }
            root.options.battery.lowPowerRule = root.pendingRule
            root.pendingRule = ""
            root.pendingProfile = ""
            root.profileError = ""
        }
    }

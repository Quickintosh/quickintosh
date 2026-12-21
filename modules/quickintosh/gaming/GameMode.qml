pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland

// Desktop Game Mode changes shell effects and compositor rendering only.
// The console owns a separate, temporary compositor and power lease.
Singleton {
    id: root
    property bool manual: false
    property bool quickGaming: false
    readonly property bool enabled: manual || quickGaming
    readonly property bool supported: !!Quickshell.env("HYPRLAND_INSTANCE_SIGNATURE")
    property bool pending:false

    function toggle() { if(!quickGaming) manual=!manual }
    function enable() { if(!quickGaming) manual=true }
    function disable() { if(!quickGaming) manual=false }
    function restore() { if(ShellConfig.ready) manual=ShellConfig.options.session.gameMode }
    Component.onCompleted: restore()
    Connections {
        target: ShellConfig
        function onReadyChanged() { root.restore() }
    }
    onManualChanged: {
        if (ShellConfig.ready) ShellConfig.options.session.gameMode=manual
        apply()
    }
    onQuickGamingChanged: if(!quickGaming && pending) Qt.callLater(apply)
    Connections {
        target:Hyprland
        enabled:root.manual && root.supported
        function onRawEvent(event) {
            if (event.name==="configreloaded") Qt.callLater(root.apply)
        }
    }

    // Save the actual values on the compositor, including asymmetric gaps.
    // This survives shell reloading and never reloads the user's entire config.
    readonly property string start:`do
        if not __quickintosh_desktop_game then
            local changes = {
                animations = { enabled = false },
                general = { border_size = 0, gaps_in = 0, gaps_out = 0, allow_tearing = true },
                decoration = { rounding = 0, shadow = { enabled = false }, blur = { enabled = false } }
            }
            local function snapshot(keys, prefix)
                local values = {}
                for key, value in pairs(keys) do
                    if type(value) == "table" then
                        values[key] = snapshot(value, prefix .. key .. ":")
                    else
                        values[key] = hl.get_config(prefix .. key)
                    end
                end
                return values
            end
            local previous = snapshot(changes, "")
            local glass = hl.plugin and hl.plugin.hyprglass
            local options = { enabled = false, layers = { enabled = false } }
            local material = glass and snapshot(options, "plugin:hyprglass:")
            __quickintosh_desktop_game = function()
                hl.config(previous)
                if material and hl.plugin and hl.plugin.hyprglass then
                    hl.plugin.hyprglass.config(material)
                end
            end
            hl.config(changes)
            if glass then glass.config(options) end
        end
    end`
    readonly property string stop:`if __quickintosh_desktop_game then
        local restore = __quickintosh_desktop_game
        __quickintosh_desktop_game = nil
        restore()
    end`
    function apply() {
        if (!supported) return
        if (quickGaming || command.running) {pending=true;return}
        pending=false
        command.command=["hyprctl","eval",manual ? start : stop]
        command.running=true
    }
    Process {
        id:command
        onExited:code=>{
            if(code!==0)console.warn("Game Mode compositor settings failed")
            if(root.pending)Qt.callLater(root.apply)
        }
    }
}

pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// Only optional actions are stored. Home, current game and exit are always
// available. An unknown setting can never dispatch a command.
QtObject {
    readonly property var defaults: [
        {key:"progress",icon:"award",label:I18n.tr("Achievements")},
        {key:"capture",icon:"camera",label:I18n.tr("Captures")},
        {key:"social",icon:"users",label:I18n.tr("Friends")},
        {key:"inbox",icon:"bell",label:I18n.tr("Notifications")},
        {key:"music",icon:"music",label:I18n.tr("Music")},
        {key:"downloads",icon:"download",label:I18n.tr("Downloads")},
        {key:"sound",icon:"volume-2",label:I18n.tr("Sound")},
        {key:"tools",icon:"sliders",label:I18n.tr("Quick settings")}
    ]
    readonly property var rows: decode(SettingsPreferences.accessibility.gamingShortcuts)
    function decode(value) {
        const result=[]
        const unused=defaults.slice()
        for(const name of (typeof value==="string"?value:"").slice(0,256).split(",")) {
            const hidden=name.startsWith("-")
            const key=hidden ? name.slice(1):name
            const pos=unused.findIndex(item=>item.key===key)
            if(pos>=0)result.push(Object.assign({hidden:hidden},unused.splice(pos,1)[0]))
        }
        return result.concat(unused)
    }
    function save(items) {
        SettingsPreferences.accessibility.gamingShortcuts=items.map(item=>(item.hidden?"-":"")+item.key).join(",")
    }
    function reset() {SettingsPreferences.accessibility.gamingShortcuts=""}
}

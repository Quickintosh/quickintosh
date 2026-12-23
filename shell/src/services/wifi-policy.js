// The normal NetworkManager autoconnect path always gets first choice.
function decide(profiles, networks, mode, notify) {
    const nearby = profiles.filter(p => p.available && networks.some(n => n.ssid === p.ssid))
    if (nearby.some(p => !p.personal && p.auto)) return null
    const personal = nearby.filter(p => p.personal)
    if (personal.length && (mode === "auto" || mode === "ask")) {
        const strength = p => networks.find(n => n.ssid === p.ssid).strength
        personal.sort((a, b) => strength(b) - strength(a) || a.uuid.localeCompare(b.uuid))
        return { action: mode, uuid: personal[0].uuid, name: personal[0].ssid }
    }
    if (notify && !nearby.length && networks.some(n => !profiles.some(p => p.ssid === n.ssid)))
        return { action: "notify", uuid: "", name: "" }
    return null
}

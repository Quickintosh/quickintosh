.pragma library

function normalizeKey(value) {
    const raw = String(value || "").trim().toLowerCase()
    if (!raw) return ""
    return raw
        .replace(/\.desktop$/, "")
        .replace(/[^a-z0-9._-]+/g, "-")
        .replace(/^-+|-+$/g, "")
}

function shortKey(value) {
    const key = normalizeKey(value)
    if (!key) return ""
    const parts = key.split(".")
    return parts[parts.length - 1]
}

function isDockerText(value) {
    return /(?:^|[/_. -])docker(?:$|[/_. -])/i.test(String(value || ""))
}

function trayKeySet(trayItems) {
    const keys = new Set()
    const list = trayItems || []
    for (let i = 0; i < list.length; i++) {
        const item = list[i]
        if (!item) continue
        const candidates = [item.id, item.title, item.tooltipTitle, item.iconName]
        for (let j = 0; j < candidates.length; j++) {
            const k = normalizeKey(candidates[j])
            if (k) {
                keys.add(k)
                keys.add(shortKey(k))
            }
            if (isDockerText(candidates[j])) keys.add("docker")
        }
    }
    return keys
}

function matchesAnyKey(key, knownKeys) {
    if (!key || !knownKeys) return false
    const norm = normalizeKey(key)
    const last = shortKey(norm)
    if (knownKeys.has(norm) || knownKeys.has(last)) return true
    if (isDockerText(norm) && knownKeys.has("docker")) return true
    return false
}

function toplevelInfo(toplevel) {
    if (!toplevel) return null
    const ipc = toplevel.lastIpcObject || {}
    const rawClass = String(ipc.class || toplevel.appId || ipc.initialClass || "").trim()
    const title = String(ipc.title || toplevel.title || ipc.initialTitle || rawClass).trim()
    const address = String(ipc.address || toplevel.address || "").trim()
    const normalized = normalizeKey(rawClass || title)
    if (!normalized) return null
    const isDocker = isDockerText(rawClass)
    return {
        key: isDocker ? "docker" : normalized,
        appId: rawClass || normalized,
        name: rawClass || title,
        title: title,
        address: address
    }
}

function build(trayItems, toplevels, dockerActive, dockerScope) {
    const known = trayKeySet(trayItems)
    const grouped = new Map()
    const result = []

    if (dockerActive && !known.has("docker")) {
        const entry = {
            key: "docker",
            appId: "docker",
            name: "Docker",
            isDocker: true,
            dockerScope: dockerScope === "user" ? "user" : "system",
            addresses: [],
            trayItem: null
        }
        grouped.set("docker", entry)
        result.push(entry)
    }

    const list = toplevels || []
    for (let i = 0; i < list.length; i++) {
        const info = toplevelInfo(list[i])
        if (!info) continue
        if (matchesAnyKey(info.key, known) || matchesAnyKey(info.appId, known)) continue
        let entry = grouped.get(info.key)
        if (!entry) {
            entry = {
                key: info.key,
                appId: info.appId,
                name: info.name,
                title: info.title,
                isDocker: info.key === "docker",
                dockerScope: dockerScope === "user" ? "user" : "system",
                addresses: [],
                trayItem: null
            }
            grouped.set(info.key, entry)
            result.push(entry)
        }
        if (info.address && entry.addresses.indexOf(info.address) < 0) {
            entry.addresses.push(info.address)
        }
    }

    return result
}

function normalizeAddress(address) {
    const value = String(address || "").trim()
    if (!/^(?:0x)?[0-9a-f]+$/i.test(value)) return ""
    return value.startsWith("0x") ? value : "0x" + value
}

function buildTrayActions(item, toplevels) {
    const title = item ? (item.title || item.tooltipTitle || item.id || "Application") : "Application"
    const keys = trayKeySet(item ? [item] : [])
    const isDocker = keys.has("docker")
    const addresses = []
    const list = toplevels || []
    for (let i = 0; i < list.length; i++) {
        const info = toplevelInfo(list[i])
        if (!info) continue
        if (matchesAnyKey(info.key, keys) || matchesAnyKey(info.appId, keys)) {
            if (info.address && addresses.indexOf(info.address) < 0) addresses.push(info.address)
        }
    }
    return {
        key: isDocker ? "docker" : normalizeKey(title),
        name: title,
        isDocker: isDocker,
        addresses: addresses
    }
}

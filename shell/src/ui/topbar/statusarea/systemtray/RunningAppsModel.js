.pragma library

var ALLOWED_APPS = {
    docker: true,
    claude: true
}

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

function isClaudeText(value) {
    return /(?:^|[/_. -])claude(?:$|[/_. -])/i.test(String(value || ""))
}

function allowedKeyFor(rawClass) {
    if (isDockerText(rawClass)) return "docker"
    if (isClaudeText(rawClass)) return "claude"
    return ""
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
            if (isClaudeText(candidates[j])) keys.add("claude")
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
    if (isClaudeText(norm) && knownKeys.has("claude")) return true
    return false
}

function toplevelInfo(toplevel) {
    if (!toplevel) return null
    const ipc = toplevel.lastIpcObject || {}
    const rawClass = String(ipc.class || toplevel.appId || ipc.initialClass || "").trim()
    const title = String(ipc.title || toplevel.title || ipc.initialTitle || rawClass).trim()
    const address = String(ipc.address || toplevel.address || "").trim()
    const key = allowedKeyFor(rawClass)
    if (!key || !ALLOWED_APPS[key]) return null
    return {
        key: key,
        appId: rawClass || key,
        name: key === "docker" ? "Docker" : "Claude",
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
            title: "Docker",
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

function dockerCheckCommand() {
    return [
        "sh", "-c",
        "SYS=$([ -x /usr/bin/systemctl ] && echo /usr/bin/systemctl || command -v systemctl || true); " +
        "[ -n \"$SYS\" ] || { echo inactive; exit 0; }; " +
        "if \"$SYS\" is-active --quiet docker.service 2>/dev/null; then echo system; " +
        "elif \"$SYS\" --user is-active --quiet docker.service 2>/dev/null; then echo user; " +
        "else echo inactive; fi"
    ]
}

function dockerStopCommand(scope) {
    if (scope === "user") {
        return [
            "sh", "-c",
            "SYS=$([ -x /usr/bin/systemctl ] && echo /usr/bin/systemctl || command -v systemctl || true); " +
            "[ -n \"$SYS\" ] || { printf '%s\\n' 'systemctl is not available.' >&2; exit 127; }; " +
            "exec \"$SYS\" --user stop docker.service docker.socket"
        ]
    }
    return [
        "sh", "-c",
        "SYS=$([ -x /usr/bin/systemctl ] && echo /usr/bin/systemctl || command -v systemctl || true); " +
        "[ -n \"$SYS\" ] || { printf '%s\\n' 'systemctl is not available.' >&2; exit 127; }; " +
        "err=$(LC_ALL=C \"$SYS\" --no-ask-password stop docker.service docker.socket 2>&1); rc=$?; " +
        "if [ \"$rc\" -eq 0 ]; then exit 0; fi; " +
        "if printf '%s' \"$err\" | grep -qiE 'authentication|access denied|interactive|not authorized|permission'; then " +
        "if command -v pkexec >/dev/null 2>&1; then " +
        "exec pkexec \"$SYS\" stop docker.service docker.socket; " +
        "else " +
        "printf '%s\\n' 'pkexec is not available to authorize stopping Docker.' >&2; exit 127; " +
        "fi; " +
        "fi; " +
        "if [ -n \"$err\" ]; then printf '%s\\n' \"$err\" >&2; fi; " +
        "exit \"$rc\""
    ]
}

function dockerStopErrorMessage(exitCode, stderrText) {
    if (exitCode === 0) return ""
    if (exitCode === 126) return "Authentication was cancelled. Docker is still running."
    const detail = String(stderrText || "").trim()
    if (detail) return detail
    return "Could not stop Docker (exit " + exitCode + ")."
}

function buildTrayActions(item, toplevels) {
    const title = item ? (item.title || item.tooltipTitle || item.id || "Application") : "Application"
    const keys = trayKeySet(item ? [item] : [])
    const isDocker = keys.has("docker")
    const isClaude = keys.has("claude")
    const addresses = []
    const list = toplevels || []
    for (let i = 0; i < list.length; i++) {
        const ipc = (list[i] && list[i].lastIpcObject) || {}
        const rawClass = String(ipc.class || (list[i] && list[i].appId) || ipc.initialClass || "").trim()
        const norm = normalizeKey(rawClass)
        const matched = matchesAnyKey(norm, keys) || (isDocker && isDockerText(rawClass)) || (isClaude && isClaudeText(rawClass))
        if (!matched) continue
        const address = String(ipc.address || (list[i] && list[i].address) || "").trim()
        if (address && addresses.indexOf(address) < 0) addresses.push(address)
    }
    return {
        key: isDocker ? "docker" : isClaude ? "claude" : normalizeKey(title),
        name: isDocker ? "Docker" : isClaude ? "Claude" : title,
        isDocker: isDocker,
        addresses: addresses
    }
}

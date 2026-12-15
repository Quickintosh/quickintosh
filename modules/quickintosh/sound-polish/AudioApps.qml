pragma Singleton

import Quickshell

Singleton {
    readonly property string shellId: "org.quickintosh.Shell"
    readonly property string shellIcon: Quickshell.shellPath("assets/branding/quickintosh.png")

    // Match the stable Shell identity used by the PipeWire sharing helper.
    function groups(streams, byApp) {
        const groups = new Map()
        for (const node of streams) {
            if (/^(input|output)\.qi-send-/.test(node.name)) continue
            const props = node.properties || {}
            const binary = props["application.process.binary"]
            const name = props["application.name"] || node.description || node.name
            const app = props["application.id"] || props["pipewire.access.portal.app_id"] || binary || name
            const shell = [app, name, binary, node.name].some(value =>
                /^(\.?quickshell(-wrapped)?|org\.quickshell(\.quickshell)?|org\.quickintosh\.Shell)$/i.test(value))
            const key = shell ? shellId : byApp ? app : node.id
            if (!groups.has(key)) {
                groups.set(key, {key, name: shell ? "Quickintosh" : name, app: shell ? shellId : app,
                    binary, icon: props["application.icon-name"], node: node.name, nodes: []})
            }
            groups.get(key).nodes.push(node)
        }
        return Array.from(groups.values())
    }
}

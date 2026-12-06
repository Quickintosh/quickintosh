import QtQuick
import QtWebEngine
import QtWebChannel

Item {
    id: root
    property bool suspended: false
    property bool dismissed: false
    property url pageUrl: "about:blank"
    function execute(script, identifier) {
        browser.runJavaScript(script, result => {
            if (identifier) nativeBridge.scriptResult(identifier, JSON.stringify(result) || "null")
        })
    }
    QtObject {
        id: endpoint
        WebChannel.id: "native"
        function setMicrophone(name) { nativeBridge.setMicrophone(name) }
        function setAudioRouting(share, listen) { nativeBridge.setAudioRouting(share, listen) }
        function setVoiceVolume(level) { nativeBridge.setVoiceVolume(level) }
        function inputReady() { nativeBridge.inputReady() }
        function hide() { nativeBridge.hide() }
        function close() { nativeBridge.close() }
        function resize(height) { nativeBridge.resize(height) }
        function openLink(url) { nativeBridge.openLink(url) }
        function openVerification() { nativeBridge.openVerification() }
        function openWebLogin() { nativeBridge.openWebLogin() }
        function openLogin(url) { nativeBridge.openLogin(url) }
    }
    WebChannel { id: channel; registeredObjects: [endpoint] }
    WebEngineView {
        id: browser
        anchors.fill: parent
        lifecycleState: root.suspended ? WebEngineView.Frozen : WebEngineView.Active
        backgroundColor: "transparent"
        profile: assistantProfile
        webChannel: channel
        url: root.pageUrl
        settings.playbackRequiresUserGesture: false
        settings.javascriptCanOpenWindows: false
        onPermissionRequested: permission => {
            if (nativeBridge.allowMicrophone(permission.origin, permission.permissionType)) permission.grant()
            else permission.deny()
        }
        onNavigationRequested: request => {
            if (!nativeBridge.allowNavigation(request.url)) request.reject()
        }
        onLoadingChanged: info => {
            if (info.status===WebEngineView.LoadSucceededStatus && root.dismissed)
                browser.runJavaScript('window.quickintoshClose?.()')
        }
        onContextMenuRequested: request => { request.accepted = true }
    }
}

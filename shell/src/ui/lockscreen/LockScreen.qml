pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Hyprland
import qs.components.glass
import qs.services

Scope {
    id: root

    property bool _sessionLocked:false
    readonly property bool locked:_sessionLocked

    function synchronizeLockState() {
        const current = lock.locked
        if (root._sessionLocked === current) return
        root._sessionLocked = current
        if (current) {
            if (root.capturePath !== "") captureTimer.restart()
            root.lockRequested()
        } else {
            lockContext.reset()
            root.unlockRequested()
        }
    }
    // Looks again for as long as something is locked or about to be. The desktop, where no lock
    // exists that this file did not make, needs no look.
    Timer {
        interval: 750
        repeat: true
        running: root._sessionLocked || root.lockPending || verifying.running
        onTriggered: root.synchronizeLockState()
    }
    Timer { id: verifying; interval: 3000 }

    signal lockRequested
    signal unlockRequested

    property bool lockPending: false

    property real lockRequestedAt: 0

    property string capturePath: ""

    Timer {
        id: captureTimer
        interval: 2500
        onTriggered: {
            Quickshell.execDetached(["grim", root.capturePath])
            root.capturePath = ""
        }
    }

    function imageIsSettled(img) {
        return img.status === Image.Ready || img.status === Image.Error
    }

    readonly property bool wallpaperPreloadReady: root.imageIsSettled(wallpaperPreloader) && lockContext.wallpaperCacheAttempted
    readonly property bool avatarPreloadReady: lockContext.avatarDetectionDone
        && (lockContext.avatarUrl.toString().length === 0 || root.imageIsSettled(avatarPreloader))
    readonly property bool readyForLock: wallpaperPreloadReady && avatarPreloadReady

    onReadyForLockChanged: {
        if (root.lockPending && root.readyForLock) {
            root.commitLock()
        }
    }

    function lock() {
        root.lockRequestedAt = Date.now()

        if (lock.locked || root.lockPending) {
            return
        }
        lockContext.checkFprintAvailable()

        if (root.readyForLock) {
            root.commitLock()
        } else {
            root.lockPending = true
            lockTimeoutTimer.restart()
        }
    }

    function commitLock() {
        root.lockPending = false
        lockTimeoutTimer.stop()
        lock.locked = true
        verifying.restart()
        Qt.callLater(root.synchronizeLockState)
    }

    Timer {
        id: lockTimeoutTimer

        interval: 1500
        onTriggered: {
            if (root.lockPending) {
                root.commitLock()
            }
        }
    }

    LockContext {
        id: lockContext

        onUnlocking: unlockCloseTimer.restart()
        onUnlocked: {
            lock.locked = false
            Qt.callLater(root.synchronizeLockState)
        }
    }

    readonly property var primaryScreen: Quickshell.screens[0] ?? null

    onPrimaryScreenChanged: {
        if (root.primaryScreen) {
            lockContext.setWallpaperTargetSize(root.primaryScreen.width, root.primaryScreen.height)
        }
    }
    Component.onCompleted: {
        if (root.primaryScreen) {
            lockContext.setWallpaperTargetSize(root.primaryScreen.width, root.primaryScreen.height)
        }
    }

    Image {
        id: wallpaperPreloader
        visible: false
        asynchronous: true
        cache: true
        // Ready for the moment of locking, which waits for it if the memory was needed elsewhere.
        source: HardwareTier.scarce && !root.lockPending && !root.locked ? "" : lockContext.wallpaperSource
        sourceSize: root.primaryScreen
            ? Qt.size(root.primaryScreen.width * (root.primaryScreen.devicePixelRatio ?? 1),
                       root.primaryScreen.height * (root.primaryScreen.devicePixelRatio ?? 1))
            : undefined
    }

    Image {
        id: avatarPreloader
        visible: false
        asynchronous: true
        cache: true
        source: lockContext.avatarUrl
        sourceSize: root.primaryScreen
            ? Qt.size(56 * (root.primaryScreen.devicePixelRatio ?? 1), 56 * (root.primaryScreen.devicePixelRatio ?? 1))
            : undefined
    }

    Timer {
        id: unlockCloseTimer
        interval: lockContext.unlockAnimDuration
        onTriggered: lockContext.unlocked()
    }

    Binding {
        target: GlassTracker
        property: "sessionLocked"
        value: root.locked
    }

    Binding { target: lockContext; property: "videoActive"; value: root.locked }
    Binding { target: RenderingState; property: "covered"; value: root.locked && !unlockCloseTimer.running }

    WlSessionLock {
        id: lock

        onLockedChanged: Qt.callLater(root.synchronizeLockState)

        LockSurface {
            lock: lock
            context: lockContext
        }
    }

    IpcHandler {
        target: "lock"

        function lock(): void {
            root.lock()
        }

        function capture(path: string): void {
            root.capturePath = path
            if (lock.locked) {
                captureTimer.restart()
            } else {
                root.lock()
            }
        }

        function state(): string {
            return JSON.stringify({nativeLocked:lock.locked,publishedLocked:root.locked,
                captureBlocked:GlassTracker.captureBlocked,pending:root.lockPending,videoReady:lockContext.videoReady,videoPosition:lockContext.videoPosition,desktopVideoPaused:WallpaperVideo.pauseReason("")==="locked"})
        }
        function isLocked(): bool {
            return lock.locked
        }
    }

    GlobalShortcut {
        appid: "quickintosh"
        name: "lock"
        description: I18n.tr("Lock the session")
        onPressed: root.lock()
    }
}

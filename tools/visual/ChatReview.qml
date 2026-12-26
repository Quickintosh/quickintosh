import QtQuick
import Quickshell
import ReviewClock 1.0
import qs.services
import qs.ui.topbar.statusarea.ai

ShellRoot {
    id: review
    readonly property string theme: Quickshell.env("REVIEW_THEME")
    property real pulse: 0
    NumberAnimation on pulse { from: 0; to: 1; duration: 5000; loops: Animation.Infinite }
    property int frame: -1

    AiWindow { id: panel }
    ReviewTime {
        id: clock
        onReady: {
            if (review.frame < 0) {
                if (!AiChats.loaded || !AiConfig.keysLoaded || !I18n.ready) { clock.step(50); return }
                if (AiChats.chats.length !== 1 || ShellMotion.fade() !== 300) { Qt.exit(6); return }
                AiChats.loadChat(AiChats.chats[0].id, chat => {
                    if (!chat || chat.messages.length !== 2) { Qt.exit(5); return }
                    panel.session.entries = chat.messages
                    panel.session.messages = chat.messages
                    panel.opened = true
                    review.frame = 0
                    clock.step(0)
                })
                return
            }
            if (!panel.preview || Theme.mode !== review.theme) { Qt.exit(4); return }
            const path = Quickshell.env("REVIEW_PATH") + "/" + review.theme + "-" + review.frame * 25 + ".png"
            if (!panel.preview.grabToImage(result => {
                if (!result.saveToFile(path)) { Qt.exit(2); return }
                if (++review.frame > 4) Qt.quit()
                else clock.step(75)
            })) Qt.exit(3)
        }
    }
    Component.onCompleted: {
        ShellConfig.options.appearance.mode = theme
        clock.step(500)
    }
}

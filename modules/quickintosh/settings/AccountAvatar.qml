import QtQuick
import qs.services

Item {
    ProfileAvatar {
        anchors.fill: parent
        visible: photo.status !== Image.Ready
        source: Qt.resolvedUrl("default-avatar.png")
        // The supplied PNG has translucent black and white pixels.
        matte: Theme.isLight ? "#f5f5f8" : "#81838c"
    }
    ProfileAvatar {
        id: photo
        anchors.fill: parent
        source: ProfileState.avatarUrl
        visible: status === Image.Ready
    }
}

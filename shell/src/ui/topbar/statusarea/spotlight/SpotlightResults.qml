import "Library.js" as Library
import QtQuick.Controls.impl as Impl
import qs.services as RenderPolicy
import qs.components
import QtQuick
import QtQuick.VectorImage
import QtQuick.Effects
import Quickshell
import qs.components.glass
import qs.services

ListView {
    id: root

    required property string      searchText
    required property var   answers
    required property string      fontFamily
    required property string      fontFamilyMedium
    required property int         currentIdx
    property bool                 showWhenEmpty: false
    property bool                 sectioned: false

    signal itemClicked(var data)
    signal hoveredIdx(int idx)
    signal reindexRequested()
    signal randomWallpaperRequested()
    signal shellCmdRequested(string cmd)
    signal todoAddRequested(string text)
    signal todoItemActivated(var id, bool done)

    function shQuote(s) {
        return "'" + String(s).replace(/'/g, "'\\''") + "'"
    }

    property var browser: null
    function activateIndex(idx) { if (answers[idx]) run(answers[idx]) }
        function run(data) {
            if (data.dummy) {
                return
            }

            if (data.controllerPage) {
                root.itemClicked(data)
                if (data.controllerPage==="library") Controllers.openQuickGaming()
                else Controllers.open(data.controllerPage)
            } else if (typeof data.execute === "function") {
                data.execute()
                root.itemClicked(data)
            } else if (data.isWallpaper) {
                root.itemClicked(data)
            } else if (data.isCalc) {
                Quickshell.execDetached(["wl-copy",String(data.value)])
                root.itemClicked(data)
            } else if (data.isWeb) {
                Quickshell.execDetached(["xdg-open", "https://search.brave.com/search?q=" + encodeURIComponent(data.query)])
                root.itemClicked(data)
            } else if (data.clearClipboard) {
                root.itemClicked(data)
            } else if (data.isEmoji) {
                Quickshell.execDetached(["sh", "-c", "printf '%s' " + root.shQuote(data.value) + " | wl-copy"])
                root.itemClicked(data)
            } else if (data.isShellCmd) {
                root.shellCmdRequested(data.value)
            } else if (data.isTodoAdd) {
                root.todoAddRequested(data.value)
            } else if (data.isTodoItem) {
                root.todoItemActivated(data.todoId, data.todoDone)
            } else if (data.randomWallpaper) {
                root.randomWallpaperRequested()
                root.itemClicked(data)
            } else if (data.reindex) {
                root.reindexRequested()
                root.itemClicked(data)
            } else if (data.powerAction) {
                PowerState.request(data.powerAction)
                root.itemClicked(data)
            } else if (data.cmd) {
                Quickshell.execDetached(["sh", "-c", data.cmd])
                root.itemClicked(data)
            } else if (data.path) {
                Quickshell.execDetached(["xdg-open", data.path])
                root.itemClicked(data)
            }
        }

    onCurrentIdxChanged: {
        positionViewAtIndex(currentIdx, ListView.Contain)
    }

    spacing: 2
    implicitHeight: contentHeight
    boundsBehavior: Flickable.StopAtBounds

    model: ScriptModel {
        values: (root.searchText === "" && !root.showWhenEmpty) ? [] : root.answers
    }

    delegate: Column {
        id:       row
        required property var modelData
        required property int index
        width:    root.width
        spacing:  0

        property bool isApp:     typeof row.modelData.execute === "function"
        property bool isCurrent: row.index === root.currentIdx
        readonly property bool showHeader: root.sectioned && !!row.modelData._section
            && (row.index === 0 || !root.answers[row.index - 1] || root.answers[row.index - 1]._section !== row.modelData._section)

        function activate() { root.run(row.modelData) }

        Text {
            visible: row.showHeader
            width: row.width
            topPadding: row.index === 0 ? 2 : 14
            bottomPadding: 4
            leftPadding: 12
            text: row.modelData._section || ""
            color: Theme.textPrimary
            opacity: 0.5
            font.family:    root.fontFamilyMedium
            font.pixelSize: 12
            font.weight:    Font.DemiBold
            renderType:     TextRendering.at(Window.window?.devicePixelRatio ?? Screen.devicePixelRatio)
        }

        Item {
        id: content
        width:    row.width
        height:   44

        Rectangle {
            anchors.fill: parent
            radius:       12
            color: row.isCurrent ? Qt.alpha(AppearanceState.wallpaperAccent,.34) : "transparent"
            Behavior on color { ColorAnimation { duration:RenderPolicy.ShellMotion.duration(120) } }
        }

        Item {
            id:     iconBg
            anchors.verticalCenter: parent.verticalCenter
            anchors.left:           parent.left
            anchors.leftMargin:     12
            width: 30; height: 30

            Image {
                layer.enabled:false
                layer.effect:IconTreatment{}
                id:       ico
                anchors.fill: parent
                readonly property bool wanted: row.isApp || !!row.modelData.isImage || !!row.modelData.isWallpaper || !!row.modelData.isEmoji
                visible: wanted
                property bool directLoadFailed: false
                onStatusChanged: if (status === Image.Error) directLoadFailed = true
                source: {
                    if (row.modelData.isVideo === true) return ""
                    if (row.isApp) return IconResolver.forApp(row.modelData)
                    if (row.modelData.isWallpaper && !directLoadFailed) return "file://" + (row.modelData.thumb ? row.modelData.thumb : row.modelData.path)
                    if (row.modelData.clipImage && !directLoadFailed) return "file://" + row.modelData.clipImage
                    if (row.modelData.isImage && !directLoadFailed) return "file://" + row.modelData.path
                    if (row.modelData.isEmoji) return row.modelData.emojiUrl
                    if (row.modelData.icon && !row.modelData.icon.endsWith(".svg")) return IconResolver.byName(row.modelData.icon)
                    return IconResolver.byName("image-x-generic")
                }
                fillMode: (row.modelData.isWallpaper || row.modelData.clipImage || row.modelData.isImage) ? Image.PreserveAspectCrop : Image.PreserveAspectFit
                asynchronous: true
                sourceSize.width:  72
                sourceSize.height: 72
                smooth:   true
                mipmap:   true
            }

            Loader {
                anchors.fill: parent
                active: row.modelData.isVideo === true
                source: "../../../../components/VideoFrame.qml"
                onLoaded: item.source = row.modelData.path
            }


            // Qt's IconImage without a source searches all of the icon theme for one without a name.
            Loader {
                anchors.centerIn: parent
                active: (!ico.wanted || ico.status === Image.Error) && !row.modelData.isVideo
                sourceComponent: Impl.IconImage {
                    width: 23; height: 23; mipmap: true
                    readonly property bool appsGlyph: Library.symbol(row.modelData) === "apps"
                    source: appsGlyph && LayeredIcons.customApps ? LayeredIcons.appsSymbol : Qt.resolvedUrl("icons/"+Library.symbol(row.modelData)+".png")
                    color: Library.symbolTint(Theme.textPrimary, appsGlyph, LayeredIcons.customApps)
                }
            }
        }

        Text {
            anchors.top:         parent.top
            anchors.topMargin:   5
            anchors.left:        iconBg.right
            anchors.leftMargin:  10
            anchors.right:       parent.right
            anchors.rightMargin: 12
            textFormat:Text.PlainText
            text:           I18n.tr(row.modelData.name || row.modelData.title || "")
            color: row.modelData.isTodoItem && row.modelData.todoDone ? Theme.textSecondary : Theme.textPrimary
            font.family:    root.fontFamilyMedium
            font.pixelSize: 15
            font.strikeout: !!(row.modelData.isTodoItem && row.modelData.todoDone)
            font.weight:    Font.Medium
            renderType:     TextRendering.at(Window.window?.devicePixelRatio ?? Screen.devicePixelRatio)
            elide:          Text.ElideRight
        }

        Text {
            anchors.bottom:       parent.bottom
            anchors.bottomMargin: 5
            anchors.left:         iconBg.right
            anchors.leftMargin:   10
            anchors.right:        parent.right
            anchors.rightMargin:  12
            textFormat: Text.PlainText
            text: {
                if (row.isApp) return I18n.tr("Application")
                if (row.modelData.isWallpaper) return I18n.tr("Wallpaper")
                if (row.modelData.isCalc) return I18n.tr("Calculatrice")
                if (row.modelData.isWeb) return I18n.tr("Recherche")
                return I18n.tr(row.modelData.description || "")
            }
            color: Theme.textSecondary
            font.family:    root.fontFamily
            font.pixelSize: 12
            renderType:     TextRendering.at(Window.window?.devicePixelRatio ?? Screen.devicePixelRatio)
            elide:          Text.ElideRight
        }

        MouseArea {
            anchors.fill: parent
            hoverEnabled: true
            cursorShape:  Qt.PointingHandCursor
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            onPositionChanged: root.hoveredIdx(row.index)
            onClicked: event => {
                if (event.button === Qt.RightButton) {
                    root.browser?.context(this,event.x,event.y,row.modelData)
                    return
                }
                if (row.modelData.dummy && row.modelData.targetPrefix) {
                    root.browser?.activate(row.modelData)
                } else {
                    row.activate()
                }
            }
        }
        }
    }
}

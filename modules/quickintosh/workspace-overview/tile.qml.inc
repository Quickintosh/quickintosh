                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("workspacesWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                                required property var modelData
                                id: workspacesWidget
                                objectName: "control-workspaces"
                                widgetId: workspacesWidget.modelData.uid
                                xPos: root.packedX(workspacesWidget.widgetId)
                                yPos: root.packedY(workspacesWidget.widgetId)
                                width: root.box*2+root.boxMargin
                                height: root.box
                                radius: 32
                                hideCause: root.subOpened || root.wifiClosing || root.btClosing || root.playerExpanded || root.playerClosing || root.themeClosing
                                Accessible.role: Accessible.Button
                                Accessible.name: I18n.tr("Show All Workspaces")
                                Accessible.description: I18n.tr("Workspace %1").arg(WorkspaceOverviewState.label)
                                Accessible.onPressAction: workspacesWidget.showAll()
                                function showAll() {
                                    root.closing()
                                    WorkspaceOverviewState.open()
                                }
                                Rectangle {
                                    id: workspaceCircle
                                    anchors.left: parent.left
                                    anchors.leftMargin: 11
                                    anchors.verticalCenter: parent.verticalCenter
                                    width: 38; height: 38; radius: 19
                                    antialiasing: true
                                    color: "#ffffff"
                                    GalleryPngIcon {
                                        anchors.centerIn: parent
                                        visible: WorkspaceOverviewState.gaming
                                        size: 24
                                        iconName: "game"
                                        foreground: "#5b5b60"
                                    }
                                    Text {
                                        objectName: "control-workspace-number"
                                        anchors.centerIn: parent
                                        visible: !WorkspaceOverviewState.gaming
                                        text: WorkspaceOverviewState.label
                                        textFormat: Text.PlainText
                                        color: "#3a3a3c"
                                        font.family: "SF Pro Text"
                                        font.pixelSize: text.length > 2 ? 13 : text.length > 1 ? 17 : 20
                                        font.weight: Font.Bold
                                    }
                                }
                                Column {
                                    anchors.left: workspaceCircle.right
                                    anchors.leftMargin: 9
                                    anchors.right: parent.right
                                    anchors.rightMargin: 10
                                    anchors.verticalCenter: parent.verticalCenter
                                    Text {
                                        width: parent.width
                                        text: I18n.tr("Workspaces")
                                        color: "#ffffff"
                                        wrapMode: Text.WordWrap
                                        maximumLineCount: 2
                                        elide: Text.ElideRight
                                        font.family: "SF Pro Text"
                                        font.pixelSize: 13
                                        minimumPixelSize: 10
                                        fontSizeMode: Text.HorizontalFit
                                        font.weight: Font.DemiBold
                                    }
                                    Text {
                                        width: parent.width
                                        text: I18n.plural("%1 window", "%1 windows", WorkspaceOverviewState.windowCount).arg(WorkspaceOverviewState.windowCount)
                                        color: "#bfffffff"
                                        elide: Text.ElideRight
                                        font.family: "SF Pro Text"
                                        font.pixelSize: 11
                                    }
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: workspacesWidget.showAll()
                                    onPressed: workspacesWidget.isPressed = true
                                    onReleased: workspacesWidget.isPressed = false
                                    onCanceled: workspacesWidget.isPressed = false
                                }
                            }
                    }


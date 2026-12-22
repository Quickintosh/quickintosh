                    Repeater {
                        model: ScriptModel {
                            values: ControlCatalog.instancesOfType("stageManagerWidget")
                            objectProp: "uid"
                        }
                        delegate: BoxButton {
                            id: stageToggle
                            required property var modelData
                            widgetId: modelData.uid
                            xPos: root.packedX(widgetId)
                            yPos: root.packedY(widgetId)
                            width: root.box; height: root.box; radius: width / 2
                            Accessible.role: Accessible.CheckBox
                            Accessible.name: "Stage Manager"
                            Accessible.checked: StageManagerState.enabled
                            function toggleStage() { StageManagerState.prefs.enabled = !StageManagerState.enabled }
                            Accessible.onPressAction: toggleStage()
                            Rectangle {
                                anchors.fill: parent
                                radius: stageToggle.radius
                                readonly property bool glass: !Theme.plainSurfaces
                                color: StageManagerState.enabled
                                    ? Qt.alpha(Theme.accent, glass ? 0.22 : 1)
                                    : "transparent"
                                // BoxGlass already supplies the refractive edge.
                                border.width: 0
                                antialiasing: true
                            }
                            GalleryPngIcon { anchors.centerIn: parent; size: 32; iconName: "stageManager"; foreground: StageManagerState.enabled && !Theme.plainSurfaces ? "#b9e3ff" : "#ffffff" }
                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: stageToggle.toggleStage()
                                onPressed: stageToggle.isPressed = true
                                onReleased: stageToggle.isPressed = false
                                onCanceled: stageToggle.isPressed = false
                            }
                        }
                    }

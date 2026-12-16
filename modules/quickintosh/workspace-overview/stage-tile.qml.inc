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
                            hideCause: root.subOpened || root.wifiClosing || root.btClosing || root.playerExpanded || root.playerClosing || root.themeClosing
                            Accessible.role: Accessible.CheckBox
                            Accessible.name: "Stage Manager"
                            Accessible.checked: StageManagerState.enabled
                            function toggleStage() { StageManagerState.prefs.enabled = !StageManagerState.enabled }
                            Accessible.onPressAction: toggleStage()
                            Rectangle {
                                anchors.fill: parent; radius: width / 2
                                color: StageManagerState.enabled ? Theme.accent : "transparent"
                                GalleryPngIcon { anchors.centerIn: parent; size: 32; iconName: "stageManager"; foreground: "#ffffff" }
                            }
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

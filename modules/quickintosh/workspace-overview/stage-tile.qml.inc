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
                            width: root.box; height: root.box; radius: 32
                            Accessible.role: Accessible.CheckBox
                            Accessible.name: "Stage Manager"
                            Accessible.checked: StageManagerState.enabled
                            function toggleStage() { StageManagerState.prefs.enabled = !StageManagerState.enabled }
                            Accessible.onPressAction: toggleStage()
                            light: StageManagerState.enabled ? "transparent" : root.glassRimColor
                            rimStrength: StageManagerState.enabled ? 0 : root.glassRimStrength
                            color: StageManagerState.enabled ? "#fff" : root.glassColor
                            GalleryPngIcon {
                                anchors.centerIn: parent
                                size: 32
                                iconName: "stageManager"
                                foreground: StageManagerState.enabled ? Theme.accent : "#fff"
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

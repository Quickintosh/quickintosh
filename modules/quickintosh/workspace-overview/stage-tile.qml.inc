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
                                id: stageLens
                                readonly property bool selected: StageManagerState.enabled
                                color: selected ? Theme.accent : "transparent"
                                // Keep the refracted scene visible through the centre.
                                gradient: glass ? stageSheen : null
                                Gradient {
                                    id: stageSheen
                                    GradientStop { position: 0; color: stageLens.selected ? "#e6ffffff" : "#60ffffff" }
                                    GradientStop { position: 0.22; color: stageLens.selected ? "#d6ffffff" : "#28ffffff" }
                                    GradientStop { position: 0.66; color: stageLens.selected ? "#caffffff" : "#10ffffff" }
                                    GradientStop { position: 1; color: stageLens.selected ? "#e0ffffff" : "#38ffffff" }
                                }
                                border.width: 0
                                antialiasing: true
                            }
                            GalleryPngIcon { anchors.centerIn: parent; size: 32; iconName: "stageManager"; foreground: StageManagerState.enabled && !Theme.plainSurfaces ? "#0066d6" : "#ffffff" }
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

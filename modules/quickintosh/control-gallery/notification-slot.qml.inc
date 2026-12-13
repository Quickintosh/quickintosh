                                        required property int index
                                        property point pointer
                                        property point offset
                                        readonly property bool lifted:_widgetFlow.held===_wslot
                                        readonly property point origin:_widgetFlow.point(_widgetFlow.grid.positions[index] ?? 0)
                                        x:origin.x
                                        y:origin.y
                                        readonly property var preview:_widgetFlow.point(_widgetFlow.preview.positions[index] ?? 0)
                                        z:lifted ? 10:0
                                        Component.onDestruction:if(lifted)_widgetFlow.finish(false)
                                        Rectangle{
                                            width:parent.width;height:parent.height;radius:22
                                            x:_wslot.preview ? _wslot.preview.x-parent.x:0
                                            y:_wslot.preview ? _wslot.preview.y-parent.y:0
                                            color:"#40ffffff";border.color:"#80ffffff"
                                            opacity:_wslot.lifted && _widgetFlow.destination>=0 ? 1:0
                                            Behavior on opacity{NumberAnimation{duration:ShellMotion.fade()}}
                                        }
                                        DragHandler{
                                            id:moveWidget
                                            enabled: !removeHit.pressed
                                            target:null
                                            acceptedButtons:Qt.LeftButton
                                            acceptedDevices:PointerDevice.Mouse | PointerDevice.TouchPad
                                            function updatePoint(){
                                                _wslot.pointer=notificationScroll.mapFromItem(null,centroid.scenePosition.x,centroid.scenePosition.y)
                                            }
                                            onCentroidChanged:if(active)updatePoint()
                                            onActiveChanged:{
                                                if(active){
                                                    notificationScroll.cancelFlick()
                                                    updatePoint()
                                                    _wslot.offset=_wslot.mapFromItem(null,centroid.scenePressPosition.x,centroid.scenePressPosition.y)
                                                    _widgetFlow.held=_wslot
                                                    _widgetFlow.track()
                                                }else if(_wslot.lifted){
                                                    _widgetFlow.track()
                                                    _widgetFlow.finish(true)
                                                }
                                            }
                                            onCanceled:if(_wslot.lifted)_widgetFlow.finish(false)
                                        }
                                        WidgetView {
                                            width:parent.width;height:parent.height
                                            x:_wslot.lifted ? _wslot.pointer.x-_wslot.offset.x-parent.x:(_wslot.preview ? _wslot.preview.x-parent.x:0)
                                            y:_wslot.lifted ? _wslot.pointer.y-_wslot.offset.y+notificationScroll.contentY-parent.y-_widgetFlow.y:(_wslot.preview ? _wslot.preview.y-parent.y:0)
                                            Behavior on x { enabled:!_wslot.lifted; NumberAnimation{duration:ShellMotion.spatial();easing.type:Easing.BezierSpline;easing.bezierCurve:ShellMotion.spatialCurve} }
                                            Behavior on y { enabled:!_wslot.lifted; NumberAnimation{duration:ShellMotion.spatial();easing.type:Easing.BezierSpline;easing.bezierCurve:ShellMotion.spatialCurve} }
                                            scale:_wslot.lifted ? 1.025:1
                                            Behavior on scale{NumberAnimation{duration:ShellMotion.spatial();easing.type:Easing.BezierSpline;easing.bezierCurve:ShellMotion.spatialCurve}}
                                            widgetData:_wslot.modelData
                                        }
                                        // Keep the hit target independent of the widget's own input handlers.
                                        Item {
                                            id: removeTarget
                                            x: -10; y: -10
                                            width: 40
                                            height: 40
                                            z: 101
                                            visible: WidgetState.galleryZone === "notifCenter" && !_widgetFlow.held
                                            function removeItem() {
                                                WidgetState.removeWidget("notifCenter", _wslot.modelData.id)
                                            }
                                            GalleryAddBadge {
                                                removeOnly: true
                                                anchors.leftMargin: 4
                                                anchors.topMargin: 4
                                                color: Theme.popup("#e0303034")
                                                border.width: 1
                                                border.color: "#50ffffff"
                                                scale: removeHit.pressed ? 0.9 : 1
                                                added: true
                                                hovered: false
                                                onActivated: removeTarget.removeItem()
                                            }
                                            MouseArea {
                                                id: removeHit
                                                anchors.fill: parent
                                                z: 102
                                                preventStealing: true
                                                cursorShape: Qt.PointingHandCursor
                                                onClicked: removeTarget.removeItem()
                                            }
                                        }

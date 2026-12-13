                                move: Transition {
                                    NumberAnimation { properties:"x,y"; duration:ShellMotion.spatial(); easing.type:Easing.BezierSpline; easing.bezierCurve:ShellMotion.spatialCurve }
                                }
                                property var held:null
                                property int destination:-1
                                readonly property var previewPositions: {
                                    if (!held || destination < 0) return []
                                    const order=[], result=[]
                                    for(let i=0;i<slots.count;i++)order.push(i)
                                    order.splice(destination,0,order.splice(held.index,1)[0])
                                    let x=0,y=0,rowHeight=0
                                    for(const i of order){
                                        const cell=slots.itemAt(i)
                                        if(!cell)return []
                                        if(x && x+cell.width>width+0.001){
                                            x=0;y+=rowHeight+spacing;rowHeight=0
                                        }
                                        result[i]=Qt.point(x,y)
                                        x+=cell.width+spacing
                                        rowHeight=Math.max(rowHeight,cell.height)
                                    }
                                    return result
                                }
                                function finish(commit) {
                                    const item=held, index=destination
                                    held=null
                                    destination=-1
                                    if(!item || !commit || index<0 || index===item.index)return
                                    const list=WidgetState.listOf("notifCenter")
                                    const from=list.findIndex(w=>w.id===item.modelData.id)
                                    if(from<0 || index>=list.length)return
                                    list.splice(index,0,list.splice(from,1)[0])
                                    WidgetState.setList("notifCenter",list)
                                }
                                function track() {
                                    if(!held)return
                                    const p=held.pointer
                                    const local=mapFromItem(notificationScroll,p.x,p.y)
                                    destination=-1
                                    if(p.x<0 || p.x>notificationScroll.width || p.y<0 || p.y>notificationScroll.height)return
                                    for(let i=0;i<slots.count;i++){
                                        const cell=slots.itemAt(i)
                                        if(cell && local.x>=cell.x && local.x<cell.x+cell.width && local.y>=cell.y && local.y<cell.y+cell.height){
                                            destination=i
                                            return
                                        }
                                    }
                                }
                                Timer {
                                    interval:16;repeat:true;running:!!_widgetFlow.held
                                    onTriggered:{
                                        const y=_widgetFlow.held.pointer.y,view=notificationScroll
                                        const step=y<32 ? -6:y>view.height-32 ? 6:0
                                        if(step)view.contentY=Math.max(0,Math.min(view.contentHeight-view.height,view.contentY+step))
                                        _widgetFlow.track()
                                    }
                                }
                                Shortcut{sequence:"Escape";enabled:!!_widgetFlow.held;onActivated:_widgetFlow.finish(false)}

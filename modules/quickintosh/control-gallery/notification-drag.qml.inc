                                readonly property bool editing:WidgetState.galleryZone==="notifCenter"
                                readonly property real step:(width+spacing)/2
                                readonly property var entries:WidgetState.notifCenter
                                readonly property var grid:arrange(entries,-1,0)
                                readonly property var positioned:entries.map((w,i)=>Object.assign({},w,{gridSlot:grid.positions[i]}))
                                readonly property var preview:held && destination>=0 ? arrange(positioned,held.index,destination):grid
                                readonly property int rows:Math.max(grid.rows+(editing ? 1:0),preview.rows)
                                property var held:null
                                property int destination:-1
                                function arrange(list,index,slot){
                                    return GridSlots.layout(list,w=>WidgetState.sizeOf(w),WidgetState.cell,WidgetState.gap,index,slot)
                                }
                                function point(slot){return Qt.point((slot%2)*step,Math.floor(slot/2)*step)}
                                function slotAt(p){
                                    if(p.x<0 || p.x>width || p.y<0 || p.y>=height)return -1
                                    return Math.floor(p.y/step)*2+(p.x>=width/2 ? 1:0)
                                }
                                function save(list,layout){
                                    const result=list.map((w,i)=>Object.assign({},w,{gridSlot:layout.positions[i]}))
                                    result.sort((a,b)=>a.gridSlot-b.gridSlot)
                                    WidgetState.setList("notifCenter",result)
                                }
                                function finish(commit){
                                    const changed=commit && held && destination>=0 && preview.positions[held.index]!==grid.positions[held.index]
                                    const result=preview
                                    held=null
                                    destination=-1
                                    if(changed)save(entries,result)
                                }
                                function track(){
                                    if(!held)return
                                    const p=held.pointer
                                    destination=p.y<0 || p.y>notificationScroll.height ? -1:slotAt(mapFromItem(notificationScroll,p.x,p.y))
                                }
                                onEditingChanged:if(!editing)finish(false)
                                Repeater {
                                    model:_widgetFlow.editing ? _widgetFlow.rows*2:0
                                    delegate:Rectangle {
                                        required property int index
                                        x:_widgetFlow.point(index).x
                                        y:_widgetFlow.point(index).y
                                        width:_widgetFlow.step-_widgetFlow.spacing
                                        height:width
                                        radius:22
                                        color:"#26ffffff"
                                        visible:!_widgetFlow.preview.used[index]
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

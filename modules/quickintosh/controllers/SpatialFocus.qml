pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Templates as T

Item {
    id: root
    property Item scope
    property Item current
    property color outline: "#0a84ff"
    property int duration: 120
    property bool engaged: false
    property int lastDirection: 0
    property var stack: []
    property bool wrap: false
    property bool adjusting: false
    signal textRequested(var field)
    signal returned()
    signal auxiliary(int action)
    property bool focusOnSelect: true
    width: 0
    height: 0
    visible: enabled
    onScopeChanged: { current=null; adjusting=false }
    onEnabledChanged: if (!enabled) { engaged=false; adjusting=false }
    function canUse(item) {
        return item && item.visible && item.enabled && item.opacity>0 && item.width>0 && item.height>0
    }
    function controls(node,result,depth) {
        if (!node || !node.visible || (!node.enabled && !node.padContainer) || node.opacity===0 || depth>36) return
        for (const child of node.children) {
            if (!child || child===root || child===ring || !child.visible || child.padIgnore===true) continue
            const action=((child.padActivate || child.padStep) && !child.useInner) || child instanceof T.AbstractButton || child instanceof T.Slider ||
                child instanceof T.ComboBox || child instanceof TextInput || child instanceof TextEdit ||
                (child.kind==="navigate" && child.activated)
            if (action && canUse(child) && child.available!==false && child.padAvailable!==false &&
                (!(child instanceof TextInput || child instanceof TextEdit) || !child.readOnly)) result.push(child)
            else if (!action) {
                const size=result.length
                controls(child,result,depth+1)
                if(size===result.length && child.padContext && canUse(child)) result.push(child)
            }
        }
    }
    function targets() {
        const result=[]
        controls(scope,result,0)
        return result
    }
    function reveal(item) {
        if (!item) return
        for(let view=item.parent;view;view=view.parent) {
            if (view instanceof Flickable) {
                const box=item.mapToItem(view.contentItem,0,0,item.width,item.height)
                if (view.contentHeight>view.height) {
                    if (box.y<view.contentY+6) view.contentY=Math.max(view.originY,box.y-6)
                    else if (box.y+box.height>view.contentY+view.height-6)
                        view.contentY=Math.min(view.originY+view.contentHeight-view.height,box.y+box.height-view.height+6)
                }
                if (view.contentWidth>view.width) {
                    if (box.x<view.contentX+6) view.contentX=Math.max(view.originX,box.x-6)
                    else if (box.x+box.width>view.contentX+view.width-6)
                        view.contentX=Math.min(view.originX+view.contentWidth-view.width,box.x+box.width-view.width+6)
                }
            }
            if (view===scope) break
        }
    }
    function select(item) {
        if (!canUse(item)) return false
        current=item
        engaged=true
        adjusting=false
        if(focusOnSelect) item.forceActiveFocus(Qt.OtherFocusReason)
        reveal(item)
        return true
    }
    function push(next) {
        stack=stack.concat([{scope:scope,current:current}])
        scope=next
        select(targets()[0])
    }
    function pop() {
        if (!stack.length) { returned();return }
        const saved=stack[stack.length-1]
        stack=stack.slice(0,-1)
        scope=saved.scope
        if (!select(saved.current)) select(targets()[0])
    }
    function move(code) {
        const nodes=targets()
        if (!nodes.length) return false
        if (!nodes.includes(current)) return select(nodes[0])
        const vertical=code===11 || code===12
        const sign=code===11 || code===13 ? -1 : 1
        const box=current.mapToItem(scope,0,0,current.width,current.height)
        const from=vertical?box.y+box.height/2:box.x+box.width/2
        const cross=vertical?box.x+box.width/2:box.y+box.height/2
        let best=Infinity, next=null
        for(const node of nodes) {
            if(node===current) continue
            const rect=node.mapToItem(scope,0,0,node.width,node.height)
            const d=((vertical?rect.y+rect.height/2:rect.x+rect.width/2)-from)*sign
            if(d<2) continue
            const lateral=Math.abs((vertical?rect.x+rect.width/2:rect.y+rect.height/2)-cross)
            const gap=Math.max(0,lateral-(vertical?rect.width+box.width:rect.height+box.height)/2)
            const weight=d+2.7*gap+.15*lateral
            if(weight<best) {best=weight;next=node}
        }
        lastDirection=code
        if(next) return select(next)
        if(wrap) return select(nodes[sign>0?0:nodes.length-1])
        return false
    }
    function hit(x,y) {
        const items=targets()
        for(let i=items.length-1;i>=0;i--) {
            const item=items[i]
            let valid=true
            for(let view=item;view && view!==scope;view=view.parent) {
                if(view!==item && !view.clip) continue
                const local=view.mapFromItem(scope,x,y)
                if(!view.contains(local)) {valid=false;break}
            }
            if(valid) return item
        }
        return null
    }
    function scroll(amount) {
        let item=current || targets()[0]
        for(let view=item;view;view=view.parent) {
            if(view instanceof Flickable && view.contentHeight>view.height) {
                view.contentY=Math.max(view.originY,Math.min(view.originY+view.contentHeight-view.height,
                    view.contentY+amount*42))
                return true
            }
            if(view===scope) break
        }
        return false
    }
    function change(item,delta) {
        if(item.padStep) item.padStep(delta)
        else if(item instanceof T.Slider) {
            const step=item.stepSize || (item.to-item.from)/20
            item.value=Math.min(item.to,Math.max(item.from,item.value+delta*step))
            if(item.padCommit) item.padCommit(item.value)
            else if(item.finish) item.finish(false)
            else item.moved()
        } else if(item instanceof T.ComboBox) {
            if(!item.count) return
            const n=(item.currentIndex+item.count+delta)%item.count
            if(item.activateModelIndex) item.activateModelIndex(n)
            else {item.currentIndex=n;item.activated(n)}
        }
    }
    function activate() {
        const item=current
        if(!canUse(item)) return false
        if(item.padActivate) item.padActivate()
        else if(item.kind==="navigate" && item.activated) item.activated()
        else if(item instanceof T.AbstractButton) item.click()
        else if(item instanceof TextInput || item instanceof TextEdit) textRequested(item)
        else if(item.padStep || item instanceof T.Slider || item instanceof T.ComboBox) adjusting=!adjusting
        else if(item.padContext) item.padContext()
        return true
    }
    function navigate(code) {
        if(!enabled || !scope) return false
        if(code===1) {
            if(adjusting) adjusting=false
            else pop()
            return true
        }
        if(!canUse(current) || !targets().includes(current)) return select(targets()[0])
        if(code===0) return activate()
        if(code===2 || code===6) {
            for(let item=current;item;item=item.parent) {
                if(item.padContext) { item.padContext();return true }
                if(item===scope) break
            }
        }
        if(code===101 || code===102) {
            const sign=code===101?-1:1
            const list=targets()
            const origin=list.indexOf(current)
            return select(list[Math.max(0,Math.min(list.length-1,origin+5*sign))])
        }
        if(code>=11 && code<=14) {
            if((adjusting || code>12) && (current.padStep || current instanceof T.Slider || current instanceof T.ComboBox)) {
                change(current,code===11 || code===13?-1:1)
                return true
            }
            return move(code)
        }
        if(code===9 || code===10) {
            const items=targets()
            return select(items[(items.indexOf(current)+items.length+(code===9?-1:1))%items.length])
        }
        auxiliary(code)
        return true
    }
    Rectangle {
        id: ring
        parent: root.current || root
        visible: root.enabled && root.engaged && !!root.current && !root.current.customFocus
        anchors.fill: parent
        anchors.margins: -3
        anchors.leftMargin: root.current?.controllerPage ? -10:-3
        anchors.rightMargin: anchors.leftMargin
        z: 1000
        radius: root.current?.roundFocus ? height/2 : Math.min(14,height/2)
        color: "#00000000"
        border.width: root.adjusting ? 4 : root.current?.controllerPage ? 2:3
        border.color: root.outline
        Behavior on border.width { NumberAnimation { duration: root.duration; easing.type: Easing.OutCubic } }
        Rectangle {
            anchors.fill: parent
            anchors.margins: -1
            radius: parent.radius+1
            color: "#00000000"
            border.color: "#b0ffffff"
        }
    }
}

pragma Singleton
import QtQml
QtObject {
    property var activeMenu:null
    property bool brightnessOpened:false
    property int brightnessX:0
    property bool switching: !!activeMenu && activeMenu.hasOwnProperty("surface")
    function openBrightness(x) {
        brightnessX = Math.round(x)
        brightnessOpened = !brightnessOpened
    }
    property var openedPanels:({})
    function activate(menu) {
        if(activeMenu===menu)return
        const previous=activeMenu
        if (menu.hasOwnProperty("surface")) {
            const box = previous && previous.surface
            menu.origin = box ? { x:box.x, w:box.width, h:box.height, anchor:previous.xPos } : null
            menu.enter()
        }
        activeMenu=menu
        if(previous)previous.closeRequested()
    }
    function release(menu) {if(activeMenu===menu)activeMenu=null}
}

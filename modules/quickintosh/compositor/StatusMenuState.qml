pragma Singleton
import QtQml
QtObject {
    property var activeMenu:null
    function activate(menu) {
        if(activeMenu===menu)return
        const previous=activeMenu
        activeMenu=menu
        if(previous)previous.closeRequested()
    }
    function release(menu) {if(activeMenu===menu)activeMenu=null}
}

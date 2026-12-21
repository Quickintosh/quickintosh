pragma ComponentBehavior: Bound
import QtQml

// Draft value shared by the controller keyboard and the local file picker.
// Only the active field ever needs a text editor or a Wayland input context.
QtObject {
    required property string name
    required property string label
    property string glyph:"edit"
    property string text:""
    property string picker:""
    property string hint:""
    property int maximumLength:4096
    property bool multiline:false
    readonly property bool browse:!!picker
    readonly property string display:!text?hint:multiline?String(text.split("\n").length):browse?text.split("/").filter(Boolean).pop() || text:text
    function row() {
        return {id:name,label,icon:glyph,value:display,control:this}
    }
}

pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Qt.labs.folderlistmodel
import Quickshell
import qs.components
import qs.services

// Inline, including in exclusive layers where an external file dialog would
// never receive focus. FolderListModel only exists for the life of this view.
Rectangle {
    id: picker
    property string kind: "file"
    property string title: I18n.tr("Choose file")
    property string initial: ""
    property string suggested: ""
    property var filters: ["*"]
    property bool hidden: false
    property bool typing: false
    property bool replaceExisting: false
    property string highlight: ""
    readonly property bool saving: kind==="save"
    readonly property bool directory: kind==="folder"
    property bool consoleMode:false
    property string backdrop:""
    readonly property real unit:Math.min(1.8,Math.max(.72,Math.min(width/1600,height/900)))
    readonly property real factor:SettingsPreferences.accessibility.textScale*(consoleMode ? 1.35*unit : 1)
    readonly property bool split:consoleMode && width>=800*factor && !typing
    readonly property color ink:consoleMode ? "white" : Theme.textPrimary
    readonly property color muted:consoleMode ? "#cdd6e8" : Theme.textSecondary
    readonly property color base:consoleMode ? "#0c1524" : Theme.window
    readonly property color outline:consoleMode ? "white" : Theme.accent
    readonly property color divider:consoleMode ? "#24ffffff" : Theme.separator
    readonly property string displayPath:path===home ? I18n.tr("Home folder") :
        (path.startsWith(home+"/") ? path.slice(home.length+1) : path).split("/").filter(Boolean).join("   /   ") || "/"
    readonly property bool compact: width<560*factor
    readonly property string home: Quickshell.env("HOME")
    property string path: home
    readonly property int count: files.count
    readonly property string selectedFile: split && files.status===FolderListModel.Ready && list.currentIndex>=0 &&
        list.currentIndex<files.count && !files.isFolder(list.currentIndex) ? files.get(list.currentIndex,"fileName") : ""
    readonly property bool photo: /\.(jpg|jpeg|webp|png)$/i.test(selectedFile)
    property alias current: list.currentIndex
    readonly property string filename: name.text.trim()
    readonly property bool nameValid: !!filename && !/[\/\x00-\x1f]/.test(filename) && ![".",".."].includes(filename)
    signal accepted(string path)
    signal canceled()
    color: picker.base
    radius: consoleMode ? 0:22
    border.color: consoleMode ? "transparent":picker.divider
    focus: true
    Accessible.role: Accessible.Dialog
    Accessible.name: title
    function url(path) {
        return "file://"+path.split("/").map(encodeURIComponent).join("/")
    }
    function showDirectory(path,remember) {
        highlight=remember || ""
        replaceExisting=false
        picker.path=path || home
        files.folder=url(picker.path)
        list.currentIndex=-1
        picker.forceActiveFocus()
    }
    function up() {
        if (path && path!=="/") showDirectory(path.slice(0,path.lastIndexOf("/")) || "/",path)
    }
    function choose(index) {
        if (files.status!==FolderListModel.Ready || index<0 || index>=files.count)return
        const next=(path==="/"?"":path)+"/"+files.get(index,"fileName")
        if (files.isFolder(index))showDirectory(next)
        else if(saving) {name.text=files.get(index,"fileName");replaceExisting=false}
        else accepted(next)
    }
    function commit() {
        if (files.status!==FolderListModel.Ready || !path)return
        if (directory) {accepted(path);return}
        if (!saving || !nameValid) return
        const next=(path==="/"?"":path)+"/"+filename+(/\.json$/i.test(filename)?"":".json")
        if (!replaceExisting && (filename.startsWith(".") || files.indexOf(url(next))>=0)) {replaceExisting=true;verify.restart();return}
        accepted(next)
    }
    function navigate(key) {
        if (typing) {keys.item?.navigate(key);return}
        if (key===1) {if(replaceExisting)replaceExisting=false;else canceled();return}
        if (key===2) {hidden=!hidden;return}
        if (key===3 && saving) {typing=true;return}
        if (key===3 || key===6) {if(directory || saving)commit();else showDirectory(home);return}
        if (key===13 || key===9 && !list.count) {up();return}
        if (key===14 || key===0) {choose(list.currentIndex);return}
        if ([9,10,11,12].includes(key) && list.count) {
            const step=key===9 || key===10 ? Math.max(1,Math.floor(list.height/(46*factor))) : 1
            list.currentIndex=Math.max(0,Math.min(list.count-1,list.currentIndex+(key===9 || key===11 ? -step:step)))
            list.positionViewAtIndex(list.currentIndex,ListView.Contain)
        }
    }
    onHiddenChanged: replaceExisting=false
    Component.onCompleted: {
        let start=initial.startsWith("/") ? initial : home
        if (start!==home && !directory) start=start.slice(0,start.lastIndexOf("/")) || "/"
        showDirectory(start)
    }
    Keys.onPressed: event=>{
        const key=({[Qt.Key_Up]:11,[Qt.Key_Down]:12,[Qt.Key_Left]:13,[Qt.Key_Right]:14,
                    [Qt.Key_Return]:0,[Qt.Key_Enter]:0,[Qt.Key_Menu]:6,[Qt.Key_F]:2,[Qt.Key_S]:3,[Qt.Key_Q]:9,[Qt.Key_E]:10,[Qt.Key_Escape]:1,[Qt.Key_Backspace]:13,
                    [Qt.Key_PageUp]:9,[Qt.Key_PageDown]:10})[event.key]
        if (key!==undefined && (!event.isAutoRepeat || key>=9) && (!name.activeFocus || event.key===Qt.Key_Escape)) {
            navigate(key)
            event.accepted=true
        }
    }
    Timer {id:verify;interval:7000;onTriggered:picker.replaceExisting=false}
    FolderListModel {
        id: files
        showFiles: !picker.directory
        showDirs: true
        showDirsFirst: true
        showHidden: picker.hidden
        showDotAndDotDot: false
        caseSensitive: false
        sortCaseSensitive: false
        nameFilters: picker.saving ? ["*.json"] : picker.filters
        onStatusChanged: if (status===FolderListModel.Ready)Qt.callLater(()=>{
            if (!files.count) return
            list.currentIndex=Math.max(0,picker.highlight ? files.indexOf(picker.url(picker.highlight)) : 0)
            list.positionViewAtIndex(list.currentIndex,ListView.Contain)
        })
        onCountChanged: if (count>0 && list.currentIndex<0) list.currentIndex=0
    }
    MouseArea {anchors.fill: parent}
    Loader {
        anchors.fill:parent
        active:picker.consoleMode
        sourceComponent:Item {
            Image {
                anchors.fill:parent
                source:GameImages.enabled ? (thumbnail.status===Image.Ready?thumbnail.source:picker.backdrop):""
                fillMode:Image.PreserveAspectCrop;sourceSize.width:40;autoTransform:true;smooth:true
                asynchronous:true
                opacity:.58
            }
            Rectangle {
                anchors.fill:parent
                gradient:Gradient {
                    orientation:Gradient.Horizontal
                    GradientStop {position:0;color:"#5f080b17"}
                    GradientStop {position:.64;color:"#bd060b15"}
                    GradientStop {position:1;color:"#eb070b13"}
                }
            }
            Row {
                id:back
                x:picker.width*.058;y:picker.height*.078-height/2
                spacing:14*picker.unit
                visible:!picker.compact
                GameSymbol {iconName:"back";rotation:180;size:Math.round(23*picker.unit);anchors.verticalCenter:parent.verticalCenter}
                Caption {text:picker.title;font.weight:Font.DemiBold;font.pixelSize:Math.round(22*picker.unit)}
                TapHandler {onTapped:picker.navigate(1)}
            }
            Column {
                visible:picker.split
                x:picker.width*.058;width:picker.width*.35
                y:(picker.height-height)/2
                spacing:24*picker.unit
                Image {
                    id:thumbnail
                    width:parent.width
                    height:visible?picker.height*.31:0
                    visible:status===Image.Ready
                    source:picker.photo?picker.url((picker.path==="/"?"":picker.path)+"/"+picker.selectedFile):""
                    autoTransform:true
                    sourceSize:Qt.size(840,490)
                    fillMode:Image.PreserveAspectFit
                    horizontalAlignment:Image.AlignLeft
                    asynchronous:true
                    opacity:visible?1:0
                    Behavior on opacity {NumberAnimation {duration:GameMotion.duration(220)}}
                }
                GameSymbol {visible:!thumbnail.visible;iconName:picker.selectedFile?"document":"folder";size:Math.round(75*picker.unit)}
                Caption {
                    visible:!!picker.selectedFile
                    width:parent.width
                    text:picker.selectedFile
                    textFormat:Text.PlainText
                    elide:Text.ElideMiddle
                }
                Caption {
                    width:parent.width;wrapMode:Text.Wrap;maximumLineCount:3
                    font.family:"SF Pro Display";font.weight:Font.DemiBold
                    font.pixelSize:Math.round(34*picker.factor);text:picker.displayPath;elide:Text.ElideLeft
                }
                Caption {
                    width:parent.width;wrapMode:Text.Wrap;maximumLineCount:3;color:picker.muted
                    text:picker.directory ? I18n.tr("Choose folder") : picker.saving ? picker.filename : picker.title
                }
            }
            RowLayout {
                visible:!picker.compact && !picker.typing
                anchors.bottom:parent.bottom;anchors.bottomMargin:picker.height*.05
                anchors.left:parent.left;anchors.right:parent.right;anchors.margins:picker.width*.058
                spacing:Math.round(30*picker.unit)
                component Hint:ControllerPrompt {
                    foreground:"white";factor:Math.max(.85,1.1*picker.unit);actionable:true
                    onActivated:picker.navigate(action)
                }
                Hint {action:13;caption:I18n.tr("Parent folder")}
                Hint {action:2;caption:I18n.tr(picker.hidden?"Hide hidden files":"Show hidden files")}
                Hint {visible:picker.saving;action:3;caption:I18n.tr("File name")}
                Item {Layout.fillWidth:true}
                Hint {action:1;caption:I18n.tr("Back")}
                Hint {
                    action:picker.directory || picker.saving ? 6:0
                    prominent:true
                    caption:I18n.tr(picker.replaceExisting?"Replace file?":picker.saving?"Save":picker.directory?"Choose folder":"Select")
                }
            }
        }
    }
    component Caption: Text {
        textFormat: Text.PlainText
        elide: Text.ElideRight
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        font.family: "SF Pro Text"
        font.pixelSize: Math.round(14*picker.factor)
        color: picker.ink
    }
    component Chip: Button {
        id: chip
        implicitHeight: Math.round(36*picker.factor)
        implicitWidth: contentItem.implicitWidth+24
        Layout.minimumWidth: 44
        property bool prominent: false
        opacity: enabled ? 1 : .45
        padding: 0
        Accessible.name: text
        background: Rectangle {
            color: chip.prominent ? picker.ink : Qt.alpha(picker.ink,chip.hovered || chip.down ? .2 : .09)
            radius: height/2
            border.color: chip.visualFocus ? picker.outline : picker.divider
        }
        contentItem: Caption {
            text: chip.text
            font.weight: Font.Medium
            color: chip.prominent ? picker.base : picker.ink
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
    }
    ColumnLayout {
        anchors.fill: parent
        anchors.leftMargin:picker.consoleMode ? picker.width*(picker.split ? .455:.058) : picker.compact ? 13:21
        anchors.rightMargin:picker.consoleMode ? picker.width*.058 : picker.compact ? 13:21
        anchors.topMargin:picker.consoleMode && !picker.compact ? picker.height*.14 : picker.compact ? 13:21
        anchors.bottomMargin:picker.consoleMode && !picker.compact ? picker.height*.13 : picker.compact ? 13:21
        spacing: 11
        RowLayout {
            Layout.fillWidth: true
            visible:!picker.consoleMode || picker.compact
            Caption {text:picker.title;font.pixelSize:Math.round(20*picker.factor);font.weight:Font.DemiBold}
            Chip {text:I18n.tr("Cancel");onClicked:picker.canceled()}
        }
        RowLayout {
            visible: !picker.typing && !picker.split
            Layout.fillWidth: true
            Chip {text:"‹";Accessible.name:I18n.tr("Parent folder");enabled:picker.path!=="/";onClicked:picker.up()}
            Chip {text:"~";Accessible.name:I18n.tr("Home folder");onClicked:picker.showDirectory(picker.home)}
            Caption {
                text: picker.path
                elide: Text.ElideLeft
                color: picker.muted
            }
        }
        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumHeight: 0
            visible: !picker.typing
            clip: true
            highlightMoveDuration:GameMotion.duration(185)
            highlightMoveVelocity:-1
            model: files
            spacing: picker.consoleMode ? 7:3
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar {}
            delegate: Button {
                id: row
                required property string fileName
                required property bool fileIsDir
                required property int index
                readonly property bool chosen: index===list.currentIndex
                width: list.width-10
                height: (picker.consoleMode ? 50:44)*picker.factor
                hoverEnabled: true
                padding: 9
                Accessible.name: fileName
                Accessible.selected: chosen
                onClicked: {list.currentIndex=index;picker.choose(index)}
                onActiveFocusChanged: if(activeFocus)list.currentIndex=index
                background: Rectangle {
                    radius: picker.consoleMode ? 16*picker.unit:11
                    color: row.chosen ? Qt.alpha(picker.outline,picker.consoleMode?.14:.23) : Qt.alpha(picker.ink,row.hovered ? .12 : picker.consoleMode ? 0:.045)
                    border.width: row.chosen ? 2 : 0
                    border.color: picker.outline
                    Rectangle {
                        anchors.fill:parent;radius:parent.radius
                        visible:picker.consoleMode && row.chosen && !SettingsPreferences.accessibility.reduceTransparency
                        gradient:Gradient {
                            GradientStop {position:0;color:"#20ffffff"}
                            GradientStop {position:1;color:"#02ffffff"}
                        }
                    }
                }
                contentItem: RowLayout {
                    spacing: 12
                    GalleryPngIcon {iconName:row.fileIsDir ? "drive" : "document";size:Math.round(18*picker.factor);foreground:picker.ink}
                    Caption {text:row.fileName;elide:Text.ElideMiddle;font.weight:row.chosen?Font.DemiBold:Font.Normal}
                    GalleryPngIcon {visible:row.fileIsDir;iconName:"back";rotation:0;size:Math.round(12*picker.factor);foreground:picker.muted}
                }
            }
            Caption {
                anchors.centerIn: parent
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                visible: !files.count
                text: files.status===FolderListModel.Loading ? I18n.tr("Loading…") : I18n.tr("No matching files")
                color: picker.muted
            }
        }
        TextField {
            id: name
            visible: picker.saving
            Layout.fillWidth: true
            text: picker.suggested
            color: picker.ink
            font.family: "SF Pro Text"
            font.pixelSize: 15*picker.factor
            maximumLength: 144
            onTextChanged: picker.replaceExisting=false
            Accessible.name: I18n.tr("File name")
            background: Rectangle {
                radius: 10
                color: Qt.alpha(picker.ink,.08)
                border.color: name.activeFocus || picker.typing ? picker.outline : picker.divider
            }
            onAccepted: picker.commit()
        }
        Loader {
            id: keys
            visible: active
            active: picker.typing
            Layout.fillWidth: true
            sourceComponent: GameKeys {
                dark:picker.consoleMode || !Theme.isLight
                field: name
                keyHeight: Math.max(18,Math.min(picker.consoleMode ? 72:42,(picker.height-210)/6))
                onDone: {picker.typing=false;picker.forceActiveFocus()}
            }
        }
        RowLayout {
            visible: !picker.typing && (!picker.consoleMode || picker.compact)
            Layout.fillWidth: true
            spacing: 9
            Chip {
                Layout.maximumWidth: picker.width*.44
                text: I18n.tr(picker.hidden?"Hide hidden files":"Show hidden files")
                onClicked: picker.hidden=!picker.hidden
            }
            Item {Layout.fillWidth:true}
            Chip {
                visible: picker.directory || picker.saving
                prominent: true
                enabled: !picker.saving || picker.nameValid
                Layout.maximumWidth: picker.width*.45
                text: picker.directory ? I18n.tr("Choose folder") : picker.replaceExisting ? I18n.tr("Replace file?") : I18n.tr("Save")
                onClicked: picker.commit()
            }
        }
        RowLayout {
            Layout.fillWidth: true
            visible: !picker.consoleMode && !picker.typing && !!Controllers.driver && !picker.compact
            ControllerPrompt {action:2;caption:I18n.tr("Hidden files")}
            ControllerPrompt {visible:picker.saving;action:3;caption:I18n.tr("File name")}
            Item {Layout.fillWidth:true}
            ControllerPrompt {action:1;caption:I18n.tr("Cancel")}
            ControllerPrompt {action:picker.saving || picker.directory ? 6 : 0;caption:I18n.tr(picker.saving?"Save":"Select")}
        }
    }
}

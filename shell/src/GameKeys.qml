pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Effects
import QtQuick.Layouts
import qs.services
import qs.components

FocusScope {
    id: root
    required property var field
    readonly property var keyPrefs:SettingsPreferences.accessibility
    readonly property bool quick:GameMode.quickGaming
    readonly property string layout:quick?keyPrefs.gamingKeyLayout:"QWERTY"
    property bool preferLower:false
    readonly property bool startLower:preferLower || (quick && keyPrefs.gamingKeyLower)
    property bool preserveCase:false
    property string language:quick && ["en","pt_BR","es"].includes(keyPrefs.gamingKeyLang) ? keyPrefs.gamingKeyLang :
        ["en","pt_BR","es"].includes(I18n.lang) ? I18n.lang : "en"
    property bool lower:startLower
    property bool symbols: false
    property bool consoleForm:false
    property bool submitEnabled:true
    property bool accentsMode:false
    property string acceptLabel:I18n.tr("Done")
    property bool multiline: false
    property int currentRow: 1
    property int currentColumn: 0
    property int keyHeight: 40
    readonly property real factor: SettingsPreferences.accessibility.textScale
    readonly property bool contrast:SettingsPreferences.accessibility.increaseContrast
    property Item backdrop:null
    property bool dark:!Theme.isLight
    readonly property bool compact:width<570*factor || keyHeight<32
    readonly property bool solid:contrast || SettingsPreferences.accessibility.reduceTransparency
    readonly property color ink:dark?"#f8f9fc":"#161921"
    readonly property real gap:Math.round(Math.min(Math.max(3,keyHeight*.145),width*.009))
    readonly property real inset:consoleForm?0:Math.min(width*.032,Math.max(8,keyHeight*.41))
    readonly property real keyRadius:Math.min(19,keyHeight*.246)
    readonly property real corner:Math.round(keyRadius+inset*.93)
    readonly property real keyType:Math.min(keyHeight*.49,Math.max(14,Math.min(39,width*.022)*factor))
    readonly property real headerType:Math.min(keyType*.85,keyHeight*.396,Math.max(12,width*.018))
    readonly property bool padIgnore:true
    readonly property bool physical:Controllers.method==="controller" && !!(Controllers.driver || Controllers.pad) && !Controllers.overlayBlocked
    readonly property real rowHeight:Math.max(23,Math.round(keyHeight*.82))
    readonly property string localeLabel: ({en:"English",pt_BR:"Português (Brasil)",es:"Español"})[language] || "English"
    readonly property var rows: {
        const local = language==="pt_BR" ? "Ç" : language==="es" ? "Ñ" : "'"
        const accents = language==="pt_BR" ? "ÁÀÂÃÉÊÍÓÔÕÚ" : language==="es" ? "ÁÉÍÓÚÜ¿¡" : ".,!?/-_@"
        const letters=layout==="AZERTY"?["AZERTYUIOP","QSDFGHJKLM","⇧WXCVBN"+local+"⌫",accents]:
            layout==="QWERTZ"?["QWERTZUIOP","ASDFGHJKL"+local,"⇧YXCVBNM⌫",accents]:
            ["QWERTYUIOP","ASDFGHJKL"+local,"⇧ZXCVBNM⌫",accents]
        const punct = ["1234567890","@#$%&*()-+", "[]{}:;!?⌫", ".,/\\_~^'\"|<>=\u0060"]
        if(consoleForm) {
            const extended=language==="es"?["ÁÉÍÓÚÑÜ¿¡","ÀÈÌÒÙÇÄËÏ","⇧ÖÜÂÊÎÔÛ⌫"]:
                ["ÁÀÂÃÄÉÈÊËÍ","ÌÎÏÓÒÔÕÖÚÙ","⇧ÛÜÇÑÝÆØ⌫"]
            const lines=symbols?punct:(accentsMode?extended:letters.slice(0,3)).map(s=>lower?s.toLowerCase():s)
            return lines.concat([multiline?"⋯◌◀ ▶↵◎":"⋯◌◀ ▶◎","✓"])
        }
        const keys = symbols ? punct : letters.map(s=>lower ? s.toLowerCase():s)
        return keys.concat([multiline?"⋯◀ ▶↵✓":"⋯◀ ▶✓"])
    }
    readonly property string activeKey: rows[currentRow]?.[currentColumn] || ""
    readonly property int rowCount: rows.length
    signal done()
    implicitHeight:Math.ceil(body.implicitHeight+inset*1.92)
    implicitWidth:700
    onVisibleChanged: if (visible) reset()
    onFieldChanged: reset()
    onStartLowerChanged:lower=startLower
    function reset() {
        currentRow=1
        currentColumn=0
        symbols=false
        accentsMode=false
        lower=startLower
    }
    // Cursor positions in Qt text controls are UTF-16 offsets. Step over
    // accents, emoji modifiers and joined pictographs as one visible unit.
    function nextBoundary(text,start) {
        if(start>=text.length)return text.length
        const first=text.codePointAt(start)
        let i=start+(first>65535?2:1)
        if(first===13 && text.charCodeAt(i)===10)return i+1
        let join=false
        let regional=first>=0x1f1e6 && first<=0x1f1ff
        while(i<text.length) {
            const c=text.codePointAt(i)
            const mark=(c>=0x300 && c<=0x36f) || (c>=0x1ab0 && c<=0x1aff) ||
                (c>=0x1dc0 && c<=0x1dff) || (c>=0x20d0 && c<=0x20ff) ||
                (c>=0xfe00 && c<=0xfe0f) || (c>=0xfe20 && c<=0xfe2f) ||
                (c>=0x1f3fb && c<=0x1f3ff) || (c>=0xe0020 && c<=0xe007f)
            if(!mark && !join && c!==0x200d && !(regional && c>=0x1f1e6 && c<=0x1f1ff))break
            join=c===0x200d
            regional=false
            i+=c>65535?2:1
        }
        return i
    }
    function previousBoundary(text,end) {
        let i=0
        while(i<end) {
            const next=nextBoundary(text,i)
            if(next>=end || next===i)break
            i=next
        }
        return i
    }
    function erase() {
        const f=field
        if (!f || f.readOnly) return
        if(f.selectedText) f.remove(f.selectionStart,f.selectionEnd)
        else if(f.cursorPosition>0) f.remove(previousBoundary(f.text,f.cursorPosition),f.cursorPosition)
    }
    function switchLanguage(direction) {
        const langs=["en","pt_BR","es"]
        language=langs[(langs.indexOf(language)+direction+3)%3]
        currentColumn=Math.min(currentColumn,rows[currentRow].length-1)
    }
    function typeKey(c) {
        const f=field
        if (!c || !f || f.readOnly) return
        if(c==="✓") done()
        else if (c==="⇧") lower=!lower
        else if(c==="◎")switchLanguage(1)
        else if(c==="◌"){
            accentsMode=!accentsMode
            symbols=false
            currentRow=0
            currentColumn=0
        }
        else if (c==="⋯") {
            accentsMode=false
            symbols=!symbols
            currentRow=symbols?0:1
            currentColumn=0
        } else if(c==="⌫") erase()
        else if(c==="◀" || c==="▶") {
            if(f.selectedText)f.cursorPosition=c==="◀"?f.selectionStart:f.selectionEnd
            else f.cursorPosition=c==="◀"?previousBoundary(f.text,f.cursorPosition):nextBoundary(f.text,f.cursorPosition)
        } else {
            if(f.selectedText) erase()
            f.insert(f.cursorPosition,c==="↵"?"\n":c)
            if(quick && keyPrefs.gamingAutoShift && !preserveCase && !symbols) {
                const before=f.text.slice(0,f.cursorPosition)
                if(c==="↵" || /[.!?]\s+$/.test(before))lower=false
                else if(c.toLowerCase()!==c.toUpperCase())lower=true
            }
        }
    }
    function weight(c) {
        if(consoleForm && c==="◎")return 1.5
        if(c===" ") return 4.2
        if(c==="✓") return compact?1.35:2
        if(c==="⋯")return 1.58
        if(["⇧","⌫"].includes(c)) return 1.41
        return 1
    }
    function span(row) {
        let result=0
        for(const c of row) result+=weight(c)
        return result
    }
    function vertical(step) {
        const from=rows[currentRow]
        const target=Math.min(rows.length-1,Math.max(0,currentRow+step))
        const to=rows[target]
        const center=consoleForm && from==="✓"?.855:(span(from.slice(0,currentColumn))+weight(activeKey)/2)/span(from)
        let best=Infinity
        let index=0
        for(let i=0;i<to.length;i++) {
            const diff=Math.abs((span(to.slice(0,i))+weight(to[i])/2)/span(to)-center)
            if(diff<best) {best=diff;index=i}
        }
        currentRow=target
        currentColumn=index
    }
    function navigate(b) {
        if (b===0) typeKey(activeKey)
        else if (b===1 || b===6) done()
        else if (b===2) erase()
        else if (b===3) { if(symbols) typeKey("⋯"); else lower=!lower }
        else if (b===9 || b===10) switchLanguage(b===9?-1:1)
        else if (b===4) typeKey("⋯")
        else if (b===7 || b===8) typeKey(b===7?"◀":"▶")
        else if (b===101) typeKey(" ")
        else if (b===102) { if(multiline) typeKey("↵"); else done() }
        else if (b===11 || b===12) vertical(b===11?-1:1)
        else if (b===13 || b===14) {
            const n=rows[currentRow].length
            currentColumn=(currentColumn+n+(b===13?-1:1))%n
        }
    }
    function label(c) {
        return ({" ":I18n.tr("Space key"),"✓":acceptLabel,"◌":I18n.tr("Accented letters"),"◎":localeLabel,"⌫":I18n.tr("Delete character"),
            "⇧":I18n.tr("Shift key"),"◀":I18n.tr("Move left"),"▶":I18n.tr("Move right"),
            "↵":I18n.tr("New line"),"⋯":I18n.tr(symbols?"Letters":"Numbers and symbols")})[c] || c
    }
    RectangularShadow {
        visible:!root.solid && !root.consoleForm
        anchors.fill:parent
        radius:root.corner
        blur:Math.min(64,root.keyHeight*.87)
        offset.y:root.keyHeight*.22
        color:root.dark?"#6600040c":"#2307294a"
    }
    Loader {
        anchors.fill:parent
        active:root.visible && !!root.backdrop && !root.solid && width>0 && height>0
        sourceComponent:Item {
            ShaderEffectSource {
                id:sample
                sourceItem:root.backdrop
                sourceRect:{
                    const origin=root.parent.mapToItem(root.backdrop,root.x,root.y)
                    return Qt.rect(origin.x,origin.y,root.width,root.height)
                }
                textureSize:Qt.size(Math.ceil(root.width*.25),Math.ceil(root.height*.25))
                visible:false
                smooth:true
            }
            Rectangle {
                id:mask
                anchors.fill:parent
                visible:false
                layer.enabled:true
                radius:root.corner
            }
            MultiEffect {
                anchors.fill:parent
                source:sample
                blurEnabled:true
                blurMax:24
                blur:1
                saturation:.3
                maskEnabled:true
                maskSource:mask
                autoPaddingEnabled:false
            }
        }
    }
    Rectangle {
        anchors.fill:parent
        radius:root.corner
        visible:!root.consoleForm
        gradient:Gradient {
            GradientStop {position:0;color:root.solid?(root.dark?"#202125":"#e4e8ee"):
                root.dark?(root.backdrop?"#8b414c58":"#f439414a"):(root.backdrop?"#b9f0f5ff":"#f6eff2f8")}
            GradientStop {position:.62;color:root.solid?(root.dark?"#202125":"#e4e8ee"):
                root.dark?(root.backdrop?"#b222252b":"#fa23252a"):(root.backdrop?"#b9e0e7f0":"#f7dfe6ef")}
            GradientStop {position:1;color:root.solid?(root.dark?"#202125":"#e4e8ee"):
                root.dark?(root.backdrop?"#b938414b":"#f8353b42"):(root.backdrop?"#dcedf3fb":"#faeef2fa")}
        }
        border.width:root.contrast?2:1
        border.color:root.contrast?root.ink:root.dark?"#60c4d5e6":"#eeffffff"
    }
    component Hint:Item {
        id:hint
        required property int code
        required property string title
        property bool trailing:false
        readonly property int button:Controllers.promptButton(Controllers.driver || Controllers.pad,code)
        readonly property bool show:root.physical && Controllers.promptStyle!=="keyboard" && button>=0
        height:root.rowHeight
        Accessible.role:Accessible.Button
        Accessible.name:title
        Accessible.onPressAction:root.navigate(code)
        Row {
            anchors.verticalCenter:parent.verticalCenter
            x:Math.max(0,Math.min(hint.width-width,hint.trailing ? root.inset*1.55 : root.inset*.48))
            spacing:Math.min(16,root.inset*.68)
            Rectangle {
                visible:hint.show
                anchors.verticalCenter:parent.verticalCenter
                width:mark.face ? height : Math.max(height,mark.implicitWidth+7)
                height:Math.min(root.rowHeight*.79,root.headerType*1.55)
                radius:height/2
                color:Qt.alpha(root.ink,root.contrast?1:.9)
                ControllerGlyph {
                    id:mark
                    anchors.fill:parent
                    text:hint.show ? Controllers.promptName(hint.button,Controllers.driver || Controllers.pad):""
                    pixels:Math.round(root.headerType*.96)
                    color:root.dark?"#1d2128":"#ffffff"
                }
            }
            Text {
                anchors.verticalCenter:parent.verticalCenter
                color:root.ink
                font.family:"SF Pro Text"
                font.pixelSize:Math.round(root.headerType)
                font.weight:Font.Medium
                text:hint.title
                width:Math.min(implicitWidth,hint.width-(hint.show?mark.parent.width+parent.spacing:0))
                elide:Text.ElideRight
            }
        }
        HoverHandler {cursorShape:Qt.PointingHandCursor}
        TapHandler {onTapped:root.navigate(hint.code)}
    }
    Column {
        id:body
        anchors.centerIn:parent
        width:parent.width-2*root.inset
        spacing:root.gap
        Item {
            id:header
            visible:!root.consoleForm
            width:body.width
            height:root.rowHeight+Math.round(root.gap*.83)
            Hint {
                visible:!root.compact
                width:Math.max(0,locale.x-6)
                title:root.symbols?I18n.tr("Letters"):I18n.tr("Shift key")
                code:3
            }
            Rectangle {
                id:locale
                anchors.horizontalCenter:parent.horizontalCenter
                width:Math.min(header.width,Math.max(header.width*.301,localeName.implicitWidth+height*1.9))
                height:root.rowHeight
                radius:height/2
                border.width:root.contrast?2:1
                border.color:root.contrast?root.ink:root.dark?"#22ffffff":"#5cffffff"
                color:root.solid?(root.dark?"#363840":"#ffffff"):root.dark?"#20ffffff":"#a6ffffff"
                Text {
                    id:localeName
                    anchors.centerIn:parent
                    font.family:"SF Pro Text"
                    font.weight:Font.Medium
                    font.pixelSize:Math.round(Math.max(12,root.headerType))
                    color:root.ink
                    text:root.localeLabel
                }
                Repeater {
                    model:[-1,1]
                    Button {
                        id:arrow
                        required property int modelData
                        x:modelData===1?parent.width-width:0
                        width:parent.width/2
                        height:parent.height
                        focusPolicy:Qt.NoFocus
                        hoverEnabled:true
                        padding:0
                        Accessible.name:I18n.tr("Change language")+" · "+root.localeLabel
                        onClicked:root.switchLanguage(modelData)
                        background:Rectangle {
                            radius:height/2
                            x:arrow.modelData===1?arrow.width-width:0
                            width:height
                            color:arrow.hovered?Qt.alpha(root.ink,.13):"transparent"
                        }
                        contentItem:Item {
                            GalleryPngIcon {
                                anchors.verticalCenter:parent.verticalCenter
                                x:arrow.modelData===1 ? parent.width-(size+arrow.height)/2:(arrow.height-size)/2
                                iconName:"back"
                                rotation:arrow.modelData<0?180:0
                                size:Math.round(Math.max(13,root.headerType*.92))
                                foreground:root.ink
                            }
                        }
                    }
                }
            }
            Hint {
                visible:!root.compact
                x:locale.x+locale.width+6
                width:Math.max(0,header.width-x)
                title:I18n.tr("Delete character")
                trailing:true
                code:2
            }
        }
        Repeater {
            model:root.rows.length
            Row {
                id:line
                required property int index
                readonly property string chars:root.rows[index]
                readonly property bool submit:root.consoleForm && chars==="✓"
                Text {
                    visible:line.submit
                    width:line.submit ? line.width*.71-line.spacing:0
                    height:root.keyHeight
                    color:"#d7e3f4"
                    elide:Text.ElideRight
                    verticalAlignment:Text.AlignVCenter
                    text:root.localeLabel
                    font.family:"SF Pro Text"
                    font.pixelSize:Math.round(root.headerType)
                    TapHandler {onTapped:root.switchLanguage(1)}
                }
                readonly property real unit: (width+spacing)/root.span(chars)
                width:body.width
                spacing:root.gap
                Repeater {
                    model:line.chars.length
                    Button {
                        id:key
                        required property int index
                        readonly property string value:line.chars[index] || ""
                        readonly property bool selected:root.currentRow===line.index && root.currentColumn===index
                        readonly property bool accepted:value==="✓"
                        readonly property bool primary:root.consoleForm && accepted && root.submitEnabled
                        Accessible.description:accepted && !root.submitEnabled?I18n.tr("Unavailable"):""
                        readonly property bool control:line.index>=root.rows.length-(root.consoleForm?2:1) || value==="⇧" || value==="⌫"
                        objectName:"game-key-"+line.index+"-"+index
                        width:line.submit ? line.width*.29:Math.max(8,line.unit*root.weight(value)-line.spacing)
                        height:root.keyHeight
                        padding:0;horizontalPadding:0;verticalPadding:0
                        focusPolicy:Qt.NoFocus
                        hoverEnabled:true
                        text: root.consoleForm && value==="◀"?"‹":root.consoleForm && value==="▶"?"›":value==="◌"?(root.accentsMode?"ABC":"ÀÁ"):value==="◎"?"⊕":value==="⋯"?(root.symbols?"ABC":"123") :
                              value===" " || (accepted && !root.compact)?root.label(value):value
                        autoRepeat:value==="⌫" && SettingsPreferences.accessibility.controllerDelete
                        autoRepeatInterval:Controllers.pad?.repeatRate || 85
                        autoRepeatDelay:Controllers.pad?.repeatDelay || 380
                        Accessible.name:root.label(value)
                        Accessible.selected:selected
                        onClicked:{
                            root.currentRow=line.index
                            root.currentColumn=index
                            root.typeKey(value)
                        }
                        scale:down?.965:selected?1.022:1
                        Behavior on scale {NumberAnimation{duration:ShellMotion.duration(85);easing.type:Easing.OutCubic}}
                        Image {
                            visible:key.value==="◎"
                            anchors.centerIn:parent
                            source:visible?Qt.resolvedUrl("assets/icons/notch/globe.svg"):""
                            width:Math.round(key.height*.39);height:width
                            sourceSize:Qt.size(width*2,height*2)
                            layer.enabled:visible
                            layer.effect:MultiEffect {colorization:1;colorizationColor:key.selected ? "#11151d":"white"}
                        }
                        contentItem:Text {
                            text:key.value==="◎"?"":key.text
                            textFormat:Text.PlainText
                            color:key.selected || key.primary ? "#11151d" : key.accepted ? "white":root.ink
                            font.family:"SF Pro Text"
                            font.pixelSize:Math.round(key.control && !["⇧","⌫","◀","▶"].includes(key.value)?root.headerType:root.consoleForm?Math.min(key.height*.45,root.keyType*1.13):root.keyType)
                            font.weight:key.selected || key.accepted?Font.DemiBold:Font.Medium
                            fontSizeMode:Text.HorizontalFit
                            minimumPixelSize:10
                            elide:Text.ElideRight
                            horizontalAlignment:Text.AlignHCenter
                            verticalAlignment:Text.AlignVCenter
                        }
                        background:Item {
                            Loader {
                                active:!root.consoleForm && !root.solid && key.selected
                                anchors.fill:parent
                                sourceComponent:RectangularShadow {
                                    radius:root.keyRadius
                                    blur:Math.min(22,key.height*.32)
                                    spread:2
                                    color:"#ba448fff"
                                }
                            }
                            Rectangle {
                                anchors.fill:parent
                                id:keyFace
                                anchors.margins:key.selected?-1:0
                                radius:root.keyRadius
                                border.color:key.selected ? "white" : root.contrast?root.ink:root.consoleForm?"#25ffffff":
                                    key.accepted?"#7aaadfff":root.dark?(key.control?"#50ffffff":"#2be3f2ff"):"#dfffffff"
                                border.width:key.selected || root.contrast?2:1
                                Rectangle {
                                    visible:root.consoleForm && key.selected
                                    anchors.fill:parent
                                    anchors.margins:root.contrast?-4:-3
                                    radius:parent.radius+3
                                    color:"transparent"
                                    border.width:root.contrast?2:1
                                    border.color:root.contrast?"white":"#afffffff"
                                }
                                readonly property color fill:root.consoleForm?(key.selected?(root.contrast?"white":"#d4e6ff"):key.primary?"white":root.solid?"#364256":key.accepted?"#38ffffff":"#1affffff"):
                                    key.selected?"#d4e2f6":key.accepted?"#1263bc":
                                    root.solid?(root.dark?"#42454d":"#ffffff"):
                                    root.dark?(key.control?"#31ffffff":"#22ffffff"):(key.control?"#b4f7faff":"#d3ffffff")
                                gradient:Gradient {
                                    GradientStop {position:0;color:root.consoleForm?keyFace.fill:key.selected?"#f3f8ff":key.accepted?"#307fd3":keyFace.fill}
                                    GradientStop {position:.48;color:keyFace.fill}
                                    GradientStop {position:1;color:root.consoleForm?keyFace.fill:key.selected?"#cadaf0":key.accepted?"#1362b8":keyFace.fill}
                                }
                                Rectangle {
                                    anchors.fill:parent
                                    radius:parent.radius
                                    color:Qt.alpha(root.ink,key.down?.18:key.hovered && !key.selected?.1:0)
                                }
                                Rectangle {
                                    anchors.fill:parent;anchors.margins:1
                                    radius:parent.radius-1
                                    border.color:root.consoleForm?"transparent":key.selected?"#438ef6":root.dark?"#0fffffff":"#090b2650"
                                    border.width:key.selected?1.5:1
                                    color:"transparent"
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

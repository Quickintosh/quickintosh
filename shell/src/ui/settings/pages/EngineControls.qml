pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import qs.components
import qs.settingsapp as Settings
import qs.services
import qs.ui.settings.widgets

ScrollView {
    id: root
    required property var project
    required property string output
    readonly property bool remote:project.kind==="remote"
    readonly property string itemId: remote || project.section==="workshop" ? project.id : ""
    readonly property bool removable: !!itemId && (!remote || subscribed)
    readonly property bool inUse: removable && WorkshopWallpapers.references(itemId).length>0
    property bool confirming:false
    property bool fullPreview:false
    readonly property bool installed: remote ? !!localItem : !project.error
    readonly property bool current: installed && WallpaperSettings.projectFor(output)?.path===(remote ? localItem : project).path
    readonly property var tags: Array.isArray(project.tags) ? project.tags : []
    readonly property string kind: remote ? tags.find(t=>["Scene","Video","Web","Preset"].includes(t)) || "" : ({scene:"Scene",video:"Video",web:"Web",preset:"Preset"})[project.kind] || "Wallpaper Engine"
    readonly property string image: remote ? project.preview || "" : project.preview ? QuickLookState.urlFor(project.preview) : ""
    contentWidth: availableWidth
    ScrollBar.vertical: Settings.SettingsScrollBar {parent:root;anchors.right:parent.right;anchors.top:parent.top;anchors.bottom:parent.bottom}
    ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
    onProjectChanged: confirming=false
    readonly property var localItem: remote ? WorkshopWallpapers.projects.find(p=>p.section==="workshop" && p.id===itemId && !p.error) : null
    readonly property bool subscribed: !!itemId && !!WorkshopWallpapers.results.find(p=>p.id===itemId)?.subscribed
    readonly property var settings:WallpaperSettings.controls(output,project.path || "")
    readonly property var playlist:WallpaperSettings.profile(output).playlist || []
    readonly property bool listed:playlist.some(p=>p.path===project.path)
    function save(key,value){WallpaperSettings.configure(output,project.path,key,value)}
    function change(key,value){WallpaperSettings.set(output,key,value)}
    function update(key,value){save("values",Object.assign({},settings.values,{[key]:value}))}
    function colorValue(value){
        const rgb=String(value).split(" ").map(Number)
        return rgb.length>=3 ? Qt.rgba(rgb[0],rgb[1],rgb[2],1):"#000000"
    }
    clip:true
    component Caption: Text {
        font.family:"SF Pro Text";font.pixelSize:13;color:Theme.textPrimary
        textFormat:Text.PlainText;elide:Text.ElideRight;Layout.fillWidth:true
    }
    ColumnLayout {
        width:Math.max(0,root.availableWidth-22)
        spacing:16
        CFClippingRect {
            Layout.fillWidth:true
            Layout.preferredHeight:Math.max(152,Math.min(300,width*0.54,root.height*0.42))
            radius:17
            color:Theme.isLight ? "#e3e3e8" : "#29292c"
            Image {
                id:hero
                anchors.fill:parent
                fillMode: root.fullPreview ? Image.PreserveAspectFit : Image.PreserveAspectCrop
                TapHandler {onTapped:root.fullPreview=!root.fullPreview}
                HoverHandler {cursorShape:Qt.PointingHandCursor}
                source:root.image
                asynchronous:true
                sourceSize:Qt.size(1280,720)
            }
            BusyIndicator {anchors.centerIn:parent;running:hero.status===Image.Loading}
            Caption {
                anchors.centerIn:parent;visible:hero.status===Image.Error || hero.status===Image.Null
                text:I18n.tr("Preview unavailable");color:Theme.textSecondary
            }
            Rectangle {
                anchors.left:parent.left;anchors.bottom:parent.bottom;anchors.margins:12
                width:badge.implicitWidth+20;height:25;radius:12.5;color:"#b3222226"
                Caption {
                    id:badge;anchors.centerIn:parent;font.pixelSize:12;color:"white";font.weight:Font.Medium
                    text:root.current ? "✓  "+I18n.tr("Current wallpaper") : I18n.tr(root.kind || "Workshop")
                }
            }
        }
        ColumnLayout {
            Layout.fillWidth:true;spacing:5
            Caption {
                text:root.project.name || root.itemId
                font.family:"SF Pro Display";font.pixelSize:22;font.weight:Font.DemiBold
                wrapMode:Text.Wrap;maximumLineCount:2
            }
            Caption {
                text:[I18n.tr(root.kind),root.itemId ? "Steam Workshop" : "Wallpaper Engine"]
                    .concat(root.tags.filter(t=>t!==root.kind).slice(0,4).map(t=>I18n.tr(String(t)))).filter(Boolean).join("  ·  ")
                color:Theme.textSecondary;wrapMode:Text.Wrap;maximumLineCount:2
            }
            Caption {
                visible:!!root.project.error
                text:I18n.tr(root.project.error || "")+"  "+(root.project.dependency || "")
                color:Theme.textSecondary;wrapMode:Text.Wrap
            }
        }
        Flow {
            Layout.fillWidth:true
            spacing:8;visible:!root.confirming && implicitHeight>0
            TahoeButton { settingsAction:true;
                visible:root.installed && !root.current
                highlighted:true;text:I18n.tr("Apply")
                onClicked:{
                    WallpaperSettings.apply(root.output,"desktop",root.remote ? root.localItem : root.project)
                    if(root.remote) WorkshopWallpapers.applied()
                }
            }
            TahoeButton { settingsAction:true;
                visible:root.remote && !root.localItem
                enabled:!WorkshopWallpapers.busy;highlighted:true
                text:root.subscribed ? I18n.tr("Download & Apply") : I18n.tr("Subscribe & Apply")
                onClicked:WorkshopWallpapers.subscribe(root.itemId,root.output,true)
            }
            TahoeButton { settingsAction:true;
                visible:root.remote && !root.subscribed
                enabled:!WorkshopWallpapers.busy;text:I18n.tr("Subscribe")
                onClicked:WorkshopWallpapers.subscribe(root.itemId,root.output,false)
            }
            TahoeButton { settingsAction:true;
                visible:root.project.error==="Missing dependency";enabled:!WorkshopWallpapers.busy
                text:I18n.tr("Install dependency");onClicked:WorkshopWallpapers.subscribe(root.project.dependency,root.output,false)
            }
            TahoeButton { settingsAction:true;
                visible:!!root.project.error && !!root.project.preview;text:I18n.tr("Use preview")
                onClicked:WallpaperSettings.apply(root.output,"desktop",{path:root.project.preview})
            }
            TahoeButton { settingsAction:true;
                objectName:"unsubscribe"
                visible:root.removable;enabled:!WorkshopWallpapers.busy
                text:I18n.tr("Unsubscribe")+"…"
                onClicked:root.confirming=true
            }
        }
        ContentSection {
            visible:root.confirming
            Caption {font.weight:Font.DemiBold;wrapMode:Text.Wrap;text:I18n.tr("Unsubscribe from this wallpaper?")}
            Caption {
                wrapMode:Text.Wrap;color:Theme.textSecondary
                text:root.inUse ? I18n.tr("This wallpaper is in use. A built-in landscape will replace it on affected screens when Steam removes it.") :
                      I18n.tr("Steam will remove its files. Presets that depend on this wallpaper may stop working.")
            }
            RowLayout {
                Layout.fillWidth:true
                Item {Layout.fillWidth:true}
                TahoeButton { settingsAction:true;text:I18n.tr("Cancel");onClicked:root.confirming=false}
                TahoeButton { settingsAction:true;
                    objectName:"confirmUnsubscribe"
                    enabled:!WorkshopWallpapers.busy
                    text:root.inUse ? I18n.tr("Replace & Remove") : I18n.tr("Remove")
                    Layout.preferredWidth:root.inUse ? 174 : 104
                    background:Rectangle {radius:9;color:parent.down ? "#b72720" : parent.hovered ? "#de3d32":"#ce3027"}
                    contentItem:Caption {text:parent.text;font.pixelSize:12;fontSizeMode:Text.HorizontalFit;minimumPixelSize:10;color:"white";horizontalAlignment:Text.AlignHCenter}
                    onClicked:{root.confirming=false;WorkshopWallpapers.unsubscribe(root.itemId)}
                }
            }
        }
        ContentSection {
            visible:!root.confirming && !root.remote && !root.project.error
            title:I18n.tr("Playback")
            RowLayout {
                Caption {text:I18n.tr("Picture position")}
                TahoeCombo {model:["fill","fit","stretch","center"];currentIndex:model.indexOf(root.settings.scaling || "fill");onActivated:i=>root.save("scaling",model[i])}
            }
            Repeater {
                model:[["fps","FPS",10,144,30,1],["render-scale","Render scale",.1,1,1,.05],["zoom","Zoom",.5,3,1,.05],["alignment-position","Alignment",0,100,50,1],["volume","Volume",0,100,0,1]]
                delegate:RowLayout {
                    id:sliderRow
                    required property var modelData
                    Caption {text:I18n.tr(sliderRow.modelData[1])}
                    TahoeSlider {id:bar;Layout.preferredWidth:Math.min(190,root.availableWidth*.36);from:sliderRow.modelData[2];to:sliderRow.modelData[3];stepSize:sliderRow.modelData[5];value:root.settings[sliderRow.modelData[0]] ?? sliderRow.modelData[4];onMoved:root.save(sliderRow.modelData[0],value)}
                    Caption {Layout.maximumWidth:46;horizontalAlignment:Text.AlignRight;text:Number(bar.value.toFixed(2)).toString()}
                }
            }
        }
        ContentSection {
            visible:!root.confirming && !root.remote && !root.project.error
            title:I18n.tr("Effects & interaction")
            Repeater {
                model:[["automute","Auto mute",true],["reactive","Audio reactive",false],["mouse","Mouse interaction",true],["parallax","Parallax",true],["particles","Particles",true],["animations","Animations",true],["internet","Allow internet access",false]]
                delegate:ConfigSwitch {
                    required property var modelData
                    visible:modelData[0]!=="internet" || root.project.renderer==="web"
                    text:I18n.tr(modelData[1]);checked:root.settings[modelData[0]] ?? modelData[2];onToggled:v=>root.save(modelData[0],v)
                }
            }
            TahoeField {Layout.fillWidth:true;placeholderText:I18n.tr("Hidden layers (IDs, comma separated)");text:root.settings.object || "";onEditingFinished:root.save("object",text)}
            TahoeField {Layout.fillWidth:true;placeholderText:I18n.tr("Disabled effects (IDs, comma separated)");text:root.settings.effect || "";onEditingFinished:root.save("effect",text)}
        }
        ContentSection {
            visible:!root.confirming && !root.remote && !root.project.error
            title:I18n.tr("Playlist")+" ("+root.playlist.length+")"
            Flow {
                Layout.fillWidth:true;spacing:8
                TahoeButton { settingsAction:true;
                    text:root.listed ? I18n.tr("Remove from playlist"):I18n.tr("Add to playlist")
                    onClicked:{
                        const p=root.project
                        root.change("playlist",root.listed ? root.playlist.filter(v=>v.path!==p.path):root.playlist.concat([{id:p.id,path:p.path,name:p.name,renderer:p.renderer,assets:p.assets,base:p.base,dependency:p.dependency,preview:p.preview}]))
                    }
                }
                TahoeCombo {model:["1 min","5 min","15 min","60 min"];currentIndex:[60,300,900,3600].indexOf(WallpaperSettings.profile(root.output).duration || 900);onActivated:i=>root.change("duration",[60,300,900,3600][i])}
                TahoeField {width:130;placeholderText:"08:00-18:00";text:WallpaperSettings.profile(root.output).schedule || "";validator:RegularExpressionValidator{regularExpression:/(([01]\d|2[0-3]):[0-5]\d-([01]\d|2[0-3]):[0-5]\d)?/} onEditingFinished:root.change("schedule",text)}
            }
            Repeater {
                model:root.playlist
                delegate:RowLayout {
                    id:entry
                    required property int index
                    required property var modelData
                    Caption {text:(entry.index+1)+". "+entry.modelData.name}
                    TahoeButton { settingsAction:true;text:"↑";enabled:entry.index>0;onClicked:{
                        const list=root.playlist.slice()
                        list.splice(entry.index-1,0,list.splice(entry.index,1)[0])
                        root.change("playlist",list)
                    }}
                    TahoeButton { settingsAction:true;text:I18n.tr("Remove");onClicked:root.change("playlist",root.playlist.filter(v=>v.path!==entry.modelData.path))}
                }
            }
            ConfigSwitch {text:I18n.tr("Random order");checked:WallpaperSettings.profile(root.output).randomize || false;onToggled:v=>root.change("randomize",v)}
            ConfigSwitch {text:I18n.tr("Change wallpaper");checked:WallpaperSettings.profile(root.output).cycling || false;onToggled:v=>root.change("cycling",v)}
        }
        ContentSection {
            visible:!root.confirming && !root.remote && !root.project.error && props.count>0
            title:I18n.tr("Wallpaper properties")
            Repeater {
                id:props
                model:Object.keys(root.project.properties || {}).filter(k=>["slider","combo","bool","color","textinput","text"].includes(root.project.properties[k]?.type)).sort((a,b)=>root.project.properties[a].order-root.project.properties[b].order)
                delegate:ColumnLayout {
                    id:prop
                    required property string modelData
                    readonly property var spec:root.project.properties[modelData]
                    readonly property var val:root.settings.values?.[modelData] ?? root.project.preset?.[modelData] ?? spec.value
                    readonly property string label:spec.text && !spec.text.startsWith("ui_") ? spec.text.replace(/<[^>]+>/g,""):modelData
                    Layout.fillWidth:true
                    Loader {
                        Layout.fillWidth:true
                        sourceComponent:prop.spec.type==="bool" ? toggle:prop.spec.type==="color" ? picker:prop.spec.type==="slider" ? range:prop.spec.type==="combo" ? combo:field
                    }
                    Component {id:toggle;ConfigSwitch{text:prop.label;checked:String(prop.val)==="true";onToggled:v=>root.update(prop.modelData,v)}}
                    Component {id:picker;ColorSetting{label:prop.label;value:root.colorValue(prop.val);onPicked:c=>root.update(prop.modelData,[c.r,c.g,c.b].join(" "))}}
                    Component {id:range;RowLayout{Caption{text:prop.label+"  "+prop.val}TahoeSlider{Layout.preferredWidth:Math.min(160,root.availableWidth*.4);from:Number(prop.spec.min ?? 0);to:Number(prop.spec.max ?? 100);value:Number(prop.val);stepSize:Number(prop.spec.step || .1);onMoved:root.update(prop.modelData,Number(value.toFixed(3)))}}}
                    Component {id:combo;RowLayout{Caption{text:prop.label}TahoeCombo{model:(prop.spec.options || []).map(o=>String(o.label || o.value));currentIndex:(prop.spec.options || []).findIndex(o=>o.value===prop.val);onActivated:i=>root.update(prop.modelData,prop.spec.options[i].value)}}}
                    Component {id:field;RowLayout{Caption{text:prop.label}TahoeField{Layout.fillWidth:true;text:String(prop.val ?? "");onEditingFinished:root.update(prop.modelData,text)}}}
                }
            }
        }
    }
}

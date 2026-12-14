pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import qs.components
import qs.services
import qs.ui.settings.widgets

ScrollView {
    id: root
    required property var project
    required property string output
    readonly property bool remote:project.kind==="remote"
    readonly property string itemId: remote ? project.id : project.dependency || ""
    readonly property var localItem: remote ? WorkshopWallpapers.projects.find(p=>p.section==="workshop" && p.id===itemId && !p.error) : null
    readonly property bool subscribed: !!WorkshopWallpapers.results.find(p=>p.id===itemId)?.subscribed
    Timer {
        interval: 5000
        repeat: true
        running: root.visible && !!root.itemId && WorkshopWallpapers.watching===root.itemId && !root.localItem
        onTriggered: if (!WorkshopWallpapers.busy) WorkshopWallpapers.scan()
    }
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
        width:root.availableWidth-12;spacing:12
        Image {
            Layout.fillWidth:true;Layout.preferredHeight:Math.min(310,root.availableWidth*.52);fillMode:Image.PreserveAspectFit
            source:root.remote ? root.project.preview:root.project.preview ? (WallpaperLibrary.thumbnails[root.project.preview] || QuickLookState.urlFor(root.project.preview)):""
            asynchronous:true;sourceSize:Qt.size(1024,576)
        }
        Caption {text:root.remote ? root.project.tags.join(" · "):I18n.tr(root.project.error || "")+"  "+(root.project.dependency || "");visible:!!text.trim()}
        TahoeButton {
            visible:!root.remote && !root.project.error && WallpaperSettings.projectFor(root.output)?.path!==root.project.path
            text:I18n.tr("Apply")
            onClicked:WallpaperSettings.apply(root.output,"desktop",root.project)
        }
        RowLayout {
            visible:root.remote && !!root.localItem
            TahoeButton {
                highlighted:true
                text:I18n.tr("Apply")
                onClicked:{ WallpaperSettings.apply(root.output,"desktop",root.localItem); WorkshopWallpapers.applied() }
            }
        }
        Caption {
            visible:!WorkshopWallpapers.direct && (root.remote || root.project.error==="Missing dependency") && !root.localItem
            text:I18n.tr("Subscribe in Steam. Once the download finishes, you can apply it here.")
            wrapMode:Text.WordWrap
            color:Theme.textSecondary
        }
        RowLayout {
            visible:root.remote || root.project.error==="Missing dependency"
            TahoeButton {
                highlighted:!WorkshopWallpapers.direct && !root.localItem
                text:I18n.tr("Open in Steam")
                onClicked:WorkshopWallpapers.openItem(root.itemId)
            }
            TahoeButton {text:I18n.tr("Refresh");enabled:!WorkshopWallpapers.busy;onClicked:WorkshopWallpapers.scan()}
        }
        RowLayout {
            visible:root.remote && WorkshopWallpapers.direct;enabled:!WorkshopWallpapers.busy
            TahoeButton {visible:!root.localItem;highlighted:true;text:I18n.tr("Subscribe & Apply");onClicked:WorkshopWallpapers.subscribe(root.project.id,root.output,true)}
            TahoeButton {visible:root.subscribed;text:I18n.tr("Unsubscribe");onClicked:WorkshopWallpapers.transact({action:"unsubscribe",id:root.project.id})}
        }
        TahoeButton {
            visible:WorkshopWallpapers.direct && root.project.error==="Missing dependency";enabled:!WorkshopWallpapers.busy
            text:I18n.tr("Install dependency");onClicked:WorkshopWallpapers.subscribe(root.project.dependency,root.output,false)
        }
        TahoeButton {visible:!!root.project.error && !!root.project.preview;text:I18n.tr("Use preview");onClicked:WallpaperSettings.apply(root.output,"desktop",{path:root.project.preview})}
        ColumnLayout {
            visible:!root.remote && !root.project.error;Layout.fillWidth:true;spacing:10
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
                    TahoeSlider {id:bar;Layout.preferredWidth:170;from:sliderRow.modelData[2];to:sliderRow.modelData[3];stepSize:sliderRow.modelData[5];value:root.settings[sliderRow.modelData[0]] ?? sliderRow.modelData[4];onMoved:root.save(sliderRow.modelData[0],value)}
                    Caption {Layout.maximumWidth:46;text:Number(bar.value.toFixed(2)).toString()}
                }
            }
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
            Caption {text:I18n.tr("Playlist")+" ("+root.playlist.length+")";font.weight:Font.DemiBold}
            RowLayout {
                TahoeButton {
                    text:root.listed ? I18n.tr("Remove"):I18n.tr("Add")
                    onClicked:{
                        const p=root.project
                        root.change("playlist",root.listed ? root.playlist.filter(v=>v.path!==p.path):root.playlist.concat([{id:p.id,path:p.path,name:p.name,renderer:p.renderer,assets:p.assets,base:p.base,dependency:p.dependency,preview:p.preview}]))
                    }
                }
                TahoeCombo {model:["1 min","5 min","15 min","60 min"];currentIndex:[60,300,900,3600].indexOf(WallpaperSettings.profile(root.output).duration || 900);onActivated:i=>root.change("duration",[60,300,900,3600][i])}
                TahoeField {Layout.preferredWidth:130;placeholderText:"08:00-18:00";text:WallpaperSettings.profile(root.output).schedule || "";validator:RegularExpressionValidator{regularExpression:/(([01]\d|2[0-3]):[0-5]\d-([01]\d|2[0-3]):[0-5]\d)?/} onEditingFinished:root.change("schedule",text)}
            }
            Repeater {
                model:root.playlist
                delegate:RowLayout {
                    id:entry
                    required property int index
                    required property var modelData
                    Caption {text:(entry.index+1)+". "+entry.modelData.name}
                    TahoeButton {text:"↑";enabled:entry.index>0;onClicked:{
                        const list=root.playlist.slice()
                        list.splice(entry.index-1,0,list.splice(entry.index,1)[0])
                        root.change("playlist",list)
                    }}
                    TahoeButton {text:I18n.tr("Remove");onClicked:root.change("playlist",root.playlist.filter(v=>v.path!==entry.modelData.path))}
                }
            }
            ConfigSwitch {text:I18n.tr("Random order");checked:WallpaperSettings.profile(root.output).randomize || false;onToggled:v=>root.change("randomize",v)}
            ConfigSwitch {text:I18n.tr("Change wallpaper");checked:WallpaperSettings.profile(root.output).cycling || false;onToggled:v=>root.change("cycling",v)}
            Repeater {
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
                    Component {id:range;RowLayout{Caption{text:prop.label+"  "+prop.val}TahoeSlider{Layout.preferredWidth:160;from:Number(prop.spec.min ?? 0);to:Number(prop.spec.max ?? 100);value:Number(prop.val);stepSize:Number(prop.spec.step || .1);onMoved:root.update(prop.modelData,Number(value.toFixed(3)))}}}
                    Component {id:combo;RowLayout{Caption{text:prop.label}TahoeCombo{model:(prop.spec.options || []).map(o=>String(o.label || o.value));currentIndex:(prop.spec.options || []).findIndex(o=>o.value===prop.val);onActivated:i=>root.update(prop.modelData,prop.spec.options[i].value)}}}
                    Component {id:field;RowLayout{Caption{text:prop.label}TahoeField{Layout.fillWidth:true;text:String(prop.val ?? "");onEditingFinished:root.update(prop.modelData,text)}}}
                }
            }
        }
    }
}

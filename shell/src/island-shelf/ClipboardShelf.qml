import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Quickshell.Widgets
import qs.services
Item {
 id:root
 property string query:''
 property string category:'all'
 property string selectedPath:''
 property string tagFilter:''
 property string tagPath:''
 property bool holdingTags:false
 onTagPathChanged:{if(holdingTags!==!!tagPath){holdingTags=!!tagPath;ShelfState.interaction(holdingTags)}}
 Component.onDestruction:if(holdingTags)ShelfState.interaction(false)
 readonly property var tags:Array.from(new Set(ShelfState.clips.reduce((all,x)=>all.concat(x.tags || []),[]))).sort()
 onTagsChanged:if(tagFilter && !tags.includes(tagFilter))tagFilter=''
 function kind(item){
  if(item.kind!=='text')return item.kind
  const text=String(item.text || '').trim()
  if(/^#[a-f0-9]{3}$/i.test(text))return 'color'
  if(/^(https?):\/\/\S+$/i.test(text))return 'link'
  if(/^(?:func|function|class|def|import|export|const|let|var|async|local|package|public)\s+\w+|^#include\s*[<"]|^\{\s*"[^"]+"\s*:|=>\s*\{|\b(?:print|console\.log)\s*\(/m.test(text))return 'code'
  return 'text'
 }
 function highlight(value){
  // StyledText receives only escaped text and the formatting tags below.
  return value.slice(0,600).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
   .replace(/\b(?:func|function|class|def|return|import|export|const|let|var|async|local|package|public|if|else|for|in|true|false|null)\b|\b\d+\b|"[^"\n]*"|'[^'\n]*'/g,
    part=>'<font color="'+(/^["']/.test(part) ? '#ffad86':/^\d/.test(part) ? '#94d6fc':'#d79bff')+'">'+part+'</font>')
   .replace(/\n/g,'<br>').replace(/  /g,'&nbsp;&nbsp;')
 }
 readonly property var entries:ShelfState.clips.filter(x=>(category==='all' || category==='favorite' && x.favorite || kind(x)===category) && (!tagFilter || (x.tags || []).includes(tagFilter)) && (!query || [x.text,kind(x),x.sourceApp,(x.tags || []).join(' ')].join(' ').toLowerCase().includes(query)))
 function editTags(entry){tagPath=entry.path;tagText.text=(entry.tags || []).join(', ');tagText.forceActiveFocus()}
 function saveTags(){ShelfState.send({action:'tagClip',path:tagPath,tags:tagText.text.split(',').map(x=>x.trim()).filter(x=>x)});tagPath=''}
 ColumnLayout{anchors.fill:parent;spacing:14
  RowLayout{Layout.fillWidth:true;spacing:10
   readonly property var filters:[{key:'all',label:I18n.tr('Clipboard'),icon:'clipboard'},{key:'favorite',label:I18n.tr('Favorites'),icon:'heart'},{key:'color',label:I18n.tr('Colors'),icon:'droplet'},{key:'link',label:I18n.tr('Links'),icon:'link'},{key:'image',label:I18n.tr('Images'),icon:'image'},{key:'code',label:I18n.tr('Code'),icon:'developer-code'}]
   id:toolbar
   ShelfChoice {
    visible:root.width<555;Layout.preferredWidth:Math.min(114,root.width*.32)
    model:toolbar.filters.map(item=>item.label)
    currentIndex:toolbar.filters.findIndex(item=>item.key===root.category)
    onActivated:index=>root.category=toolbar.filters[index].key
   }
   Repeater{model:toolbar.filters
    delegate:ShelfButton{required property var modelData;visible:root.width>=555;text:root.width>=1050 ? modelData.label:'';accessibleLabel:modelData.label;icon:'notch/'+modelData.icon+'.svg';flat:true;selected:root.category===modelData.key;onClicked:root.category=modelData.key}
   }
   Item{Layout.fillWidth:true}
   ShelfChoice{visible:root.tags.length>0;Layout.preferredWidth:Math.min(110,root.width*.22);model:[I18n.tr('All tags')].concat(root.tags);onActivated:root.tagFilter=currentIndex ? root.tags[currentIndex-1]:''}
   TextField{objectName:'clipboard-search';Layout.fillWidth:true;Layout.minimumWidth:0;Layout.maximumWidth:180;implicitHeight:30;leftPadding:12;rightPadding:12;placeholderText:I18n.tr('Search');placeholderTextColor:ShelfStyle.secondary;onTextChanged:root.query=text.toLowerCase();color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;selectByMouse:true;background:Rectangle{radius:15;color:ShelfStyle.surface;border.width:parent.activeFocus ? 1:0;border.color:'#66ffffff'}}
   ShelfButton{flat:true;icon:'notch/refresh-cw.svg';accessibleLabel:I18n.tr('Refresh clipboard');onClicked:ShelfState.send({action:'clipboard'})}
  }
  ListView{id:list;Layout.fillWidth:true;Layout.fillHeight:true;orientation:ListView.Horizontal;clip:true;spacing:12;model:root.entries;boundsBehavior:Flickable.StopAtBounds;reuseItems:true
   ScrollBar.horizontal:ShelfScrollBar{}
   delegate:ClippingRectangle{id:card;required property var modelData;width:220;height:list.height-12;radius:16;color:'#19191c';border.width:root.selectedPath===modelData.path ? 3:1;border.color:root.selectedPath===modelData.path ? 'white':ShelfStyle.outline
    readonly property string kind:root.kind(modelData)
    readonly property string value:String(modelData.text || '').trim()
    readonly property bool colorValue:kind==='color' && /^#(?:[a-fA-F0-9]{3}|[a-fA-F0-9]{6})$/.test(value)
    readonly property color swatch:colorValue ? value:'#19191c'
    readonly property string host:kind==='link' ? value.replace(/^https?:\/\//i,'').split(/[/?#]/)[0].split('@').pop():''
    readonly property string hint:colorValue ? 'RGB '+[swatch.r,swatch.g,swatch.b].map(v=>Math.round(v*255)).join(', '):
     kind==='link' ? value.replace(/^(https?:\/\/)[^/]*@/i,'$1'):kind==='image' ? I18n.tr('Click to copy'):I18n.tr('%1 characters').arg(value.length)
    ColumnLayout{z:1;anchors.fill:parent;spacing:0
     RowLayout{Layout.fillWidth:true;Layout.preferredHeight:30;Layout.leftMargin:12;Layout.rightMargin:8;spacing:6
      ShelfIcon{size:12;Layout.preferredWidth:12;Layout.preferredHeight:12;icon:({image:'image',code:'developer-code',link:'link',color:'droplet'})[card.kind] || 'type';color:ShelfStyle.secondary}
      ShelfIcon{visible:card.modelData.pinned;size:12;icon:'pin';color:ShelfStyle.secondary}
      ShelfIcon{visible:card.modelData.favorite;size:12;icon:'heart';color:ShelfStyle.secondary}
      Text{Layout.fillWidth:true;textFormat:Text.PlainText;text:card.modelData.sourceApp || (card.kind==='code' ? I18n.tr('Code'):card.kind==='image' ? I18n.tr('Image'):card.colorValue ? I18n.tr('Color'):card.kind==='link' ? I18n.tr('Link'):I18n.tr('Text'));font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;color:ShelfStyle.secondary;elide:Text.ElideRight}
      ShelfButton{flat:true;implicitWidth:24;implicitHeight:24;icon:'notch/more-horizontal.svg';accessibleLabel:I18n.tr('Clipboard options');onClicked:clipMenu.popup()}
     }
     Rectangle{Layout.fillWidth:true;Layout.fillHeight:true;color:card.colorValue ? String(card.modelData.text).trim():'transparent'
      Image{id:photo;anchors.fill:parent;anchors.margins:8;visible:card.modelData.kind==='image';source:visible ? card.modelData.image:'';sourceSize:Qt.size(440,360);fillMode:Image.PreserveAspectFit;asynchronous:true}
      Column {
       visible:card.kind==='link';width:parent.width-24;anchors.centerIn:parent;spacing:6
       ShelfIcon{anchors.horizontalCenter:parent.horizontalCenter;icon:'link';size:22;color:'#7abaff'}
       Text{width:parent.width;text:card.host;textFormat:Text.PlainText;horizontalAlignment:Text.AlignHCenter;elide:Text.ElideMiddle;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:14;font.weight:Font.DemiBold}
      }
      Text {
       anchors.fill:parent;anchors.margins:12;visible:card.kind!=='image' && card.kind!=='link'
       text:card.kind==='code' ? root.highlight(card.value):card.modelData.text || ''
       textFormat:card.kind==='code' ? Text.StyledText:Text.PlainText
       wrapMode:Text.Wrap;maximumLineCount:8;elide:Text.ElideRight
       font.family:card.kind==='code' ? 'monospace':ShelfStyle.textFamily
       font.pixelSize:card.colorValue ? 20:card.kind==='code' ? 11:ShelfStyle.body
       font.weight:card.colorValue ? Font.DemiBold:Font.Normal
       color:!card.colorValue ? ShelfStyle.primary:card.swatch.r*.299+card.swatch.g*.587+card.swatch.b*.114>.53 ? '#111114':'white'
       verticalAlignment:card.colorValue ? Text.AlignVCenter:Text.AlignTop
       horizontalAlignment:card.colorValue ? Text.AlignHCenter:Text.AlignLeft
      }
     }
     Text {
      Layout.fillWidth:true;Layout.margins:10;textFormat:Text.PlainText
      text:(card.modelData.tags || []).join(' · ') || card.hint
      font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;color:ShelfStyle.secondary
      elide:Text.ElideMiddle;horizontalAlignment:Text.AlignHCenter
     }
    }
    MouseArea{id:area;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor;acceptedButtons:Qt.LeftButton|Qt.RightButton;onClicked:e=>{root.selectedPath=card.modelData.path;if(e.button===Qt.RightButton)clipMenu.popup(area,e.x,e.y);else ShelfState.send({action:'copyClip',path:card.modelData.path})}}
    ShelfMenu{id:clipMenu;objectName:'clipboard-menu'
     ShelfMenuItem{text:card.modelData.pinned ? I18n.tr('Unpin'):I18n.tr('Pin');onTriggered:ShelfState.send({action:'pinClip',path:card.modelData.path})}
     ShelfMenuItem{symbol:'heart';text:card.modelData.favorite ? I18n.tr('Remove favorite'):I18n.tr('Favorite');onTriggered:ShelfState.send({action:'favoriteClip',path:card.modelData.path})}
     ShelfMenuItem{text:I18n.tr('Edit tags');onTriggered:root.editTags(card.modelData)}
     ShelfMenuItem{symbol:'notch/copy.svg';text:I18n.tr('Copy');onTriggered:ShelfState.send({action:'copyClip',path:card.modelData.path})}
     ShelfMenuItem{symbol:'notch/trash-2.svg';text:I18n.tr('Remove');onTriggered:ShelfState.send({action:'removeClip',path:card.modelData.path})}
    }
    activeFocusOnTab:true;Keys.onReturnPressed:ShelfState.send({action:'copyClip',path:card.modelData.path})
    Accessible.role:Accessible.Button;Accessible.name:I18n.tr('Copy %1').arg(card.modelData.kind==='image' ? I18n.tr('image'):String(card.modelData.text).slice(0,100))
   }
   Text{anchors.centerIn:parent;visible:list.count===0;text:root.query ? I18n.tr('No matching items'):I18n.tr('No clipboard items');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body}
  }
  RowLayout{visible:!!root.tagPath;Layout.fillWidth:true;spacing:8
   Text{font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;color:ShelfStyle.primary;text:I18n.tr('Tags')}
   TextField{id:tagText;objectName:'clipboard-tags';Layout.fillWidth:true;maximumLength:262;placeholderText:I18n.tr('Separate tags with commas');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;selectByMouse:true;onAccepted:root.saveTags();background:Rectangle{radius:12;color:ShelfStyle.surface;border.width:1;border.color:ShelfStyle.outline}}
   ShelfButton{flat:true;text:I18n.tr('Cancel');onClicked:root.tagPath=''}
   ShelfButton{text:I18n.tr('Save');onClicked:root.saveTags()}
  }
 }
 onVisibleChanged:if(visible)ShelfState.send({action:'clipboard'})
 Component.onCompleted:ShelfState.send({action:'clipboard'})
}

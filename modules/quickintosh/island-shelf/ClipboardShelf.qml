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
 readonly property var entries:ShelfState.clips.filter(x=>(category==='all' || category==='favorite' && x.favorite || x.kind===category) && (!tagFilter || (x.tags || []).includes(tagFilter)) && (!query || [x.text,x.kind,x.sourceApp,(x.tags || []).join(' ')].join(' ').toLowerCase().includes(query)))
 function editTags(entry){tagPath=entry.path;tagText.text=(entry.tags || []).join(', ');tagText.forceActiveFocus()}
 function saveTags(){ShelfState.send({action:'tagClip',path:tagPath,tags:tagText.text.split(',').map(x=>x.trim()).filter(x=>x)});tagPath=''}
 ColumnLayout{anchors.fill:parent;spacing:14
  RowLayout{Layout.fillWidth:true;spacing:10
   Repeater{model:[{key:'all',label:qsTr('Clipboard'),icon:'clipboard'},{key:'favorite',label:qsTr('Favorites'),icon:'heart'},{key:'color',label:qsTr('Colors'),icon:'droplet'},{key:'link',label:qsTr('Links'),icon:'link'},{key:'image',label:qsTr('Images'),icon:'image'}]
    delegate:ShelfButton{required property var modelData;text:modelData.label;icon:'notch/'+modelData.icon+'.svg';flat:true;selected:root.category===modelData.key;onClicked:root.category=modelData.key}
   }
   Item{Layout.fillWidth:true}
   ShelfChoice{visible:root.tags.length>0;Layout.preferredWidth:110;model:[qsTr('All tags')].concat(root.tags);onActivated:root.tagFilter=currentIndex ? root.tags[currentIndex-1]:''}
   TextField{objectName:'clipboard-search';Layout.preferredWidth:Math.min(180,root.width*.18);implicitHeight:30;leftPadding:12;rightPadding:12;placeholderText:qsTr('Search');placeholderTextColor:ShelfStyle.secondary;onTextChanged:root.query=text.toLowerCase();color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;selectByMouse:true;background:Rectangle{radius:15;color:ShelfStyle.surface;border.width:parent.activeFocus ? 1:0;border.color:'#66ffffff'}}
   ShelfButton{flat:true;icon:'notch/refresh-cw.svg';accessibleLabel:qsTr('Refresh clipboard');onClicked:ShelfState.send({action:'clipboard'})}
  }
  ListView{id:list;Layout.fillWidth:true;Layout.fillHeight:true;orientation:ListView.Horizontal;clip:true;spacing:12;model:root.entries;boundsBehavior:Flickable.StopAtBounds;reuseItems:true
   ScrollBar.horizontal:ShelfScrollBar{}
   delegate:ClippingRectangle{id:card;required property var modelData;width:220;height:list.height-12;radius:16;color:card.colorValue ? String(modelData.text).trim():'#141616';border.width:root.selectedPath===modelData.path ? 3:1;border.color:root.selectedPath===modelData.path ? 'white':ShelfStyle.outline
    readonly property bool colorValue:/^#[a-fA-F0-9]{6}$/.test(String(modelData.text).trim())
    ColumnLayout{z:1;anchors.fill:parent;spacing:0
     RowLayout{Layout.fillWidth:true;Layout.preferredHeight:30;Layout.leftMargin:12;Layout.rightMargin:8;spacing:6
      ShelfIcon{size:12;Layout.preferredWidth:12;Layout.preferredHeight:12;icon:card.modelData.kind==='image' ? 'notch/image.svg':'notch/type.svg';color:ShelfStyle.secondary}
      ShelfIcon{visible:card.modelData.pinned;size:12;icon:'pin';color:ShelfStyle.secondary}
      ShelfIcon{visible:card.modelData.favorite;size:12;icon:'heart';color:ShelfStyle.secondary}
      Text{Layout.fillWidth:true;text:card.modelData.sourceApp || (card.modelData.kind==='image' ? qsTr('Image'):card.colorValue ? qsTr('Color'):card.modelData.kind==='link' ? qsTr('Link'):qsTr('Text'));font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;color:ShelfStyle.secondary;elide:Text.ElideRight}
      ShelfButton{flat:true;implicitWidth:24;implicitHeight:24;icon:'notch/more-horizontal.svg';accessibleLabel:qsTr('Clipboard options');onClicked:clipMenu.popup()}
     }
     Rectangle{Layout.fillWidth:true;Layout.fillHeight:true;color:card.colorValue ? String(card.modelData.text).trim():'transparent'
      Image{anchors.fill:parent;anchors.margins:8;visible:card.modelData.kind==='image';source:visible ? card.modelData.image:'';sourceSize:Qt.size(440,360);fillMode:Image.PreserveAspectFit;asynchronous:true}
      Text{anchors.fill:parent;anchors.margins:14;visible:card.modelData.kind!=='image';text:card.modelData.text || '';textFormat:Text.PlainText;wrapMode:Text.Wrap;maximumLineCount:8;elide:Text.ElideRight;font.family:ShelfStyle.textFamily;font.pixelSize:card.colorValue ? 20:ShelfStyle.body;font.weight:card.colorValue ? Font.DemiBold:Font.Normal;color:card.colorValue ? '#111114':ShelfStyle.primary;verticalAlignment:card.colorValue ? Text.AlignVCenter:Text.AlignTop;horizontalAlignment:card.colorValue ? Text.AlignHCenter:Text.AlignLeft}
     }
     Text{Layout.fillWidth:true;Layout.margins:12;text:(card.modelData.tags || []).join(' · ') || (card.modelData.kind==='image' ? qsTr('Click to copy'):qsTr('%1 characters').arg(String(card.modelData.text).length));font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;color:ShelfStyle.secondary;elide:Text.ElideRight}
    }
    MouseArea{id:area;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor;acceptedButtons:Qt.LeftButton|Qt.RightButton;onClicked:e=>{root.selectedPath=card.modelData.path;if(e.button===Qt.RightButton)clipMenu.popup(area,e.x,e.y);else ShelfState.send({action:'copyClip',path:card.modelData.path})}}
    ShelfMenu{id:clipMenu;objectName:'clipboard-menu'
     ShelfMenuItem{text:card.modelData.pinned ? qsTr('Unpin'):qsTr('Pin');onTriggered:ShelfState.send({action:'pinClip',path:card.modelData.path})}
     ShelfMenuItem{symbol:'heart';text:card.modelData.favorite ? qsTr('Remove favorite'):qsTr('Favorite');onTriggered:ShelfState.send({action:'favoriteClip',path:card.modelData.path})}
     ShelfMenuItem{text:qsTr('Edit tags');onTriggered:root.editTags(card.modelData)}
     ShelfMenuItem{symbol:'notch/copy.svg';text:qsTr('Copy');onTriggered:ShelfState.send({action:'copyClip',path:card.modelData.path})}
     ShelfMenuItem{symbol:'notch/trash-2.svg';text:qsTr('Remove');onTriggered:ShelfState.send({action:'removeClip',path:card.modelData.path})}
    }
    activeFocusOnTab:true;Keys.onReturnPressed:ShelfState.send({action:'copyClip',path:card.modelData.path})
    Accessible.role:Accessible.Button;Accessible.name:qsTr('Copy %1').arg(card.modelData.kind==='image' ? qsTr('image'):String(card.modelData.text).slice(0,100))
   }
   Text{anchors.centerIn:parent;visible:list.count===0;text:root.query ? qsTr('No matching items'):qsTr('No clipboard items');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body}
  }
  RowLayout{visible:!!root.tagPath;Layout.fillWidth:true;spacing:8
   Text{font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;color:ShelfStyle.primary;text:qsTr('Tags')}
   TextField{id:tagText;objectName:'clipboard-tags';Layout.fillWidth:true;maximumLength:262;placeholderText:qsTr('Separate tags with commas');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;selectByMouse:true;onAccepted:root.saveTags();background:Rectangle{radius:12;color:ShelfStyle.surface;border.width:1;border.color:ShelfStyle.outline}}
   ShelfButton{flat:true;text:qsTr('Cancel');onClicked:root.tagPath=''}
   ShelfButton{text:qsTr('Save');onClicked:root.saveTags()}
  }
 }
 onVisibleChanged:if(visible)ShelfState.send({action:'clipboard'})
 Component.onCompleted:ShelfState.send({action:'clipboard'})
}

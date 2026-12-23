import QtQuick
import QtQuick.Window
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Quickshell
import qs.components.glass
import qs.components
import qs.services
BoxGlass{
 id:root
 objectName:"tahoe-notification-card"
 property var notification:null
 property bool showClose:true
 property bool isStack:false
 property bool managedReply:false
 property var stackItems:[]
 property bool expanded:false
 property bool dismissing:false
 property bool replying:false
 property double receivedAt:Date.now()
 property double clock:Date.now()
 signal stackDismissRequested()
 signal stackExpansionRequested()
 signal replyRequested(var notification)
 readonly property bool controlsVisible:hover.hovered || options.visible || root.replying
 readonly property string app:String(notification?.appName || '')
 readonly property string summary:SettingsPreferences.canPreview() ? String(notification?.summary || ''):I18n.tr('Notification')
 readonly property string body:SettingsPreferences.canPreview() ? String(notification?.body || '').replace(/<br\s*\/?\s*>/gi,'\n').replace(/<[^>]*>/g,''):''
 readonly property bool canReply:!SettingsPreferences.locked && SettingsPreferences.canPreview() && notification?.hasInlineReply===true
 readonly property var actions:SettingsPreferences.canPreview() ? Array.from(notification?.actions || []).filter(a=>a.identifier!=='default' && !(root.canReply && a.identifier==='inline-reply')):[]
 readonly property string timeLabel:{const minutes=Math.max(0,Math.floor((clock-receivedAt)/60000));return minutes===0 ? I18n.tr('Now'):minutes<60 ? minutes+' '+I18n.tr('min ago'):minutes<1440 ? Math.floor(minutes/60)+' '+I18n.tr('h ago'):I18n.date(new Date(receivedAt),'dd MMM')}
 readonly property bool canExpand:!root.isStack && (root.expanded || bodyText.truncated || titleMeasure.advanceWidth>Math.max(0,titleHeader.width-timeText.implicitWidth-(root.showClose ? 30:0)-6))
 TextMetrics{id:titleMeasure;font:titleText.font;text:titleText.text}
 property real departure:1
 property real arrival:0
 Component.onCompleted:entry.start()
 NumberAnimation{id:entry;target:root;property:"arrival";from:0;to:1;duration:ShellMotion.enter(.45);easing.type:Easing.OutCubic}
 readonly property real naturalHeight:Math.max(64,content.implicitHeight+24)
 implicitHeight:naturalHeight
 height:naturalHeight
 Layout.preferredHeight:height
 radius:23
 color:Theme.isLight && Theme.themed(root) ? '#30ffffff':'#28000000'
 light:Qt.rgba(1,1,1,.18)
 rimStrength:1.0
 opacity:departure*arrival
 transform:Translate{x:(1-root.departure)*30}
 enabled:!dismissing
 HoverHandler{id:hover}
 Timer{interval:30000;running:root.visible && !!root.Window.window?.visible;repeat:true;onRunningChanged:if(running)root.clock=Date.now();onTriggered:root.clock=Date.now()}
 onNotificationChanged:{receivedAt=NotifService.receivedTime(notification);clock=Date.now();replying=false;expanded=false;exit.stop();dismissing=false;departure=1}
 function closeExpanded(){replying=false;expanded=false}
 function dismissAnimated(){if(dismissing || !notification)return;dismissing=true;entry.stop();exit.start()}
 function defaultAction(){return NotifService.findDefaultAction(notification)}
 function visibleActions(){return actions}
 function beginReply(){expanded=true;replying=true;Qt.callLater(()=>replyInput.forceActiveFocus())}
 function openOptions(){options.popup()}
 function closeOptions(){options.close()}
 function sendReply(){const text=replyInput.text.trim();if(!text || !canReply)return;notification.sendInlineReply(text);replyInput.clear();replying=false;dismissAnimated()}
 NumberAnimation{id:exit;target:root;property:'departure';to:0;duration:ShellMotion.exit(.65);easing.type:Easing.InOutCubic;onFinished:{const n=root.notification;if(n)NotifService.dismissNotification(n)}}
 TapHandler{acceptedButtons:Qt.RightButton;onTapped:root.openOptions()}
 MouseArea{anchors.fill:parent;acceptedButtons:Qt.LeftButton;function padContext(){root.openOptions()}
onClicked: padActivate()
function padActivate() {if(root.isStack){root.stackExpansionRequested();return}NotifService.activateNotification(root.notification)}}
 ColumnLayout{
  id:content;anchors{left:parent.left;right:parent.right;verticalCenter:parent.verticalCenter;leftMargin:14;rightMargin:14}
spacing:8
  RowLayout{Layout.fillWidth:true;spacing:10
   Item{objectName:'notification-card-icon';Layout.minimumWidth:28;Layout.maximumWidth:28;Layout.preferredHeight:28;Layout.alignment:Qt.AlignVCenter
    NotifIcon{id:appIcon;anchors.fill:parent;icon:LayeredIcons.notificationIcon(root.notification);appName:root.app;size:28}
    Rectangle{anchors.fill:parent;radius:8;color:Theme.themed(root) ? Theme.fillControl:'#18ffffff';visible:!appIcon.resolvedSource;Text{anchors.centerIn:parent;text:root.app.charAt(0).toUpperCase();color:Theme.ink(root, false);font.pixelSize:15;font.weight:Font.DemiBold}}
   }
   ColumnLayout{objectName:'notification-card-text';Layout.fillWidth:true;Layout.minimumWidth:0;spacing:2
    Item{id:titleHeader;Layout.fillWidth:true;implicitHeight:Math.max(24,titleText.implicitHeight)
     Text{id:titleText;objectName:'notification-card-title';wrapMode:root.expanded ? Text.Wrap:Text.NoWrap;maximumLineCount:root.expanded ? 6:1;anchors{left:parent.left;right:cardTrailing.left;rightMargin:6;verticalCenter:parent.verticalCenter}
text:root.summary || root.app;font.family:'SF Pro Text';font.pixelSize:12;font.weight:Font.DemiBold;color:Theme.ink(root, false);elide:Text.ElideRight;textFormat:Text.PlainText}
     RowLayout{id:cardTrailing;anchors{right:parent.right;verticalCenter:parent.verticalCenter}
spacing:6
      Text{id:timeText;objectName:'notification-card-time';text:root.timeLabel;font.family:'SF Pro Text';font.pixelSize:10;color:Theme.ink(root, true);opacity:root.controlsVisible ? 1:0}
      ToolButton{objectName:'notification-details-control';visible:root.canExpand;opacity:root.controlsVisible ? 1:0;enabled:root.controlsVisible;Layout.minimumWidth:24;Layout.maximumWidth:24;Layout.minimumHeight:24;Layout.maximumHeight:24;padding:0;leftInset:0;rightInset:0;topInset:0;bottomInset:0;Accessible.name:I18n.tr('Show details');onClicked:{if(root.expanded)root.closeExpanded();else root.expanded=true}
    background:Rectangle{radius:10;color:parent.hovered ? '#30ffffff':'transparent'}
    contentItem:Item{CFVI{anchors.centerIn:parent;icon:Quickshell.shellPath('quicklook/icons/chevron-right.svg');size:12;color:Theme.ink(root, true);rotation:root.expanded ? -90:90}}
   }
      NotifControl{objectName:'notification-clear-control';visible:root.showClose;opacity:root.controlsVisible ? 1:0;enabled:root.controlsVisible;Layout.minimumWidth:24;Layout.maximumWidth:24;Layout.minimumHeight:24;Layout.maximumHeight:24;onClicked:root.isStack ? root.stackDismissRequested():root.dismissAnimated()}
     }
    }
    Text{id:bodyText;objectName:'notification-card-body';Layout.fillWidth:true;visible:!!root.body;text:root.body;font.family:'SF Pro Text';font.pixelSize:12;color:Theme.ink(root, false);wrapMode:Text.WordWrap;maximumLineCount:root.expanded ? 12:2;elide:Text.ElideRight;textFormat:Text.PlainText}
   }
  }
  Flow{objectName:'notification-actions';Layout.fillWidth:true;spacing:6;visible:!root.replying && root.controlsVisible && (root.actions.length>0 || root.canReply)
   TahoeButton{objectName:'notification-reply-control';visible:root.canReply;text:I18n.tr('Reply');onClicked:(root.isStack || root.managedReply) ? root.replyRequested(root.notification):root.beginReply()}
   Repeater{model:root.actions;delegate:TahoeButton{required property var modelData;text:modelData.text;onClicked:modelData.invoke()}}
  }
  ColumnLayout{Layout.fillWidth:true;visible:root.replying;spacing:6
   TextArea{id:replyInput;objectName:"notification-reply-input";Layout.fillWidth:true;Layout.preferredHeight:70;placeholderText:root.notification?.inlineReplyPlaceholder || I18n.tr('Reply');font.family:'SF Pro Text';font.pixelSize:12;color:Theme.ink(root, false);wrapMode:TextEdit.Wrap;selectByMouse:true;background:Rectangle{radius:12;color:Theme.isLight && Theme.themed(root) ? '#60ffffff':'#28000000';border.color:'#28ffffff'}
Keys.onEscapePressed:root.replying=false}
   RowLayout{Layout.alignment:Qt.AlignRight
    TahoeButton{text:I18n.tr('Cancel');onClicked:root.replying=false}
    TahoeButton{text:I18n.tr('Send');enabled:root.canReply && replyInput.text.trim().length>0;onClicked:root.sendReply()}
   }
  }

 }
 component Option:MenuItem{
  implicitHeight:30;leftPadding:12;rightPadding:12
  contentItem:Text{text:parent.text;font.family:'SF Pro Text';font.pixelSize:12;color:parent.highlighted ? 'white':Theme.ink(root, false);verticalAlignment:Text.AlignVCenter}
  background:Rectangle{radius:7;color:parent.highlighted ? '#0a84ff':'transparent'}
 }
 Menu{id:options;objectName:"notification-options-menu"
  enter:Transition{NumberAnimation{property:'opacity';from:0;to:1;duration:ShellMotion.effects(.6);easing.type:Easing.OutCubic}}
  exit:Transition{NumberAnimation{property:'opacity';from:1;to:0;duration:ShellMotion.effects(.5);easing.type:Easing.InCubic}}
  Option{text:I18n.tr('Mute for 1 hour');onTriggered:SettingsPreferences.rule(root.app,'mutedUntil',Date.now()+3600000)}
  Option{text:I18n.tr('Turn Off Notifications');onTriggered:SettingsPreferences.rule(root.app,'allowed',false)}
  MenuSeparator{}
  Option{text:I18n.tr('Notification Settings');onTriggered:SettingsLauncher.open('notifications')}
  background:Rectangle{radius:14;color:MenuBarMetrics.submenuFill;border.color:MenuBarMetrics.submenuBorder}
 }
}

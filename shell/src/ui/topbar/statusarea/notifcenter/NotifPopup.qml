import qs.startup as Startup
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Hyprland
import qs.services
import qs.components
import qs.components.glass
import qs.ui.topbar.statusarea.notifcenter
Scope{
 id:root
 property var notifServer:null
 property var inputRegions:[]
 property bool warmed:false
 property bool preparationHeld:false
 function syncPreparation(){
  if(preparationHeld===hasPopups)return
  preparationHeld=hasPopups
  GlassPrewarm.activePanels=Math.max(0,GlassPrewarm.activePanels+(preparationHeld ? 1:-1))
 }
 Component.onCompleted:syncPreparation()
 Component.onDestruction:if(preparationHeld)GlassPrewarm.activePanels=Math.max(0,GlassPrewarm.activePanels-1)
 property var displayScreen:Quickshell.screens[0]
 readonly property bool hasPopups:NotifService.popupModel.count>0
 onHasPopupsChanged:{syncPreparation();if(hasPopups){displayScreen=Quickshell.screens.find(s=>s.name===Hyprland.focusedMonitor?.name) || Quickshell.screens[0];warmed=true}}
 // 76: the shortest banner and its gap. The rest wait below the screen edge for the first ones to be dismissed.
 Binding{target:NotifService;property:'popupLimit';value:Math.max(32,Math.ceil((root.displayScreen?.height || 1080)/76))}
 readonly property int popupWidth:Math.min(378,(root.displayScreen?.width || 1920)-40)
 IpcHandler{target:'notificationBanners';function state():string{return JSON.stringify({count:NotifService.popupModel.count,regions:root.inputRegions.length,present:bannerLoader.item?.visible || false,banners:bannerLoader.item?.snapshot() || []})}}
 Loader{
  id:bannerLoader
  active:root.warmed || root.hasPopups
  sourceComponent:PanelWindow{
    Binding on visible { when: Startup.Gate.pending; value: false }

   visible:root.hasPopups;color:'transparent';exclusiveZone:-1
   function snapshot(){let result=[];for(let i=0;i<bannerRepeater.count;i++){const item=bannerRepeater.itemAt(i);if(item)result.push({progress:item.progress,leaving:item.leaving,input:item.inputActive,hovered:item.pointerInside,height:item.height})}return result}
   screen:root.displayScreen
   anchors{top:true;right:true}
   // A surface taller than the GPU's texture limit shows nothing at all.
   implicitWidth:root.popupWidth+40;implicitHeight:Math.max(1,Math.min(root.displayScreen?.height || 1080,column.implicitHeight+64))
   WlrLayershell.namespace:'quickintosh:notification-banners';WlrLayershell.layer:WlrLayer.Overlay;WlrLayershell.keyboardFocus:WlrKeyboardFocus.None
   mask:Region{regions:root.inputRegions}
   GlassBackdrop{id:bannerGlass;element:'notifpopup';gateEnabled:false}
   Column{
    id:column;anchors{top:parent.top;right:parent.right;topMargin:48;rightMargin:14}
spacing:10
    move:Transition{NumberAnimation{properties:'y';duration:ShellMotion.spatial(.48);easing.type:Easing.OutCubic}}
    Repeater{
     id:bannerRepeater
     model:NotifService.popupModel
     delegate:Item{
      id:wrap
      required property var notifObj
      required property int popupToken
      // Keep the native surface and capture target stable throughout departure.
      // Removing the delegate after the visual exit lets the column reflow once.
      width:root.popupWidth;height:card.height
      readonly property bool inputActive:!leaving && progress>.02 && !!notifObj
      readonly property bool pointerInside:hover.hovered
      // Region.item does not observe movement of the item's ancestors.
      // Bind surface coordinates explicitly so reflow cannot leave stale hit boxes.
      Region{id:cardInput;x:Math.round(column.x+wrap.x+(1-wrap.progress)*38);y:Math.round(column.y+wrap.y);width:wrap.inputActive ? wrap.width:0;height:wrap.inputActive ? wrap.height:0;radius:23}
      Component.onDestruction:root.inputRegions=root.inputRegions.filter(region=>region!==cardInput)
      property real progress:0
      property bool leaving:false
      property bool dismissAfter:false
      onNotifObjChanged:if(!notifObj)Qt.callLater(()=>NotifService.removePopup(null,true))
      readonly property string app:String(notifObj?.appName || '')
      readonly property string summary:SettingsPreferences.canPreview() ? String(notifObj?.summary || ''):I18n.tr('Notification')
      readonly property string body:SettingsPreferences.canPreview() ? String(notifObj?.body || '').replace(/<br\s*\/?\s*>/gi,'\n').replace(/<[^>]*>/g,''):''
      readonly property var actions:SettingsPreferences.canPreview() ? Array.from(notifObj?.actions || []).filter(action=>action.identifier!=='default'):[]
      function hide(dismiss){if(leaving)return;leaving=true;dismissAfter=!!dismiss;arrival.stop();departure.start()}
      function invoke(action){const notification=notifObj;hide(false);NotifService.activateNotification(notification,action)}
      Component.onCompleted:{root.inputRegions=root.inputRegions.concat([cardInput]);arrival.start()}
      NumberAnimation{id:arrival;target:wrap;property:'progress';from:0;to:1;duration:ShellMotion.enter(.56);easing.type:Easing.OutCubic}
      NumberAnimation{id:departure;target:wrap;property:'progress';to:0;duration:ShellMotion.exit(.65);easing.type:Easing.InOutCubic;onFinished:{const n=wrap.notifObj,dismiss=wrap.dismissAfter;NotifService.finishPopup(wrap.popupToken);if(dismiss)Qt.callLater(()=>{if(n?.tracked)n.dismiss()})}}
      Connections{target:NotifService;function onDismissGenChanged(){wrap.hide(false)}function onPopupRemovalRequested(notification){if(notification===wrap.notifObj)wrap.hide(false)}}
      HoverHandler{id:hover;parent:card;enabled:wrap.inputActive}
      Timer{interval:SettingsPreferences.notifications.duration;running:!wrap.leaving && !hover.hovered;onTriggered:wrap.hide(false)}
      Item{
       id:card;width:parent.width;height:content.implicitHeight+28;opacity:wrap.progress;transformOrigin:Item.TopRight
       transform:Translate{x:(1-wrap.progress)*38}
       BoxGlass{anchors.fill:parent;radius:23;visible:!bannerGlass.nativeOverride}
       Rectangle{anchors.fill:parent;radius:23;color:bannerGlass.nativeOverride ? (Theme.isLight ? '#14ffffff':'#10000000'):'transparent';border.width:1;border.color:Theme.isLight ? '#20000000':'#25ffffff'}
       MouseArea{anchors.fill:parent;cursorShape:Qt.PointingHandCursor;onClicked:wrap.invoke(null)}
       RowLayout{
        id:content;objectName:'notification-banner-content';anchors{left:parent.left;right:parent.right;top:parent.top;margins:14}
spacing:12
        Item{objectName:'notification-banner-icon';Layout.minimumWidth:38;Layout.maximumWidth:38;Layout.preferredHeight:38;Layout.alignment:Qt.AlignVCenter
         Rectangle{anchors.fill:parent;radius:10;color:Theme.fillControl;visible:!appIcon.resolvedSource;Text{anchors.centerIn:parent;text:wrap.app.charAt(0).toUpperCase() || '•';color:Theme.textPrimary;font.pixelSize:20;font.weight:Font.DemiBold}}
         NotifIcon{id:appIcon;anchors.fill:parent;icon:LayeredIcons.notificationIcon(wrap.notifObj);appName:wrap.app;size:38;visible:!!resolvedSource}
        }
        ColumnLayout{objectName:'notification-banner-text';Layout.fillWidth:true;Layout.minimumWidth:0;spacing:5
         Item{Layout.fillWidth:true;implicitHeight:24
          Text{anchors{left:parent.left;right:bannerTrailing.left;rightMargin:8;verticalCenter:parent.verticalCenter}
text:wrap.app;color:Theme.textSecondary;font.family:'SF Pro Text';font.pixelSize:11;font.weight:Font.DemiBold;elide:Text.ElideRight;textFormat:Text.PlainText}
          Row{id:bannerTrailing;anchors{right:parent.right;verticalCenter:parent.verticalCenter}
spacing:8
           Text{objectName:'notification-banner-time';anchors.verticalCenter:parent.verticalCenter;text:I18n.tr('Now');color:Theme.textSecondary;font.family:'SF Pro Text';font.pixelSize:10}
           NotifControl{objectName:'notification-banner-clear';width:24;height:24;opacity:hover.hovered ? 1:0;enabled:hover.hovered;Accessible.name:'Dismiss';onClicked:wrap.hide(true)}
          }
         }
         Text{visible:!!wrap.summary;Layout.fillWidth:true;text:wrap.summary;color:Theme.textPrimary;font.family:'SF Pro Text';font.pixelSize:13;font.weight:Font.DemiBold;wrapMode:Text.WordWrap;maximumLineCount:2;elide:Text.ElideRight;textFormat:Text.PlainText}
         Text{visible:!!wrap.body;Layout.fillWidth:true;text:wrap.body;color:Theme.textSecondary;font.family:'SF Pro Text';font.pixelSize:12;wrapMode:Text.WordWrap;maximumLineCount:3;elide:Text.ElideRight;textFormat:Text.PlainText}
         Flow{visible:wrap.actions.length>0;Layout.fillWidth:true;spacing:6
          Repeater{model:wrap.actions;delegate:TahoeButton{required property var modelData;text:modelData.text;onClicked:wrap.invoke(modelData)}}
         }
        }
       }
      }
     }
    }
   }
  }
 }
}

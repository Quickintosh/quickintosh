import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import qs.components
import qs.services
Rectangle {
 id:root
 property var categories:[]
 property string category:'all'
 property string query:''
 property string searchPlaceholder:'Search'
 property string hint:''
 property string emptyText:'Nothing Found'
 property bool empty:false
 property color accent:Theme.accent
 property var window:null
 property bool showThemes:false
 property string theme:'glass'
 signal themePicked(string theme)
 signal done()
 default property alias content:contentColumn.data
 readonly property bool glassEnabled:RenderingState.glassEnabled && !Theme.compositorBlur && !Theme.gameMode
 readonly property color surface:glassEnabled ? 'transparent' : Theme.isLight ? '#f3f3f6':'#28282b'
 objectName:'control-gallery-frame'
 radius:18;antialiasing:true;color:'transparent'
 GalleryMaterial{anchors.fill:parent;radius:18}
 RowLayout{
  anchors.fill:parent;spacing:0
  Rectangle{
   Layout.preferredWidth:Math.min(240,Math.max(182,root.width*0.30));Layout.fillHeight:true;Layout.margins:10
   radius:16;antialiasing:true;color:root.surface
   ColumnLayout{
    anchors.fill:parent;anchors.margins:12;spacing:10
    Item{Layout.fillWidth:true;implicitHeight:16
     MouseArea{objectName:'control-gallery-sidebar-drag';anchors.right:parent.right;width:parent.width;height:parent.height;cursorShape:pressed ? Qt.ClosedHandCursor:Qt.OpenHandCursor;onPressed:if(root.window)root.window.beginGalleryMove(this,mouse.x,mouse.y);onPositionChanged:if(pressed && root.window)root.window.moveGallery(this,mouse.x,mouse.y)}
    }
    GallerySearchField{
     objectName:'control-gallery-search';Layout.fillWidth:true;implicitHeight:32;leftPadding:30
     placeholderText:I18n.tr(root.searchPlaceholder);onTextChanged:root.query=text
     Keys.onEscapePressed:root.done()
     GalleryPngIcon{iconName:'search';size:16;x:9;anchors.verticalCenter:parent.verticalCenter;foreground:Theme.textSecondary}
    }
    Flickable{
     ScrollBar.vertical:GalleryScrollBar{objectName:"control-category-scroll"}
     Layout.fillWidth:true;Layout.fillHeight:true;contentWidth:width;contentHeight:categoryColumn.implicitHeight;clip:true;boundsBehavior:Flickable.StopAtBounds
     Column{
      id:categoryColumn;width:parent.width;spacing:1
      Repeater{
       model:root.categories
       delegate:Rectangle{
        id:entry;required property var modelData
        objectName:'control-category-'+modelData.key
        width:categoryColumn.width-13;height:46;radius:9;antialiasing:true
        color:root.category===modelData.key ? (Theme.isLight ? "#20000000":"#32ffffff"):entryArea.containsMouse ? Theme.isLight ? '#10000000':'#12ffffff':'transparent'
        RowLayout{anchors.fill:parent;anchors.leftMargin:8;anchors.rightMargin:8;spacing:9
         GalleryPngIcon{iconName:'category-'+entry.modelData.key;size:26;colored:true}
         Text{Layout.fillWidth:true;text:entry.modelData.title;color:Theme.textPrimary;font.family:'SF Pro Text';font.pixelSize:13;elide:Text.ElideRight}
        }
        MouseArea{id:entryArea;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor;onClicked:root.category=entry.modelData.key}
       }
      }
     }
    }
   }
  }
  Rectangle{Layout.fillHeight:true;Layout.topMargin:18;Layout.bottomMargin:18;implicitWidth:1;color:Theme.isLight ? "#20000000":"#30ffffff"}
  ColumnLayout{
   Layout.fillWidth:true;Layout.fillHeight:true;spacing:0
   ScrollView{
    id:contentScroll;objectName:'control-gallery-scroll';Layout.fillWidth:true;Layout.fillHeight:true;Layout.margins:12;Layout.topMargin:32;clip:true
    contentWidth:availableWidth;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
    ScrollBar.vertical:GalleryScrollBar{objectName:'control-gallery-scrollbar';thumbObjectName:'control-gallery-scroll-thumb';parent:contentScroll;anchors.right:parent.right;anchors.top:parent.top;anchors.bottom:parent.bottom}
    ColumnLayout{
     id:contentColumn;width:contentScroll.availableWidth-4;spacing:20
     Text{Layout.fillWidth:true;visible:root.empty;text:I18n.tr(root.emptyText);horizontalAlignment:Text.AlignHCenter;color:Theme.textSecondary;font.family:'SF Pro Text';font.pixelSize:14;wrapMode:Text.WordWrap}
    }
   }
   RowLayout{
    Layout.fillWidth:true;Layout.minimumHeight:64;Layout.leftMargin:18;Layout.rightMargin:18;spacing:12
    Text{Layout.fillWidth:true;text:root.hint;color:Theme.textSecondary;font.family:'SF Pro Text';font.pixelSize:12;wrapMode:Text.WordWrap
     MouseArea{objectName:'control-gallery-footer-drag';anchors.fill:parent;cursorShape:pressed ? Qt.ClosedHandCursor:Qt.OpenHandCursor;onPressed:if(root.window)root.window.beginGalleryMove(this,mouse.x,mouse.y);onPositionChanged:if(pressed && root.window)root.window.moveGallery(this,mouse.x,mouse.y)}
    }
    TahoeCombo{visible:root.showThemes;model:[I18n.tr('Glass'),I18n.tr('Light'),I18n.tr('Dark')];currentIndex:['glass','light','dark'].indexOf(root.theme);onActivated:index=>root.themePicked(['glass','light','dark'][index])}
    TahoeButton{objectName:'control-gallery-done';highlighted:true;text:I18n.tr('Done');onClicked:root.done()}
   }
  }
 }
 MouseArea{
  objectName:'control-gallery-header-drag'
  anchors.top:parent.top;anchors.left:parent.left;anchors.right:parent.right
  anchors.leftMargin:240;height:28
  cursorShape:pressed ? Qt.ClosedHandCursor:Qt.OpenHandCursor
  onPressed:if(root.window)root.window.beginGalleryMove(this,mouse.x,mouse.y);onPositionChanged:if(pressed && root.window)root.window.moveGallery(this,mouse.x,mouse.y)
 }
}

import qs.startup as Startup
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Wayland
import qs.services
import qs.rosa.services
import qs.components.glass
PanelWindow{
    Binding on visible { when: Startup.Gate.pending; value: false }

 id:win
 visible:ShelfState.selectionOpen && !IslandBus.locked
 screen:Quickshell.screens.find(s=>ShelfState.selectionPosition.x>=s.x && ShelfState.selectionPosition.x<s.x+s.width && ShelfState.selectionPosition.y>=s.y && ShelfState.selectionPosition.y<s.y+s.height) || Quickshell.screens[0]
 property bool translating:false
 onVisibleChanged:if(!visible)translating=false
 Connections{target:ShelfState;function onSelectionTextChanged(){win.translating=false}}
 implicitWidth:Math.min(screen.width-8,translating ? 406:320);implicitHeight:translating ? 238:44;color:'transparent';exclusionMode:ExclusionMode.Ignore
 anchors{left:true;top:true}
 margins.left:Math.round(Math.max(4,Math.min(screen.width-width-4,ShelfState.selectionPosition.x-screen.x+8)))
 margins.top:Math.round(Math.max(4,Math.min(screen.height-height-4,ShelfState.selectionPosition.y-screen.y+16)))
 WlrLayershell.namespace:'quickintosh-selection-actions';WlrLayershell.layer:WlrLayer.Overlay;WlrLayershell.keyboardFocus:WlrKeyboardFocus.None
 mask:Region{item:body;radius:22}
 Item{id:body;anchors.fill:parent
  LiquidGlassBackdrop{id:backdrop;element:'menus';ready:win.visible && MenuBarMetrics.blurMenus;instantReveal:true;wallpaperPath:GlassWallpaper.path;screenSize:Qt.size(win.screen.width,win.screen.height);monitorName:win.screen.name;windowPosition:Qt.point(win.margins.left,win.margins.top);captureWindows:ShellConfig.options.glass.captureWindows;captureInterval:ShellConfig.options.glass.captureIntervalMs;blurRadius:26}
  PrismSurface{anchors.fill:parent;backdrop:backdrop.ready ? backdrop:null;cornerRadius:22;autoDarken:false;materialOpacity:1;centerOpacity:1}
  Rectangle{anchors.fill:parent;radius:22;color:MenuBarMetrics.darkPopupFill;border.width:1;border.color:'#35ffffff'}
  Loader{
   id:card;active:win.translating;anchors.fill:parent;anchors.margins:12
   sourceComponent:Component{TranslateShelf{compact:true;initialText:ShelfState.selectionText;onDismissed:ShelfState.clearSelection()}}
  }
  RowLayout{visible:!win.translating;anchors.fill:parent;anchors.margins:5;spacing:4
   ShelfButton{Layout.fillWidth:true;implicitHeight:34;flat:true;icon:'notch/copy.svg';text:I18n.tr('Copy');onClicked:{ShelfState.send({action:'copyText',text:ShelfState.selectionText});ShelfState.clearSelection()}}
   ShelfButton{Layout.fillWidth:true;implicitHeight:34;flat:true;text:I18n.tr('Translate');onClicked:win.translating=true}
   ShelfButton{Layout.fillWidth:true;implicitHeight:34;flat:true;icon:'notch/search.svg';text:I18n.tr('Search');onClicked:{Quickshell.execDetached(['xdg-open','https://duckduckgo.com/?q='+encodeURIComponent(ShelfState.selectionText)]);ShelfState.clearSelection()}}
  }
  HoverHandler{onHoveredChanged:ShelfState.selectionHovered=hovered}
 }
 Timer{interval:win.translating ? 30000:8000;running:win.visible && !ShelfState.selectionHovered && !card.item?.busy;onTriggered:ShelfState.clearSelection()}
}

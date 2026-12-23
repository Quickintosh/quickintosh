//@ pragma AppId org.quickintosh.Settings
pragma ComponentBehavior: Bound
import qs as PadUI
import qs.services as PadServices
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Window
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.components
import qs.components.glass
import qs.services
import qs.settingsapp
FloatingWindow{
 id:window

property bool padSidebar:true
    Binding {target:Controllers;property:"settingsFocused";value:window.visible && !!window.contentItem.Window.window?.active}
    Connections {
        target:Controllers
        function onSystemAction(code) {
            if(!Controllers.settingsFocused || Controllers.locked)return
            if(code===112){window.navigate("controllers");return}
            const command=({5:"gamingOverlay",104:"gaming",105:"controlCenter",106:"spotlight",107:"notifications",109:"padMenu",111:"padMenu"})[code]
            if(command) SettingsState.open(["quickintosh","ipc","call","rice",command])
            else if(code===113) window.visible=false
        }
    }
    PadUI.ControllerScope {
        id:settingsPad
        area:"settings"
        active:Controllers.settingsFocused && (window.route!=="controllers" || window.padSidebar || !Controllers.pad)
        scope:loader
        autoSelect:!window.padSidebar
        onDismissed:window.enterSidebar()
        onTypingFinished: if(window.padSidebar) sidebar.forceActiveFocus()
        handler: code=>{
            if(code===3) {window.enterSidebar();settingsPad.edit(search);return true}
            if(code===9) {window.enterSidebar();return true}
            if(!window.padSidebar) return false
            sidebar.forceActiveFocus()
            if(code===11)sidebar.decrementCurrentIndex()
            else if(code===12)sidebar.incrementCurrentIndex()
            else if(code===101 || code===102)sidebar.currentIndex=Math.max(0,Math.min(sidebar.count-1,sidebar.currentIndex+(code===101?-6:6)))
            else if(code===0 || code===14 || code===10) {
                if(!sidebar.currentItem) return true
                sidebar.activateCurrent()
                window.padSidebar=false
                Qt.callLater(settingsPad.restore)
            } else if(code===1) {
                if(window.query) { search.clear();window.query="";window.revealCurrentPage() }
                else if(window.canBack) window.back()
                else window.visible=false
            }
            return true
        }
    }
    property string pendingController:""
    function resolveControllerRoute(id) {
        const route=String(id || "")
        pendingController=/^controllers:[0-9]+:[a-z]+$/.test(route) ? route : ""
        if(pendingController && window.route==="controllers") Qt.callLater(openControllerTarget)
        return pendingController ? "controllers" : id
    }
    function openControllerTarget() {
        if(!pendingController || window.route!=="controllers" || !loader.item?.select)return
        const parts=pendingController.split(":")
        const device=Controllers.devices.find(p=>p.id===Number(parts[1]))
        if(!device)return
        pendingController=""
        window.padSidebar=false
        const item=loader.item
        item.trail=[]
        item.section="overview"
        item.select(device.id)
        if(parts[2]==="setup" || item.capabilities.some(row=>row.key===parts[2]))item.open(parts[2])
    }
    Connections {
        target:Controllers
        function onDevicesChanged(){if(window.pendingController)Qt.callLater(window.openControllerTarget)}
    }
    function enterSidebar() {
        padSidebar=true
        settingsPad.navigator.engaged=false
        sidebar.forceActiveFocus()
    }
    Connections {
        target:loader
        function onLoaded() {
            if(window.route==="controllers") {window.padSidebar=false;Qt.callLater(window.openControllerTarget)}
            else if(settingsPad.owner) Qt.callLater(settingsPad.restore)
        }
    }
    Binding {
        target:Controllers; property:"inspecting"
        value:window.route==="controllers" && !window.padSidebar && (Controllers.devices.length>0 || loader.item?.section==="advanced")
    }
    Binding {target:Controllers;property:"typing";value:window.route==="controllers" && !!loader.item?.typing}
    Connections {
        target:window.route==="controllers" ? loader.item:null
        ignoreUnknownSignals:true
        function onSidebarRequested() {window.enterSidebar()}
    }
 Binding { target: Theme; property: "sendingGlass"; value: true }
 Socket {
  id: glassStream
  path: Theme.glassSocket
  property string pending: ""
  function sendLatest() {
   if (!connected || !pending) return
   write(pending)
   flush()
   pending = ""
  }
  onConnectedChanged: if (connected) sendLatest()
  onError: pending = ""
 }
 Connections {
  target: Theme
  function onGlassEdited(element, key, value) {
   glassStream.pending = JSON.stringify([element, key, value]) + "\n"
   if (glassStream.connected) glassStream.sendLatest()
   else glassStream.connected = true
  }
 }

 property var renderPolicy:RenderingState
 visible:true
 // Stay warm for the next opening, unless an update replaced this version while
 // the window was open: the new shell starts its own and cannot reach this one.
 onVisibleChanged:if(visible)closed.stop();else closed.restart()
 Timer{id:closed;interval:5000;onTriggered:Quickshell.execDetached(['rice-shell','settings-closed'])}
 title:I18n.tr('Settings')
 readonly property real screenWidth:Math.max(320,(screen?.width || 800)-40)
 readonly property real screenHeight:Math.max(240,(screen?.height || 720)-40)
 implicitWidth:Math.min(screenWidth,Math.round(715*Math.max(1,SettingsPreferences.accessibility.textScale)))
 implicitHeight:Math.min(screenHeight,Math.round(750*SettingsPreferences.accessibility.textScale))
 minimumSize:Qt.size(Math.min(640*Math.max(1,SettingsPreferences.accessibility.textScale),screenWidth),Math.min(420,screenHeight))
 color:'transparent'
 property string route:'general'
 property string query:''
 property var history:['general']
 property int historyIndex:0
 property bool initialized:false
 readonly property bool nativeGlass: nativeGlassAvailable && !Theme.plainSurfaces &&
     !SettingsPreferences.accessibility.reduceTransparency
 property bool nativeGlassAvailable: false
 Process {
  running: true
  command: ['hyprctl','-j','hyprglass','status']
  stdout: StdioCollector {
   onStreamFinished: {
    try { window.nativeGlassAvailable=JSON.parse(text).versionCheck==='match' }
    catch (_) { window.nativeGlassAvailable=false }
   }
  }
 }
 readonly property var page:SettingsCatalog.page(route)
 readonly property var wallpaperPage:route==='wallpaper' && loader.status===Loader.Ready ? loader.item:null
 readonly property bool canBack:route==='controllers' && !!loader.item?.canGoBack || !!wallpaperPage?.canGoBack || historyIndex>0
 readonly property bool canForward:!!wallpaperPage?.canGoForward || historyIndex<history.length-1
 function navigate(id,record){
  destination.stop()
  highlight.visible=false
  const next=SettingsCatalog.resolve(resolveControllerRoute(id))
  search.clear()
  query=''
  if(route!==next){
   if(record!==false){
    const stack=history.slice(0,historyIndex+1)
    stack.push(next)
    history=stack
    historyIndex=stack.length-1
   }
   SettingsState.beginPage()
   route=next
   SettingsPreferences.lastPage=next
  }
  Qt.callLater(revealCurrentPage)
 }
 function revealCurrentPage(){
  if(query)return
  const index=SettingsCatalog.sidebar.findIndex(p=>p.id===SettingsCatalog.parentPage(route))
  if(index>=0){sidebar.currentIndex=index;sidebar.positionViewAtIndex(index,ListView.Contain)}
 }
 function jump(index){
  if(index<0 || index>=history.length)return
  historyIndex=index
  navigate(history[index],false)
 }
 function choose(result){
  const term=String(result.term || "")
  navigate(result.id)
  if(term){
   destination.term=term
   destination.attempts=0
   destination.restart()
  }
 }
 Timer{
  id:destination
  interval:80
  property string term:''
  property int attempts:0
  function locate(item){
   if(!item || !item.visible)return null
   if(item.label===term || item.label===I18n.tr(term) || item.text===I18n.tr(term))return item
   for(const child of item.children){
    const match=locate(child)
    if(match)return match
   }
   return null
  }
  onTriggered:{
   const target=locate(loader.item)
   if(!target){if(++attempts<6)restart();return}
   for(let view=target.parent;view;view=view.parent){
    if(view.contentItem && view.contentY!==undefined && view.contentHeight>view.height){
     const y=target.mapToItem(view.contentItem,0,0).y
     view.contentY=Math.max(view.originY,Math.min(view.originY+view.contentHeight-view.height,y-42))
     break
    }
   }
   const bounds=target.mapToItem(loader,Qt.rect(0,0,target.width,target.height))
   highlight.x=bounds.x-3
   highlight.y=bounds.y-3
   highlight.width=bounds.width+6
   highlight.height=bounds.height+6
   highlight.visible=true
   fadeHighlight.restart()
   target.forceActiveFocus(Qt.ShortcutFocusReason)
  }
 }
 function back(){if(route==='controllers' && loader.item?.canGoBack){loader.item.back();return}if(wallpaperPage?.canGoBack){wallpaperPage.back();return}if(canBack){historyIndex--;navigate(history[historyIndex],false)}}
 function forward(){if(wallpaperPage?.canGoForward){wallpaperPage.forward();return}if(canForward){historyIndex++;navigate(history[historyIndex],false)}}
 function initialize(){if(initialized || !SettingsPreferences.ready || !SettingsCatalog.pages.length)return;initialized=true;const wanted=Quickshell.env('QUICKINTOSH_PAGE') || SettingsPreferences.lastPage;route=SettingsCatalog.resolve(resolveControllerRoute(wanted));history=route==='hotspot'?['wifi',route]:[route];historyIndex=history.length-1;Qt.callLater(revealCurrentPage)}
 Component.onCompleted:{Controllers.settingsClient=true;Controllers.locked=false;Controllers.enabled=true;Quickshell.watchFiles=false;Theme.applyToCompositor=false;initialize()}
 Connections{target:SettingsPreferences;function onReadyChanged(){window.initialize()}}
 Connections{target:SettingsCatalog;function onPagesChanged(){window.initialize()}}
 IpcHandler{
  target:'settingsWindow'
  function menu(action:string):void{if(action==='back')window.back();else if(action==='forward')window.forward();else if(action==='search')search.forceActiveFocus();else if(action==='close')window.visible=false;else if(action==='minimize')settingsWindowControls.minimize();else if(action==='about')window.navigate('about')}
  function open(page:string):void{if(page)window.navigate(page);if(settingsWindowControls.restore())return;window.visible=false;Qt.callLater(()=>{window.visible=true;Qt.callLater(()=>settingsWindowControls.focusWindow())})}
  function navigate(page:string):void{window.navigate(page)}
  function state():string{return JSON.stringify({page:window.route,title:window.page?.title,history:window.history,position:window.historyIndex,search:window.query,loaded:loader.status===Loader.Ready,error:SettingsState.error,loadError:loader.status===Loader.Error,glassReady:window.nativeGlass,owner:SettingsState.ownerPid,pages:SettingsCatalog.pages.map(p=>p.id)})}
 }
 Shortcut{sequence:'F11';autoRepeat:false;onActivated:settingsWindowControls.toggleMaximize()}
 // Sample just the scrolled-out strip. Navigation and search stay sharp,
 // and neither content coordinates nor the target of wheel events change.
 component ScrollGlass: Item {
  id:glass
  required property var view
  readonly property real offset:view ? view.contentY-view.originY:0
  property real fadeStart:.12
  readonly property alias texture:strip
  visible:offset>0 && width>0 && height>0 && GraphicsInfo.api!==GraphicsInfo.Software &&
          !SettingsPreferences.accessibility.reduceTransparency && !SettingsPreferences.accessibility.increaseContrast
  ShaderEffectSource{
   id:strip
   anchors.fill:parent
   visible:false
   sourceItem:glass.visible ? glass.view.contentItem:null
   sourceRect:Qt.rect(glass.view?.contentX ?? 0,(glass.view?.contentY ?? 0)-height,width,height)
   // Match the viewport at the seam, including the Settings text scale.
   readonly property real density:Screen.devicePixelRatio*SettingsPreferences.accessibility.textScale
   textureSize:Qt.size(Math.max(1,Math.round(width*density)),Math.max(1,Math.round(height*density)))
   smooth:true
  }
  ShaderEffect{
   anchors.fill:parent
   property var source:strip
   property vector2d stripSize:Qt.vector2d(width,height)
   property vector4d region:Qt.vector4d(0,0,width,height)
   property real fadeStart:glass.fadeStart
   property real lens:0
   property real rimLight:0
   vertexShader:Quickshell.shellDir+'/assets/shaders/grxframe.vert.qsb'
   fragmentShader:Quickshell.shellDir+'/assets/shaders/settings-glass.frag.qsb'
  }
 }
 component HeaderDragArea: Item {
  anchors.fill:parent
  TapHandler{onDoubleTapped:settingsWindowControls.toggleMaximize()}
  DragHandler{target:null;onActiveChanged:if(active)window.startSystemMove()}
 }
 Shortcut{sequence:'Ctrl+F';onActivated:search.forceActiveFocus()}
 Shortcut{sequence:'Alt+Left';onActivated:window.back()}
 Shortcut{sequence:'Alt+Right';onActivated:window.forward()}
 Shortcut{sequence:'Escape';enabled:!!window.query;onActivated:{search.text='';window.query=''}}

 Rectangle{
  width:window.width/scale;height:window.height/scale;scale:SettingsPreferences.accessibility.textScale;transformOrigin:Item.TopLeft;radius:18/scale;color:'transparent';clip:true
  readonly property color surface:Theme.isLight ? '#fafafa':'#1c1c1e'
  // Blend the sidebar and window once. Two independently antialiased
  // edges would let the desktop through even at fully opaque tint.
  readonly property bool glassFrame:window.nativeGlass && GraphicsInfo.api!==GraphicsInfo.Software
  Rectangle {
   anchors.fill:parent;radius:parent.radius;color:parent.surface
   visible:!frameShader.visible
  }
  ShaderEffect {
   id:frameShader
   anchors.fill:parent
   visible:parent.glassFrame && status!==ShaderEffect.Error
   property vector2d frameSize:Qt.vector2d(width,height)
   property vector4d sidebarRect:Qt.vector4d(sidebarFrame.x,sidebarFrame.y,sidebarFrame.width,sidebarFrame.height)
   property real outerRadius:parent.radius
   property real innerRadius:sidebarFrame.radius
   property real pixelSize:1/(Screen.devicePixelRatio*SettingsPreferences.accessibility.textScale)
   property color surface:parent.surface
   property color material:sidebarFrame.material
   property real light:Theme.isLight ? 1 : 0
   vertexShader:Quickshell.shellDir+'/assets/shaders/grxframe.vert.qsb'
   fragmentShader:Quickshell.shellDir+'/assets/shaders/settings-frame.frag.qsb'
  }
  RowLayout{
   id:frameRow
   anchors.fill:parent;spacing:0
   Rectangle{
    id:sidebarFrame;objectName:"settings-sidebar-frame"
    radius:Math.max(0,18/SettingsPreferences.accessibility.textScale-5);Layout.margins:5
    Layout.preferredWidth:6+Math.round(Math.max(166,Math.min(220,window.width/SettingsPreferences.accessibility.textScale*.29)))
    Layout.fillHeight:true
    // Preserve the native blur below the frame. Tint the background only,
    // so text and icons remain fully opaque even at the clearest setting.
    readonly property real density:Math.max(0,Math.min(1,Theme.glassValue('*','tintAlpha')/.9))
    // Both themes transmit the same amount of the native backdrop.
    readonly property real baseOpacity:SettingsPreferences.accessibility.increaseContrast ? .86:.44
    readonly property real clarity:Theme.isLight ? Math.max(0,(.75-tint)/.31) : 0
    readonly property real tint:frameShader.visible ? baseOpacity+(1-baseOpacity)*density:1
    // Approach the solid sidebar colour as the glass becomes opaque.
    readonly property color material:Theme.isLight
     ? Qt.rgba(.98-.066*density,.982-.068*density,.995-.066*density,tint)
     : Qt.rgba(.133,.137,.149,tint)
    color:frameShader.visible ? 'transparent' : (Theme.isLight ? '#e9e9ed' : '#222326')
    border.width:SettingsPreferences.accessibility.increaseContrast ? 2:0
    border.color:Theme.textSecondary
    ScrollGlass{
     id:sidebarGlass
     view:sidebar;x:sidebar.x+sidebar.parent.x;y:sidebar.y+sidebar.parent.y-height
     width:sidebar.width;height:32
     // Spread the fade over 23 px of the shorter strip below the search text.
     fadeStart:.28
    }
    ColumnLayout{
     anchors.fill:parent;anchors.margins:10;anchors.rightMargin:5;spacing:6
     Item{
      Layout.fillWidth:true;Layout.preferredHeight:33
      HeaderDragArea{}
      WindowControls{id:settingsWindowControls;window:window;buttonSize:12;anchors.left:parent.left;anchors.leftMargin:6;anchors.verticalCenter:parent.verticalCenter;onCloseRequested:window.visible=false}
     }
     TahoeField{
      id:search
      Layout.fillWidth:true
      implicitHeight:26
      leftPadding:28
      rightPadding:clearButton.visible ? 30:11
      placeholderText:I18n.tr('Search')
      placeholderTextColor:Qt.tint(Theme.textSecondary,Qt.rgba(0,0,0,.76*sidebarFrame.clarity))
      Accessible.name:placeholderText
      onTextChanged:{
       window.query=text.trim()
       if(!window.query)Qt.callLater(window.revealCurrentPage)
      }
      onAccepted:sidebar.activateCurrent()
      Keys.onDownPressed:sidebar.incrementCurrentIndex()
      Keys.onUpPressed:sidebar.decrementCurrentIndex()
      background:Rectangle{
       radius:8
       readonly property real fieldLight:sidebarFrame.clarity
       color:Theme.isLight ? Qt.rgba(fieldLight,fieldLight,fieldLight,.08+.20*fieldLight) : '#18ffffff'
       border.width:search.activeFocus ? 2:0
       border.color:Theme.accent
       GalleryPngIcon{
        x:9;anchors.verticalCenter:parent.verticalCenter
        iconName:"search";size:14;foreground:search.placeholderTextColor
       }
      }
      ToolButton{
       id:clearButton;objectName:'clear-settings-search'
       visible:search.length>0
       width:26;height:26;padding:6
       leftInset:3;rightInset:3;topInset:3;bottomInset:3
       anchors.right:parent.right;anchors.rightMargin:2;anchors.verticalCenter:parent.verticalCenter
       Accessible.name:I18n.tr('Clear')
       onClicked:{search.clear();search.forceActiveFocus()}
       background:Rectangle{
        radius:width/2;color:clearButton.down ? Theme.fillControl : clearButton.hovered ? Theme.fillHover:'transparent'
        border.width:clearButton.visualFocus ? 2:0;border.color:Theme.accent
       }
       contentItem:GalleryPngIcon{iconName:'cancel';size:14;foreground:Theme.textSecondary}
      }
     }
     SettingsSidebar{
      id:sidebar
      clarity:sidebarFrame.clarity
      displayMarginBeginning:sidebarGlass.height
      Layout.fillWidth:true;Layout.fillHeight:true
      route:window.route
      query:window.query
      onChosen:result=>window.choose(result)
     }
    }
   }
   Rectangle{
    Layout.fillWidth:true;Layout.fillHeight:true
    color:'transparent';radius:0
    ColumnLayout{
     anchors.fill:parent;spacing:0
     Item{
      Layout.fillWidth:true;Layout.preferredHeight:52
      ScrollGlass{
       id:pageGlass
       // A wheel or a scrollbar drag can change contentY without setting moving.
       readonly property bool scrolling:visible && !!view && (view.moving || settling.running)
       onOffsetChanged:if(offset>0)settling.restart();else settling.stop()
       Timer{id:settling;interval:180}
       readonly property var pageView:loader.item?.contentItem
       view:!SettingsState.error && pageView instanceof Flickable ? pageView:null
       anchors.fill:parent
      }
      HeaderDragArea{}
      RowLayout{anchors.fill:parent;anchors.leftMargin:12;anchors.rightMargin:22;spacing:16
       SettingsNavigation{
        objectName:'settings-history'
        Layout.preferredWidth:implicitWidth;Layout.preferredHeight:implicitHeight
        scrolling:pageGlass.scrolling
        backdrop:pageGlass.texture
        canBack:window.canBack;canForward:window.canForward
        history:window.history;position:window.historyIndex
        onJump:index=>window.jump(index)
        onBack:window.back();onForward:window.forward()
       }
       Text{Layout.fillWidth:true;text:window.wallpaperPage?.sectionTitle || (window.route==='controllers' ? loader.item?.heading : '') || window.page?.title || I18n.tr('Settings');font.family:'SF Pro Text';font.pixelSize:16;font.weight:Font.DemiBold;color:Theme.textPrimary;elide:Text.ElideRight}
      }
     }
     Rectangle{Layout.fillWidth:true;Layout.leftMargin:24;Layout.rightMargin:24;radius:10;visible:!!SettingsState.error;implicitHeight:errorLabel.implicitHeight+24+(retry.visible ? 34:0);color:Theme.isLight ? '#18ff453a':'#28ff453a'
      Text{id:errorLabel;anchors{left:parent.left;right:parent.right;top:parent.top;margins:12;rightMargin:42}text:SettingsState.failedQuery ? SettingsState.failureLabel() : I18n.tr(SettingsState.error);color:Theme.textPrimary;font.pixelSize:12;wrapMode:Text.WordWrap}
      TahoeButton{settingsAction:true;
       id:retry
       anchors.left:errorLabel.left;anchors.top:errorLabel.bottom;anchors.topMargin:4
       visible:!!SettingsState.failedQuery
       enabled:SettingsState.ready
       text:I18n.tr('Try Again')
       onClicked:SettingsState.retry()
      }
      ToolButton{
       id:dismissError;width:26;height:26
       anchors{right:parent.right;rightMargin:8;verticalCenter:parent.verticalCenter}
       Accessible.name:I18n.tr('Dismiss error')
       onClicked:SettingsState.error=''
       background:Rectangle{
        radius:13
        color:dismissError.down ? (Theme.isLight ? '#36ff453a':'#48ff453a') : dismissError.hovered ? (Theme.isLight ? '#1aff453a':'#28ff453a') : 'transparent'
        border.width:dismissError.hovered ? 1:0
        border.color:Theme.isLight ? '#20c72929':'#38ff7878'
       }
       contentItem:Text{text:I18n.tr('×');font.family:'SF Pro Text';font.pixelSize:16;font.weight:Font.Medium;color:Theme.textSecondary;horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter}
      }
     }
     Loader{
      id:loader;Layout.fillWidth:true;Layout.fillHeight:true;Layout.bottomMargin:0;visible:status!==Loader.Error;asynchronous:false
      Rectangle{
       id:highlight
       z:20;visible:false;radius:7;color:'transparent';border.width:2;border.color:Theme.accent
       Timer{id:fadeHighlight;interval:1100;onTriggered:highlight.visible=false}
      }
      source:window.route==='controllers' ? Quickshell.shellDir+'/ControllerSettings.qml':window.route==='accounts' ? Quickshell.shellDir+'/settingsapp/CloudDrivesPage.qml':window.route==='activity' ? Quickshell.shellDir+'/settingsapp/ActivityPage.qml':window.route==='about' ? Quickshell.shellDir+'/settingsapp/AboutPage.qml':window.route==='glass' ? Quickshell.shellDir+'/settingsapp/NativeGlassPage.qml':window.route==='compositor' ? Quickshell.shellDir+'/settingsapp/CompositorPage.qml':!window.page ? '':window.route==='weather' ? Quickshell.shellDir+'/settingsapp/WeatherPage.qml':window.page.legacy ? Quickshell.shellDir+'/ui/settings/pages/'+window.page.legacy+'.qml':Quickshell.shellDir+'/settingsapp/SettingsContent.qml'
      onLoaded:{if(item.hasOwnProperty('pageId'))item.pageId=Qt.binding(()=>window.route);if(item.navigate && item.navigate.connect)item.navigate.connect(id=>window.navigate(id));if(item.hasOwnProperty('goToControlCenterPage'))item.goToControlCenterPage.connect(()=>window.navigate('controlcenter'))}
     }
     ColumnLayout{
      visible:loader.status===Loader.Error;Layout.fillWidth:true;Layout.fillHeight:true;spacing:12
      Item{Layout.fillHeight:true}
      Text{Layout.alignment:Qt.AlignHCenter;text:I18n.tr('Unable to open this page');color:Theme.textPrimary;font.family:'SF Pro Text';font.pixelSize:16;font.weight:Font.DemiBold}
      TahoeButton{settingsAction:true;Layout.alignment:Qt.AlignHCenter;text:I18n.tr('Try Again');onClicked:{loader.active=false;Qt.callLater(()=>loader.active=true)}}
      Item{Layout.fillHeight:true}
     }
    }
   }
  }
 }
}

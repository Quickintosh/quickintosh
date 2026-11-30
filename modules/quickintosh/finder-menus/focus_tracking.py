from pathlib import Path

def fix(root):
 root=Path(root);p=root/'ui/topbar/menubar/globalmenu/GlobalMenuService.qml';s=p.read_text().replace('import Quickshell\n','import Quickshell\nimport Quickshell.Io\n',1)
 start=s.index('    readonly property var currentWayland:');end=s.index('\n',start)
 s=s[:start]+'''    // Foreign-toplevel tracking may omit browser/Electron windows after reload.
    // Query compositor focus on events rather than keeping the last tracked app.
    property var windowSnapshot:({})
    property bool focusQueryAgain:false
    property bool reclaimAppFocus:false
    readonly property var currentWayland:({appId:root.windowSnapshot.class || "",title:root.windowSnapshot.title || ""})
    function refreshFocus(){if(focusQuery.running)root.focusQueryAgain=true;else focusQuery.running=true}
    Timer{id:focusRefresh;interval:16;onTriggered:root.refreshFocus()}
    Process{id:focusQuery;command:["hyprctl","activewindow","-j"]
        stdout:StdioCollector{onStreamFinished:{try{const next=JSON.parse(text);if(JSON.stringify(next)!==JSON.stringify(root.windowSnapshot))root.windowSnapshot=next;if(root.reclaimAppFocus && next.address){DesktopFiles.desktopFocused=false;root.reclaimAppFocus=false}}catch(error){console.warn("Menubar focus query:",error)}}}
        onExited:if(root.focusQueryAgain){root.focusQueryAgain=false;focusRefresh.restart()}
    }'''+s[end:]
 s=s.replace('root.currentToplevel ? root.currentToplevel.lastIpcObject || {}:null','root.windowSnapshot')
 s=s.replace('        function onRawEvent(event) {','''        function onRawEvent(event) {
            if((event.name==="activewindow" || event.name==="activewindowv2") && String(event.data || "").replace(/,/g,"").trim())root.reclaimAppFocus=true
            if(["activewindow","activewindowv2","windowtitle","windowtitlev2","workspace","workspacev2","activespecial","activespecialv2","focusedmon","closewindow"].includes(event.name))focusRefresh.restart()''',1)
 s=s.replace('Component.onCompleted:{','Component.onCompleted:{root.refreshFocus();',1);p.write_text(s)
 p=root/'ui/topbar/menubar/activewindows/ActiveWindow.qml';s=p.read_text();start=s.index('    readonly property var currentWayland:');end=s.index('\n',start);s=s[:start]+'    readonly property var currentWayland:GlobalMenuService.currentWayland'+s[end:];p.write_text(s)
if __name__=='__main__':
 import sys
 fix(sys.argv[1])

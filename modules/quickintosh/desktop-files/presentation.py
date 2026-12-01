"""Consistent desktop item visibility and safe move-first local file drops."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def edit(name,old,new):
 p=root/name;s=p.read_text();assert s.count(old)==1,(name,old[:100],s.count(old));p.chmod(p.stat().st_mode|0o200);p.write_text(s.replace(old,new,1))
edit('services/WidgetState.qml','    property alias showHidden: widgetsAdapter.showHidden','    property alias showHidden: widgetsAdapter.showHidden\n    property alias showDesktopIcons: widgetsAdapter.showDesktopIcons')
edit('services/WidgetState.qml','            property bool showHidden: false','            property bool showHidden: false\n            property bool showDesktopIcons:true')
edit('services/DesktopFiles.qml','    property var selection: []','''    // Qt/Wayland may propose Copy even for a local move. Honor explicit intent,
    // then prefer Move only when the source advertises that capability.
    function dropOperation(drop){
        if(!drop.hasUrls || !drop.urls.every(url=>/^(file|trash):\\/\\//.test(String(url))))return ''
        const supported=drop.supportedActions
        function allowed(mode){return mode==='move' ? !!(supported & Qt.MoveAction):mode==='copy' ? !!(supported & Qt.CopyAction):mode==='link' ? !!(supported & Qt.LinkAction):false}
        if(drop.modifiers & Qt.ControlModifier)return allowed('copy') ? 'copy':''
        if(drop.modifiers & Qt.AltModifier)return allowed('link') ? 'link':''
        const format='application/x-quickintosh-file-action'
        const requested=drop.formats.indexOf(format)!==-1 ? drop.getDataAsString(format):''
        if(['copy','move','link'].includes(requested))return allowed(requested) ? requested:''
        if(allowed('move'))return 'move'
        if(allowed('copy'))return 'copy'
        return allowed('link') ? 'link':''
    }
    Connections{target:WidgetState;function onShowDesktopIconsChanged(){if(!WidgetState.showDesktopIcons){root.selection=[];root.renaming=''}}}
    property var selection: []''')
edit('services/DesktopFiles.qml','            { label: "Clean Up", action: "cleanup" },','            {label:I18n.tr(WidgetState.showDesktopIcons ? "Hide Desktop Items":"Show Desktop Items"),action:"desktop-items"},')
edit('services/DesktopFiles.qml','    function handle(action, target) {','    function handle(action, target) {\n        if(action==="desktop-items"){WidgetState.showDesktopIcons=!WidgetState.showDesktopIcons;return}')
for name,arg in [('selectOnly','path'),('selectMany','paths'),('toggleSelected','path')]:
 edit('services/DesktopFiles.qml','    function '+name+'('+arg+') {','    function '+name+'('+arg+') {\n        if(!WidgetState.showDesktopIcons){root.selection=[];return}')
edit('services/DesktopFiles.qml',"if(data.operation==='new-folder' || data.operation==='new-file')root.renaming=data.paths[0]","if(WidgetState.showDesktopIcons && (data.operation==='new-folder' || data.operation==='new-file'))root.renaming=data.paths[0]")
# Gate both real icons and the glass replica, retaining their saved positions.
for name in ['ui/desktop/DesktopLayer.qml','components/glass/DesktopSnapshot.qml']:
 p=root/name;s=p.read_text()
 old='values:DesktopFiles.layout;objectProp:"path"'
 if old in s:s=s.replace(old,'values:WidgetState.showDesktopIcons ? DesktopFiles.layout:[];objectProp:"path"')
 elif 'model: DesktopFiles.model' in s:
  s=s.replace('model: DesktopFiles.model','model: WidgetState.showDesktopIcons ? DesktopFiles.model:null',1)
 elif 'values:root.snapshotRetained ? DesktopFiles.layout.filter(' in s:
  s=s.replace('values:root.snapshotRetained ? DesktopFiles.layout.filter(','values:root.snapshotRetained && WidgetState.showDesktopIcons ? DesktopFiles.layout.filter(',1)
 else:
  assert 'model: DesktopFiles.layout' in s,name
  s=s.replace('model: DesktopFiles.layout','model: WidgetState.showDesktopIcons ? DesktopFiles.layout:[]')
 p.chmod(p.stat().st_mode|0o200);p.write_text(s)
edit('ui/desktop/DesktopLayer.qml','            Keys.onPressed: function(event) {','            Keys.onPressed: function(event) {\n                if(!WidgetState.showDesktopIcons){event.accepted=false;return}')
# Decide before the same-desktop reorder branch, so a compositor Copy proposal
# cannot produce a duplicate when simply repositioning desktop files.
p=root/'ui/desktop/DesktopLayer.qml';s=p.read_text()
old='''                    if(!drop.hasUrls)return
                    if(drop.formats.indexOf("application/x-quickintosh-desktop")!==-1 && drop.proposedAction===Qt.MoveAction && DesktopFiles.selection.length){'''
assert old in s;s=s.replace(old,'''                    if(!drop.hasUrls)return
                    const operation=DesktopFiles.dropOperation(drop)
                    if(!operation){drop.accepted=false;return}
                    if(drop.formats.indexOf("application/x-quickintosh-desktop")!==-1 && operation==='move' && DesktopFiles.selection.length){''',1)
old='''                    const format="application/x-quickintosh-file-action"
                    const sourceAction=drop.formats.indexOf(format)!==-1 ? drop.getDataAsString(format):""
                    const operation=["copy","move","link"].indexOf(sourceAction)!==-1 ? sourceAction : drop.proposedAction===Qt.MoveAction ? "move":drop.proposedAction===Qt.LinkAction ? "link":"copy"
''';assert old in s;s=s.replace(old,'',1);p.write_text(s)
p=root/'ui/desktop/DesktopIcon.qml';s=p.read_text();old='''            const format='application/x-quickintosh-file-action'
            const mode=drop.formats.indexOf(format)!==-1 ? drop.getDataAsString(format):''
            const operation=['copy','move','link'].indexOf(mode)!==-1 ? mode:drop.proposedAction===Qt.MoveAction ? 'move':drop.proposedAction===Qt.LinkAction ? 'link':'copy' '''.rstrip();assert old in s;s=s.replace(old,"            const operation=DesktopFiles.dropOperation(drop)\n            if(!operation){drop.accepted=false;return}",1);p.chmod(p.stat().st_mode|0o200);p.write_text(s)
p=root/'tahoedock/DockStack.qml';s=p.read_text();old='''  const format='application/x-quickintosh-file-action'
  const mode=drop.formats.indexOf(format)!==-1 ? drop.getDataAsString(format):''
  const operation=destination==='trash' ? 'move':destination==='recent' ? 'copy':['copy','move','link'].indexOf(mode)!==-1 ? mode:drop.proposedAction===Qt.MoveAction ? 'move':drop.proposedAction===Qt.LinkAction ? 'link':'copy' '''.rstrip();assert old in s;s=s.replace(old,"  const operation=destination==='trash' ? 'move':destination==='recent' ? 'copy':DesktopFiles.dropOperation(drop)\n  if(!operation){drop.accepted=false;return}",1);p.chmod(p.stat().st_mode|0o200);p.write_text(s)

# Reserve two label lines and an 8px gutter; ceil previously overfilled the grid.
edit('ui/desktop/DesktopLayer.qml','readonly property real iconH: WidgetState.iconSize+WidgetState.iconSpacing+4','readonly property real iconH: Math.max(WidgetState.iconSize+WidgetState.iconSpacing+4,WidgetState.iconSize+52)')
edit('ui/desktop/DesktopLayer.qml','Math.ceil((stage.width - stage.iconPad * 2) / stage.iconW)','Math.floor((stage.width - stage.iconPad * 2+8) / (stage.iconW+8))')
edit('ui/desktop/DesktopLayer.qml','Math.ceil((stage.height - stage.iconPad * 2) / stage.iconH)','Math.floor((stage.height - stage.iconPad * 2+8) / (stage.iconH+8))')
edit('ui/desktop/DesktopIcon.qml','anchors.margins: 2\n        radius: 10','anchors.margins: 4\n        radius: 10')

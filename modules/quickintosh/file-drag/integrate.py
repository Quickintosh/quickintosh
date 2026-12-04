"""Move all native QML drag lifetimes out of disposable UI objects."""
from pathlib import Path
import re, shutil, sys
root=Path(sys.argv[1]); here=Path(__file__).parent
out=root/'file_drag';out.mkdir(exist_ok=True)
for name in ['FileDragState.qml','SafeFileDrag.qml']:shutil.copyfile(here/name,out/name)
(out/'qmldir').write_text('singleton FileDragState 1.0 FileDragState.qml\nSafeFileDrag 1.0 SafeFileDrag.qml\n')

def save(path,text):
 if path.is_symlink():path.unlink()
 elif path.exists():path.chmod(path.stat().st_mode|0o200)
 path.write_text(text)

# Known generated surfaces, assertions catch upstream changes instead of
# silently leaving a dangerous native drag inside a disposable delegate.
paths=['ui/desktop/DesktopIcon.qml','tahoedock/DockStack.qml','island-shelf/FileTray.qml','quicklook/QuickLookWindow.qml']
count=0
for name in paths:
 p=root/name;s=p.read_text()
 # Each file drag lives in a dedicated Item with no nested braces before Drag.
 pattern=r'\bItem\s*\{([^{}]*?\bDrag\.(?:dragType|active)\s*:)'
 s,n=re.subn(pattern,lambda m:'SafeFileDrag {'+m[1],s)
 expected=2 if name.startswith('quicklook/') else 1
 assert n==expected,(name,n,expected)
 count+=n
 s=re.sub(r'Drag\.dragType\s*:\s*Drag\.Automatic\s*;?', '',s)
 s=s.replace('Drag.onDragStarted:','onStarted:').replace('Drag.onDragFinished:','onFinished:')
 for prop in ['active','supportedActions','proposedAction','mimeData','imageSourceSize','imageSource','hotSpot']:
  s=s.replace('Drag.'+prop+':',prop+':')
 if name=='ui/desktop/DesktopIcon.qml':
  s=s.replace('id: nativeDrag','id: nativeDrag;origin:"desktop"').replace('        onStarted:DockDrag.desktopDragging=true\n','').replace('DockDrag.desktopDragging=false;','').replace('        Component.onDestruction:if(Drag.active)DockDrag.desktopDragging=false','')
 if name=='tahoedock/DockStack.qml':
  s=s.replace('id:nativeSource','id:nativeSource;origin:"stack"').replace(';DockDrag.stackDragging=true','').replace('DockDrag.stackDragging=false;','')
 assert 'Drag.Automatic' not in s,name
 save(p,'import qs.file_drag\n'+s)

p=root/'ui/topbar/statusarea/controlcenter/ControlGallery.qml';s=p.read_text()
a=s.index('                                                Drag.active:');b=s.index('\n                                                MouseArea',a)
block=s[a:b].replace('Drag.dragType: Drag.Automatic','').replace('Drag.','')
s=s[:a]+'                                                SafeFileDrag {id:controlDrag\n'+block+'\n                                                }\n'+s[b:]
s=s.replace('face.Drag.imageSource','controlDrag.imageSource')
assert 'Drag.Automatic' not in s
save(p,'import qs.file_drag\n'+s)
assert count==5,count
p=root/'shell.qml';s=p.read_text();assert s.count('Quickshell.reload(false)')==1
save(p,'import qs.file_drag\n'+s.replace('Quickshell.reload(false)','FileDragState.reload()'))

p=root/'tahoedock/DockDrag.qml';s=p.read_text()
s=s.replace('property bool desktopDragging:false','readonly property bool desktopDragging:FileDragState.busy && FileDragState.origin==="desktop"').replace('property bool stackDragging:false','readonly property bool stackDragging:FileDragState.busy && FileDragState.origin==="stack"')
save(p,'import qs.file_drag\n'+s)

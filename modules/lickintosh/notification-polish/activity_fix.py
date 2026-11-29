"""Keep rich activity notifications inside rounded rectangular host geometry."""
from pathlib import Path
import shutil,sys
root=Path(sys.argv[1]);here=Path(sys.argv[2]) if len(sys.argv)>2 else Path(__file__).parent.parent/"island-shelf"
for name in ['ActivitySurface.qml','ActivityData.qml']:
 p=root/'island-shelf'/name
 if p.is_symlink():p.unlink()
 elif p.exists():p.chmod(p.stat().st_mode|0o200)
 shutil.copyfile(here/name,p)
p=root/'rosa/overlays/IslandWindow.qml';s=p.read_text().replace('pill.newEvent ? surface.height/2:Math.min(IslandConfig.s("radius"), surface.height / 2)','pill.newEvent ? (win.wide && win.wideKind==="notif" ? 16:surface.height/2):Math.min(IslandConfig.s("radius"), surface.height / 2)')
s=s.replace('win.wideKind==="notif" ? 24:surface.height/2','win.wideKind==="notif" ? 16:surface.height/2')
if p.is_symlink():p.unlink()
else:p.chmod(p.stat().st_mode|0o200)
p.write_text(s)

"""Bound desktop capture replicas while preserving prepared controls and textures."""
from pathlib import Path
import sys


def apply(root):
    root = Path(root)
    def edit(name, old, new):
        p = root / name
        text = p.read_text()
        if old not in text:
            raise ValueError(f'{name}: missing memory integration anchor {old[:70]!r}')
        updated = text.replace(old, new, 1)
        if p.is_symlink():
            p.unlink()
        else:
            p.chmod(p.stat().st_mode | 0o200)
        p.write_text(updated)

    edit('components/glass/DesktopSnapshot.qml', '    property bool widgetsShown: true', '''    // Prepare replicas only for a backdrop that has actually needed them.
    // Once prepared, retain them: reopening must not rebuild the scene.
    property bool snapshotRetained:false
    function syncSnapshotLease(){if(root.shown)root.snapshotRetained=true}
    onShownChanged:syncSnapshotLease()
    property bool widgetsShown: true''')
    edit('components/glass/DesktopSnapshot.qml', 'Component.onCompleted:if(widgetsShown)widgetsPrepared=true', 'Component.onCompleted:{if(widgetsShown)widgetsPrepared=true;syncSnapshotLease()}')
    edit('components/glass/DesktopSnapshot.qml', 'values:root.widgetsPrepared && WidgetState.showDesktopWidgets ? WidgetState.desktop:[]', 'values:root.snapshotRetained && root.widgetsPrepared && WidgetState.showDesktopWidgets ? WidgetState.desktop:[]')
    # Keep the exact screen content: only omit cells wholly beyond the source
    # framebuffer. Padding includes the label outline and image overspill.
    edit('components/glass/DesktopSnapshot.qml', 'values:DesktopFiles.layout;', '''values:root.snapshotRetained ? DesktopFiles.layout.filter(cell=>
            cell.x+Math.max(cell.w,WidgetState.iconSize)+16>=0 && cell.y+Math.max(cell.h,WidgetState.iconSize)+16>=0
            && cell.x-16<=root.width && cell.y-16<=root.height):[];''')


if __name__ == '__main__':
    apply(sys.argv[1])

"""Apply pause dismissal to complete player surfaces, not metadata children."""
from pathlib import Path
import runpy

edit = runpy.run_path(str(Path(__file__).with_name('media_polish.py')))['edit']


def integrate(root):
    root = Path(root)

    def dashboard(s):
        s = s.replace('HomeEditor{onOpenPage:', 'HomeEditor{onDismissRequested:panel.dismissed();presentationActive:panel.expanded && panel.visible && panel.page===0;onOpenPage:', 1)
        s = s.replace('ShelfHome{detailView:true;', 'ShelfHome{onDismissRequested:panel.dismissed();presentationActive:panel.expanded && panel.visible && panel.page===13;detailView:true;', 1)
        anchor = '    signal dismissed()'
        if s.count(anchor) != 1:
            raise ValueError('Dashboard dismissal anchor changed')
        s = s.replace(anchor, '''    PlaybackPresentation{id:mediaPresentation;objectName:'detail-media-presentation';presented:panel.visible && panel.expanded && panel.page===3;playing:MprisState.isPlaying;onDismissed:panel.dismissed()}
''' + anchor, 1)
        s = s.replace('        id: body\n', '''        id: body
        opacity:panel.page===3 ? mediaPresentation.progress:1
        transform:Translate{x:panel.page===3 ? (1-mediaPresentation.progress)*48:0}
''', 1)
        return s

    edit(root, 'rosa/overlays/IslandDashboard.qml', dashboard)

    def activity(s):
        anchor = '    id: win\n'
        if s.count(anchor) != 1:
            raise ValueError('Activity window anchor changed')
        s = s.replace(anchor, anchor + '''    ShelfVisual.PlaybackPresentation{id:mediaPresentation;objectName:'activity-media-presentation';presented:win.wide && win.wideKind==="media" && !win.dashboardCover;playing:Media.playing;onDismissed:win.collapseActivity()}
    Connections{target:win.hub;function onKindChanged(){if(win.hub.kind!=="media")mediaPresentation.reveal()}}
''', 1)
        s = s.replace('        opacity: win.presentationProgress * birth.value', '        opacity: mediaPresentation.progress * win.presentationProgress * birth.value', 1)
        s = s.replace('x: win.shakeX + drift.value * 9 + magX.value', 'x: win.shakeX + drift.value * 9 + magX.value + (1-mediaPresentation.progress)*48', 1)
        return s

    edit(root, 'rosa/overlays/IslandWindow.qml', activity)

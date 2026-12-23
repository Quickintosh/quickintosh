"""Calendar overview follows its natural month grid; forms keep their full height."""
from pathlib import Path


def integrate(root):
    path=Path(root)/'rosa/overlays/IslandDashboard.qml'
    text=path.read_text()
    if text.count('calendar:540')!=1:raise ValueError('Calendar detail-height anchor changed')
    text=text.replace('    property string detailWidget:', '    property int calendarPreferredHeight:300\n    property string detailWidget:',1)
    text=text.replace('calendar:540','calendar:calendarPreferredHeight',1)
    anchor='ShelfHome{detailView:true;slots:[panel.detailWidget];'
    if text.count(anchor)!=1:raise ValueError('Detail height-forwarding anchor changed')
    text=text.replace(anchor,anchor+'onDetailHeightRequested:height=>panel.calendarPreferredHeight=height;',1)
    path.write_text(text)

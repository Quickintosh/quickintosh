"""Add the optional shelf readout without replacing status-area controls."""
from pathlib import Path


def integrate(root):
    root=Path(root)
    path=root/'ui/topbar/statusarea/StatusArea.qml'
    text=path.read_text()
    anchor='        Volume {\n            id: volumeIcon'
    if text.count(anchor)!=1:raise ValueError('Status-area volume anchor changed')
    text=text.replace('import QtQuick\n','import QtQuick\nimport "../../../island-shelf"\n',1)
    text=text.replace(anchor,'        ShelfStatsReadout { Layout.alignment:Qt.AlignVCenter }\n\n'+anchor,1)
    if path.is_symlink():path.unlink()
    path.write_text(text)
    directory=root/'island-shelf/qmldir'
    directory.write_text(directory.read_text()+'\nShelfStatsReadout ShelfStatsReadout.qml\n')

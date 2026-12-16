"""Expose the macOS keyboard profile service to the shell."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
here=Path(__file__).parent
(root/'services/MacKeyboard.qml').write_text((here/'MacKeyboard.qml').read_text())
p=root/'services/qmldir';p.write_text(p.read_text()+'\nsingleton MacKeyboard MacKeyboard.qml\n')
p=root/'shell.qml';s=p.read_text();assert '    id: appRoot' in s
p.write_text(s.replace('    id: appRoot','    id: appRoot\n    property var macKeyboard: MacKeyboard',1))

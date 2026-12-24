"""Opening a document leaves the list of applications alone.

Quickshell looks at the applications again whenever a file next to their folder changes, and every opened
document does that: it is noted in ~/.local/share/recently-used.xbel. Applications present in two folders
were replaced each time, one signal after another, and Spotlight built its grid again for every signal.
"""
from pathlib import Path
import os
import subprocess
import tempfile
import unittest

import test_qml_interface as qml

ENTRY = '[Desktop Entry]\nType=Application\nName=%s\nExec=app\nIcon=app\nCategories=Utility;\n'
SHELL = '''import QtQuick
import Quickshell
import Quickshell.Io
ShellRoot {
 id: qa
 property int signals: 0
 property var kept: null
 property int step: 0
 readonly property var apps: DesktopEntries.applications.values
 Connections { target: DesktopEntries.applications; function onValuesChanged() { qa.signals++ } }
 function named(id) { return apps.find(app => app.id === id) }
 function report(what, more) { console.log('REPORT', what, qa.signals, qa.apps.length, more ?? named('app1')?.name, named('app1') === qa.kept); qa.signals = 0 }
 Process { id: change }
 function run(command) { change.command = ['sh', '-c', command]; change.running = true }
 readonly property var steps: [
  () => { qa.kept = named('app1'); qa.signals = 0; run('echo x > "$HOME/.local/share/recently-used.xbel"') },
  () => { report('document'); run('cd "$HOME/.local/share/applications"; for i in 1 2 3 4 5; do sed "s/Name=.*/Name=New $i/" app1.desktop > new$i.desktop; done') },
  () => { report('installed'); run('cd "$HOME/.local/share/applications"; sed -i "s/Name=.*/Name=Mine/" app1.desktop; touch x; rm new*.desktop') },
  () => { report('changed'); run('cd "$HOME/.local/share/applications"; echo "[Desktop Entry]" > sub.tmp; mkdir -p kde; sed "s/Name=.*/Name=Nested/" app2.desktop > kde/nested.desktop; rm sub.tmp') },
  () => { report('folder'); run('sed -i "s/Name=.*/Name=Deep/" "$HOME/.local/share/applications/kde/nested.desktop"; touch "$HOME/.local/share/other"') },
  () => { report('nested', named('kde-nested')?.name); run('cd "$HOME/.local/share/applications"; mv "$HOME/other.desktop" app3.desktop') },
  () => { report('replaced', named('app3')?.name); Qt.quit() }
 ]
 Timer { interval: 700; running: true; repeat: true; onTriggered: qa.steps[qa.step++]() }
}
'''


@unittest.skipUnless(qml.QS, 'Set QUICKINTOSH_TEST_QS to run the optional offscreen checks')
class AppRescans(unittest.TestCase):
    def test_only_a_real_change_is_announced_and_only_once(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'shell.qml').write_text(SHELL)
            (root / 'runtime').mkdir(mode=0o700)
            system, more, own = root / 'system', root / 'more', root / 'home/.local/share'
            for folder, count in ((system, 40), (more, 10), (own, 10)):
                (folder / 'applications').mkdir(parents=True)
                for number in range(count):
                    (folder / f'applications/app{number}.desktop').write_text(ENTRY % f'App {number}')
            # Same size as what it replaces, and an old date, as a package manager would leave it.
            (root / 'home/other.desktop').write_text(ENTRY % 'Oth 3')
            os.utime(root / 'home/other.desktop', (1, 1))
            environment = dict(os.environ, HOME=str(root / 'home'), XDG_RUNTIME_DIR=str(root / 'runtime'), XDG_DATA_DIRS=f'{more}:{system}',
                               QT_QPA_PLATFORM='offscreen', QT_QUICK_BACKEND='software', QS_DISABLE_CRASH_HANDLER='1')
            for key in ('DISPLAY', 'WAYLAND_DISPLAY', 'QT_PLUGIN_PATH', 'QML_IMPORT_PATH', 'QML2_IMPORT_PATH', 'XDG_DATA_HOME'):
                environment.pop(key, None)
            result = subprocess.run([qml.QS, '-p', directory, '--no-color'], env=environment, capture_output=True, text=True, timeout=30)
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, output)
        reports = [line.split('REPORT ')[1].split() for line in output.splitlines() if 'REPORT ' in line]
        self.assertEqual(reports, [['document', '0', '40', 'App', '1', 'true'],
                                   ['installed', '1', '45', 'App', '1', 'true'],
                                   ['changed', '1', '40', 'Mine', 'true'],
                                   ['folder', '1', '41', 'Mine', 'true'],
                                   ['nested', '0', '41', 'Deep', 'true'],
                                   ['replaced', '0', '41', 'Oth', '3', 'true']], output)


if __name__ == '__main__':
    unittest.main()

"""Exercise the installed search component with a private, synthetic index."""
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

import test_qml_interface as qml

SOURCE = Path(__file__).resolve().parents[1] / 'shell/src'


@unittest.skipUnless(qml.QS, 'Quickshell is required')
class SpotlightWorker(unittest.TestCase):
    def test_large_index_and_serialized_results_without_gui_blocking(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'tools').mkdir()
            shutil.copyfile(SOURCE / 'tools/spotlight_search.py', root / 'tools/spotlight_search.py')
            component = (SOURCE / 'ui/topbar/statusarea/spotlight/SpotlightSearch.qml').read_text()
            (root / 'SpotlightSearch.qml').write_text(component.replace('@@python@@/bin/python3', sys.executable))
            index = root / '.cache/quickintosh/spotlight_file_index.txt'
            index.parent.mkdir(parents=True)
            index.write_text(''.join(f'/home/test/file-{i}.txt\n' for i in range(60000))
                             + '/home/test/Café.txt\n')
            from unittest.mock import patch
            with patch.dict('os.environ', HOME=directory):
                output = qml.Interface.run_qml(self, directory, '''import QtQuick
import Quickshell
ShellRoot {
    id: root
    property int ticks: 0
    Timer { interval:10; running:true; repeat:true; onTriggered:root.ticks++ }
    Timer { interval:7000; running:true; onTriggered:Qt.exit(20) }
    Timer { interval:60; running:true; onTriggered:worker.queue("file-59999") }
    SpotlightSearch {
        id: worker
        onResults: (query, paths) => {
            if (query === "file-59999") {
                if (paths[0] !== "/home/test/file-59999.txt" || !root.ticks) {Qt.exit(21); return}
                worker.queue("cafe")
            } else if (query === "cafe") {
                if (paths[0] !== "/home/test/Café.txt") {Qt.exit(22); return}
                console.log("WORKER_ASYNC_OK", root.ticks)
                Qt.quit()
            } else Qt.exit(23)
        }
    }
    Component.onCompleted:worker.queue("file-12")
}''')
            self.assertIn('WORKER_ASYNC_OK', output)



class FilteredIndex(unittest.TestCase):
    def test_filter_before_limit_and_exclude_stale_paths(self):
        import runpy
        worker = runpy.run_path(str(SOURCE/'tools/spotlight_search.py'))
        with tempfile.TemporaryDirectory() as directory:
            index = Path(directory)/'index'
            index.write_text(''.join(f'/home/test/Café-{i}.txt\n' for i in range(180))
                             + '/home/test/.hidden/Café.png\n/home/test/Private/Café.png\n'
                             + '/home/test/Docs/Café.PNG\n/home/test/Docs/Café.png.bak\n'
                             + '/home/test/node_modules/Café.png\n')
            rows = worker['load_index'](index)
            for query in ('cafe', ''):
                paths = worker['search'](rows,query,['png'],['/home/test/Private','node_modules'])
                self.assertEqual(paths, ['/home/test/Docs/Café.PNG'])
            self.assertEqual(len(worker['search'](rows, 'cafe')), 40)
            self.assertEqual(worker['search'](rows, ''), [])


if __name__ == '__main__':
    unittest.main()

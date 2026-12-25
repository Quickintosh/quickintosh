"""How large Quick Look decodes a picture: exactly as large as it is shown, up to a size the GPU can enlarge from."""
from pathlib import Path
import json
import math
import tempfile
import unittest

import test_qml_interface as qml

WINDOW = Path(__file__).resolve().parents[1]/'shell/src/quicklook/QuickLookWindow.qml'
CASES = [
    # picture (None while its size is unknown), then the area it is shown in
    ((3000, 2000), (1900, 1000)), ((3000, 2000), (9500, 5000)), ((3000, 2000), (38000, 20000)),
    ((9500, 6300), (9500, 6300)), ((9500, 6300), (38000, 20000)), ((11000, 9000), (1900, 1000)), ((11000, 9000), (9500, 5000)),
    ((2000, 3000), (38000, 20000)), ((20000, 1500), (19000, 10000)), (None, (1900, 1000)), (None, (19000, 10000)),
]


@unittest.skipUnless(qml.QS, 'Set QUICKINTOSH_TEST_QS')
class QuickLookZoom(unittest.TestCase):
    run_qml = qml.Interface.run_qml

    def test_decoded_size(self):
        text = WINDOW.read_text()
        start = text.index(' function decodeSize(')
        function = text[start:text.index('\n }\n', start)+4]
        cases = [[{'pixelWidth': own[0], 'pixelHeight': own[1]} if own else {}, *shown] for own, shown in CASES]
        with tempfile.TemporaryDirectory() as directory:
            output = self.run_qml(directory, '''import QtQuick
import Quickshell
Scope {
 id: window
 property var info: ({})
%s
 Timer { interval: 1; running: true; onTriggered: {
  console.log('SIZES ' + JSON.stringify(%s.map(([info, width, height]) => {
   window.info = info
   const size = window.decodeSize(width, height)
   return [size.width, size.height]
  })))
  Qt.quit()
 } }
}''' % (function, json.dumps(cases)))
        sizes = json.loads(next(line for line in output.splitlines() if 'SIZES ' in line).split('SIZES ', 1)[1])
        for (own, shown), size in zip(CASES, sizes, strict=True):
            with self.subTest(own=own, shown=shown):
                width, height = own or shown
                pixels = width*height*min(size[0]/width, size[1]/height)**2
                wanted = width*height*min(shown[0]/width, shown[1]/height)**2
                self.assertAlmostEqual(size[0]/size[1], shown[0]/shown[1], delta=.01)
                # Qt refuses to decode more than 256 MB, at four bytes a pixel.
                self.assertLess(pixels*4, 256*1024*1024)
                if wanted <= 4e7:
                    self.assertGreaterEqual(math.ceil(pixels), math.floor(wanted))
                if own and wanted >= width*height and width*height <= 6.4e7:
                    self.assertGreaterEqual(pixels, width*height*.999)


if __name__ == '__main__':
    unittest.main()

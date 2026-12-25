"""The shell asks servers for HTTP/1.1: Qt's HTTP/2 code can write into a reply that is already deleted."""
from pathlib import Path
import os
import socket
import subprocess
import tempfile
import unittest

import test_qml_interface as qml

SHELL = '''import QtQuick
import Quickshell
ShellRoot {
 readonly property string server: 'https://127.0.0.1:' + Quickshell.env('PORT')
 FloatingWindow { Image { source: server + '/cover.png' } }
 Component.onCompleted: { const request = new XMLHttpRequest(); request.open('GET', server + '/answer'); request.send() }
}
'''


@unittest.skipUnless(qml.QS, 'Set QUICKINTOSH_TEST_QS to run the optional offscreen checks')
class HttpVersion(unittest.TestCase):
    def test_pictures_and_requests_never_offer_http2(self):
        with tempfile.TemporaryDirectory() as directory, socket.create_server(('127.0.0.1', 0)) as server:
            server.settimeout(20)
            (Path(directory) / 'shell.qml').write_text(SHELL)
            environment = {key: value for key, value in os.environ.items() if not key.lower().endswith('_proxy')}
            environment.update(HOME=directory, XDG_RUNTIME_DIR=directory, PORT=str(server.getsockname()[1]),
                               QT_QPA_PLATFORM='offscreen', QT_QUICK_BACKEND='software', QS_DISABLE_CRASH_HANDLER='1')
            for key in ('DISPLAY', 'WAYLAND_DISPLAY', 'QT_PLUGIN_PATH', 'QML_IMPORT_PATH', 'QML2_IMPORT_PATH'):
                environment.pop(key, None)
            shell = subprocess.Popen([qml.QS, '-p', directory], env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                for _ in range(2):
                    connection, _ = server.accept()
                    with connection:
                        connection.settimeout(20)
                        greeting = connection.recv(4096)
                    self.assertEqual(greeting[:1], b'\x16', 'not a TLS handshake')
                    self.assertNotIn(b'\x02h2', greeting)
            finally:
                shell.terminate()
                shell.wait(10)


if __name__ == '__main__':
    unittest.main()

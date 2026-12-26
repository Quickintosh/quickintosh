"""The running shell survives any notification a client can send, and loses none of them.

Runs the shell's own NotificationServer block and NotifService in Quickshell on a private bus.
"""
from pathlib import Path
import json
import os
import random
import re
import shutil
import subprocess
import tempfile
import threading
import time
import unittest

import test_qml_interface as qml
from notification_wire import Image, Pair, Sender
from test_notification_delivery import SOURCE, prepare_service

BUS = ('<busconfig><type>session</type><listen>unix:path=%s/bus</listen><auth>EXTERNAL</auth><policy context="default">'
       '<allow send_destination="*"/><allow receive_sender="*"/><allow own="*"/></policy></busconfig>')
# The banner and the island load the picture asynchronously, as NotifIcon.qml and NotificationShelf.qml do.
SHELL = '''import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Notifications
Scope {
 id: qa
 NotifService { id: service }
%s
 property int ready: 0
 property int failed: 0
 property var sizes: ({})
 Instantiator {
  model: service.popupModel
  delegate: Image {
   required property var notifObj
   readonly property string name: String(notifObj?.summary || '')
   asynchronous: true
   cache: false
   source: String(notifObj?.image || '')
   onStatusChanged: {
    if (status === Image.Ready) { qa.ready++; qa.sizes[name] = implicitWidth + 'x' + implicitHeight }
    if (status === Image.Error) qa.failed++
   }
  }
 }
 Connections {
  target: _globalNotifServer
  function onNotification(notification) {
   if (notification.summary === 'finish') report.start()
   if (notification.summary === 'reload' && !notification.lastGeneration) Quickshell.reload(true)
   if (notification.summary === 'quit') Qt.quit()
  }
 }
 Timer {
  id: report
  interval: 300
  onTriggered: {
   const kept = []
   for (const group of service.appGroupsList) for (const item of group.items) kept.push(item.summary)
   console.log('REPORT ' + JSON.stringify({ kept: kept, popups: service.popupModel.count, ready: qa.ready, failed: qa.failed, sizes: qa.sizes }))
   Qt.quit()
  }
 }
 Component.onCompleted: console.log('SHELL_READY')
}'''


@unittest.skipUnless(SOURCE and qml.QS and shutil.which('dbus-daemon'), 'Set QUICKINTOSH_TEST_SOURCE and QUICKINTOSH_TEST_QS')
class NotificationImages(unittest.TestCase):
    def run_shell(self, send, timeout=45, last='finish'):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            prepare_service(directory)
            (root/'runtime').mkdir(mode=0o700)
            (root/'bus.conf').write_text(BUS % directory)
            shell = (Path(SOURCE)/'shell.qml').read_text()
            start = shell.index('    NotificationServer {')
            server = shell[start:shell.index('\n    }\n', start)+7].replace('NotifService.', 'service.')
            (root/'shell.qml').write_text(SHELL % server)
            bus = subprocess.Popen(['dbus-daemon', '--config-file='+str(root/'bus.conf'), '--nofork', '--print-address=1'],
                                   stdout=subprocess.PIPE, text=True)
            self.addCleanup(bus.stdout.close)
            self.addCleanup(bus.wait, 5)
            self.addCleanup(bus.terminate)
            address = bus.stdout.readline().strip()
            env = dict(os.environ, QT_QPA_PLATFORM='offscreen', HOME=directory, XDG_RUNTIME_DIR=str(root/'runtime'),
                       XDG_CACHE_HOME=directory+'/cache', XDG_STATE_HOME=directory+'/state', DBUS_SESSION_BUS_ADDRESS=address,
                       # A crash ends the process instead of starting the shell again.
                       QS_DISABLE_CRASH_HANDLER='1',
                       # Quickshell's allocator keeps freed pages readable. Returned at once, a stale read is a crash here
                       # and not merely the wrong picture.
                       MALLOC_CONF='retain:false,dirty_decay_ms:0,muzzy_decay_ms:0')
            for key in ('DISPLAY', 'WAYLAND_DISPLAY', 'QT_PLUGIN_PATH', 'QML_IMPORT_PATH', 'QML2_IMPORT_PATH'):
                env.pop(key, None)
            process = subprocess.Popen([qml.QS, '-p', directory], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            lines, ready = [], threading.Event()

            def read():
                for line in process.stdout:
                    lines.append(line)
                    if 'SHELL_READY' in line:
                        ready.set()
            reader = threading.Thread(target=read)
            reader.start()
            problem = None
            try:
                self.assertTrue(ready.wait(15), ''.join(lines))
                sender = Sender(address)
                try:
                    sender.wait_for_server()
                    send(sender)
                    sender.notify(last, wait=last == 'finish')
                    if last != 'finish':  # The bus takes a message with nobody left to read it.
                        sender.call('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'GetId')
                except (OSError, RuntimeError, ConnectionError) as error:
                    problem = error
                finally:
                    sender.close()
                if not problem:
                    process.wait(timeout)
            finally:
                if problem:
                    time.sleep(.5)
                if process.poll() is None:
                    process.kill()
                process.wait(10)
                reader.join(10)
                process.stdout.close()
            output = ''.join(lines)
            self.assertIsNone(problem, f'the shell stopped answering ({process.returncode}): {problem}\n{output[-3000:]}')
            self.assertEqual(process.returncode, 0, output[-3000:])
            self.assertNotRegex(output, r'(TypeError|ReferenceError)')
            report = re.search(r'REPORT (\{.*\})', output)
            return json.loads(report[1]) if report else None, output

    def test_malformed_pictures_are_refused_and_the_notification_is_kept(self):
        pixels = bytes(range(256))*64
        cases = {
            'wrong shape': Pair(),
            'not a picture': 'text',
            'truncated': Image(4096, 4096, pixels),
            'one byte short': Image(64, 64, pixels[:-1]),
            'empty': Image(64, 64, b''),
            'negative size': Image(-64, 64, pixels),
            'zero size': Image(0, 0, pixels),
            'overflowing size': Image(2**30, 2**30, pixels, rowstride=4),
            'short rows': Image(64, 64, pixels, rowstride=16),
            'negative rows': Image(64, 64, pixels, rowstride=-256),
            'unaligned rows': Image(63, 64, pixels, rowstride=255),
            'sixteen bit': Image(32, 64, pixels, bits=16),
            'wrong channels': Image(64, 64, pixels, channels=3, rowstride=256),
        }

        def send(sender):
            for name, picture in cases.items():
                sender.notify(name, {'image-data': picture})
            for name, picture in cases.items():
                sender.notify('old '+name, {'icon_data': picture})
            sender.notify('valid', {'image-data': Image(64, 64, pixels)})
        report, _ = self.run_shell(send)
        self.assertEqual(sorted(report['kept']), sorted([*cases, *('old '+name for name in cases), 'valid', 'finish']))
        self.assertEqual(report['sizes'], {'valid': '64x64'})
        self.assertEqual(report['failed'], 0)

    def test_random_picture_headers(self):
        seed = random.randrange(2**32)
        print('seed', seed)
        choice = random.Random(seed)
        edge = (-2**31, -1, 0, 1, 3, 4, 63, 64, 65, 255, 256, 4096, 65535, 65536, 2**29, 2**31-1)
        expected = {}

        def send(sender):
            for index in range(400):
                small = choice.random() < .5
                width, height = (choice.randint(1, 40) if small else choice.choice(edge) for _ in range(2))
                alpha = choice.random() < .5
                row = width*(4 if alpha else 3)
                rowstride = choice.choice((row, row, row+4, row+1, row-1, choice.choice(edge)))
                rowstride = max(-2**31, min(2**31-1, rowstride))
                size = choice.choice((rowstride*height, rowstride*(height-1)+row, rowstride*height-1, choice.randint(0, 5000)))
                data = bytes(max(0, min(size, 20000)))
                bits, channels = choice.choice(((8, None),)*6+((16, None), (8, 1), (8, -4), (0, 0)))
                if (width > 0 and height > 0 and bits == 8 and channels is None and rowstride >= row and (not alpha or rowstride % 4 == 0)
                        and len(data) >= rowstride*(height-1)+row):
                    expected[f'random {index}'] = f'{width}x{height}'
                sender.notify(f'random {index}', {choice.choice(('image-data', 'image_data', 'icon_data')):
                                                  Image(width, height, data, rowstride=rowstride, alpha=alpha, bits=bits, channels=channels)})
        report, _ = self.run_shell(send)
        self.assertEqual(len(report['kept']), 401)
        self.assertGreater(len(expected), 20)
        # Only the newest banners are still there to load their pictures.
        for name, size in report['sizes'].items():
            self.assertEqual(expected.get(name), size, name)

    def test_padded_and_tight_rows_both_load(self):
        report, _ = self.run_shell(lambda sender: [
            sender.notify('tight', {'image-data': Image(5, 3, bytes(45), alpha=False)}),
            sender.notify('padded', {'image-data': Image(5, 3, bytes(48), rowstride=16, alpha=False)}),
            sender.notify('gdk-pixbuf', {'image-data': Image(5, 3, bytes(47), rowstride=16, alpha=False)}),
            sender.notify('one row', {'image-data': Image(5, 1, bytes(15), rowstride=2**31-1, alpha=False)})])
        self.assertEqual(report['sizes'], {'tight': '5x3', 'padded': '5x3', 'gdk-pixbuf': '5x3', 'one row': '5x1'})

    def test_closing_and_replacing_while_pictures_load(self):
        pictures = [Image(size, size, bytes([shade])*(size*size*4)) for size, shade in ((256, 40), (1024, 90), (384, 200))]
        seed = random.randrange(2**32)
        print('seed', seed)
        choice = random.Random(seed)

        def send(sender):
            last = sender.notify('first')
            for round_ in range(120):
                # Nothing waits for an answer within a round, so a close or a replacement is
                # handled right after the notification, while the reader thread has its picture.
                for _ in range(3):
                    last += 1
                    sender.notify(f'burst {round_}', {'image-data': choice.choice(pictures)}, wait=False)
                    time.sleep(choice.choice((0, .0005, .002, .004)))
                    action = choice.random()
                    if action < .5:
                        answer = sender.dismiss(last, wait=False)
                    else:
                        picture = {'image-data': choice.choice(pictures)} if action < .8 else {}
                        answer = sender.notify(f'replaced {round_}', picture, replaces=last, wait=False)
                sender.reply(answer)
        report, _ = self.run_shell(send)
        self.assertEqual(len(report['kept']), 362)
        self.assertGreater(report['ready'], 0)

    def test_quitting_and_reloading_while_pictures_load(self):
        picture = {'image-data': Image(1024, 1024, bytes([90])*(1024*1024*4))}
        for _ in range(3):
            self.run_shell(lambda sender: [sender.notify(f'{index}', picture, wait=False) for index in range(20)], last='quit')

        def reload(sender):
            for round_ in range(4):
                for index in range(8):
                    sender.notify(f'{round_} {index}', picture, wait=False)
                sender.notify('reload', wait=False)
                time.sleep(.4)
                sender.wait_for_server()
        report, output = self.run_shell(reload)
        self.assertEqual(output.count('SHELL_READY'), 5, output[-3000:])
        self.assertIn('finish', report['kept'])


if __name__ == '__main__':
    unittest.main()

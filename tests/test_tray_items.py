"""Nothing a tray client sends can crash the shell: broken pixmaps, and menus that change while they are open.

Runs Quickshell's tray and menu types in a private shell on a private bus.
"""
from pathlib import Path
import json
import os
import random
import shutil
import struct
import subprocess
import tempfile
import threading
import time
import unittest
import zlib

import test_qml_interface as qml
from test_notification_images import BUS
from tray_wire import TrayItem, random_pixmap

SHELL = '''import QtQuick
import Quickshell
import Quickshell.Services.SystemTray
Scope {
 id: qa
 property var texts: []
 component Level: Scope {
  id: level
  property alias menu: opener.menu
  property int depth: 0
  QsMenuOpener { id: opener }
  Instantiator {
   model: opener.children
   delegate: Scope {
    id: row
    required property var modelData
    readonly property string text: modelData?.text ?? ''
    Image { source: String(row.modelData?.icon ?? ''); sourceSize: Qt.size(16, 16); cache: false }
    Loader {
     active: level.depth < 4 && (row.modelData?.hasChildren ?? false)
     Component.onCompleted: setSource('Level.qml', { menu: row.modelData, depth: level.depth + 1 })
    }
   }
  }
 }
 function names(menu) { return menu.children.values.map(entry => entry.text) }
 Instantiator {
  id: items
  model: SystemTray.items
  delegate: Scope {
   id: item
   required property var modelData
   property alias opener: top
   property alias image: picture
   Image { id: picture; source: String(item.modelData.icon); sourceSize: Qt.size(22, 22); cache: false }
   QsMenuOpener { id: top; menu: item.modelData.menu }
   Level { menu: item.modelData.menu }
   readonly property string name: modelData?.id ?? ''
   onNameChanged: if (name === 'finish') report.start()
  }
 }
 Timer {
  id: report
  interval: 500
  onTriggered: {
   const result = {}
   for (let i = 0; i < items.count; i++) {
    const item = items.objectAt(i)
    result[item.modelData.id] = { menu: qa.names(item.opener), icon: [item.image.status === Image.Ready, item.image.implicitWidth, item.image.implicitHeight] }
   }
   console.log('REPORT ' + JSON.stringify(result))
   Qt.quit()
  }
 }
 Component.onCompleted: console.log('SHELL_READY')
}'''
# A component of its own, because an inline one cannot contain itself.
LEVEL = SHELL[SHELL.index(' component Level: Scope {'):SHELL.index(' function names')].replace(' component Level: ', '')


def chunk(kind, data):
    return struct.pack('>I', len(data))+kind+data+struct.pack('>I', zlib.crc32(kind+data))


PNG = b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR', struct.pack('>IIBBBBB', 16, 16, 8, 6, 0, 0, 0)) \
    + chunk(b'IDAT', zlib.compress((b'\0'+bytes([30, 120, 240, 255])*16)*16))+chunk(b'IEND', b'')


def entry(number, *children, **properties):
    values = {'label': ('s', 'item %d' % number), **properties}
    if children:
        values['children-display'] = ('s', 'submenu')
    return [number, values, list(children)]


@unittest.skipUnless(qml.QS and shutil.which('dbus-daemon'), 'Set QUICKINTOSH_TEST_QS')
class TrayItems(unittest.TestCase):
    def run_shell(self, act):
        """`act(add)` talks to the shell, where add(name) returns an unstarted item. Returns the final state."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'runtime').mkdir(mode=0o700)
            # A session bus allows this many; the default is a system bus's 128.
            limit = '<limit name="max_replies_per_connection">50000</limit></busconfig>'
            (root/'bus.conf').write_text((BUS % directory).replace('</busconfig>', limit))
            (root/'shell.qml').write_text(SHELL)
            (root/'Level.qml').write_text('import QtQuick\nimport Quickshell\n'+LEVEL)
            bus = subprocess.Popen(['dbus-daemon', '--config-file='+str(root/'bus.conf'), '--nofork', '--print-address=1'],
                                   stdout=subprocess.PIPE, text=True)
            self.addCleanup(bus.stdout.close)
            self.addCleanup(bus.wait, 5)
            self.addCleanup(bus.terminate)
            address = bus.stdout.readline().strip()
            env = dict(os.environ, QT_QPA_PLATFORM='offscreen', HOME=directory, XDG_RUNTIME_DIR=str(root/'runtime'),
                       DBUS_SESSION_BUS_ADDRESS=address, QS_DISABLE_CRASH_HANDLER='1',
                       # Freed memory is returned at once, so that a stale read is a crash here.
                       MALLOC_CONF='retain:false,dirty_decay_ms:0,muzzy_decay_ms:0')
            for key in ('DISPLAY', 'WAYLAND_DISPLAY', 'QT_PLUGIN_PATH', 'QML_IMPORT_PATH', 'QML2_IMPORT_PATH'):
                env.pop(key, None)
            process = subprocess.Popen([qml.QS, '-p', directory], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            lines, ready, items = [], threading.Event(), []

            def read():
                for line in process.stdout:
                    lines.append(line)
                    if 'SHELL_READY' in line:
                        ready.set()
            reader = threading.Thread(target=read)
            reader.start()

            def add(name):
                items.append(TrayItem(address, name))
                return items[-1]
            problem = None
            try:
                self.assertTrue(ready.wait(15), ''.join(lines))
                act(add)
                if process.poll() is None:
                    add('finish').start()
                process.wait(20)
            except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
                problem = error # The exit status below says more.
            finally:
                if process.poll() is None:
                    process.kill()
                process.wait()
                reader.join(5)
                process.stdout.close()
                for item in items:
                    item.close()
            output = ''.join(lines)
            self.assertEqual(process.returncode, 0, repr(problem)+'\n'+output[-3000:])
            report = [line for line in lines if 'REPORT ' in line]
            self.assertTrue(report, output[-3000:])
            return json.loads(report[-1].split('REPORT ', 1)[1])

    def test_pixmap_and_menu_are_shown(self):
        def act(add):
            item = add('good')
            item.icons['IconPixmap'] = [(22, 22, bytes([255, 200, 30, 10])*484)]
            item.layout = [0, {}, [entry(1), entry(2)]]
            item.start()
        self.assertEqual(self.run_shell(act)['good'], {'menu': ['item 1', 'item 2'], 'icon': [True, 22, 22]})

    def test_size_beyond_the_data_is_not_read(self):
        cases = {'short': (300, 300, b'x'*16), 'empty': (64, 64, b''), 'negative': (-4, -4, b'x'*64),
                 'huge': (65536, 65536, b'x'*64), 'wrapping': (2147483647, 2147483647, b'x'*4)}

        def act(add):
            for name, pixmap in cases.items():
                item = add(name)
                item.icons['IconPixmap'] = [pixmap]
                item.icons['OverlayIconPixmap'] = [pixmap]
                item.start()
            item = add('second is good')
            item.icons['IconPixmap'] = [cases['short'], (22, 22, bytes(22*22*4))]
            item.start()
        result = self.run_shell(act)
        for name in cases: # They show the usual placeholder.
            self.assertIn(name, result)
        self.assertEqual(result['second is good']['icon'], [True, 22, 22])

    def test_entry_moves_to_another_open_menu(self):
        def act(add):
            item = add('moving')
            # 9 goes to a menu that is laid out before the one it leaves; then both lose and gain entries.
            item.layout = [0, {}, [entry(1, entry(4)), entry(2, entry(9), entry(5))]]
            item.start()
            time.sleep(.6)
            for number in range(12):
                front, back = [entry(1, entry(4), entry(9)), entry(2, entry(5))], [entry(1, entry(4)), entry(2, entry(9), entry(5))]
                item.set_layout([0, {}, front if number % 2 == 0 else back])
                item.signal('com.canonical.dbusmenu', 'ItemsPropertiesUpdated', 'a(ia{sv})a(ias)',
                            [(5, {'visible': ('b', number % 3 != 0)}), (9, {'visible': ('b', number % 3 == 0)})], [], path='/Menu')
                time.sleep(.03)
        self.assertEqual(self.run_shell(act)['moving']['menu'], ['item 1', 'item 2'])

    def test_repeated_entry_is_shown_once(self):
        def act(add):
            item = add('repeated')
            item.layout = [0, {}, [entry(1, entry(1), entry(0), entry(3, entry(1))), entry(2), entry(2), entry(3)]]
            item.start()
            time.sleep(.3)
        menu = self.run_shell(act)['repeated']['menu']
        self.assertEqual(sorted(set(menu)), sorted(menu))
        self.assertIn('item 1', menu)

    def test_random_clients(self):
        for seed in (int(os.environ['QUICKINTOSH_FUZZ_SEED']),) if 'QUICKINTOSH_FUZZ_SEED' in os.environ else (1, 2):
            with self.subTest(seed=seed):
                rng = random.Random(seed)

                def tree(depth=0):
                    children = [tree(depth+1) for _ in range(rng.randrange(4 if depth else 6))] if depth < 3 else []
                    options = {'enabled': ('b', rng.random() < .8), 'visible': ('b', rng.random() < .8), 'type': ('s', rng.choice(('standard', 'separator', '')))}
                    if rng.random() < .4:
                        options['icon-data'] = ('ay', PNG if rng.random() < .5 else rng.choice((PNG[:40], b'', rng.randbytes(90))))
                    return entry(rng.randrange(14), *children, **{key: value for key, value in options.items() if rng.random() < .6})

                def act(add):
                    clients = [add('client %d' % number) for number in range(3)]
                    for item in clients:
                        item.layout = [0, {}, [tree() for _ in range(4)]]
                        item.start()
                    end = time.monotonic()+5
                    while time.monotonic() < end:
                        item = rng.choice(clients)
                        action = rng.random()
                        if action < .6:
                            item.set_layout([0, {}, [tree() for _ in range(rng.randrange(6))]], rng.choice((0, 0, rng.randrange(14))))
                        elif action < .8:
                            item.set_icon(rng.choice(tuple(item.icons)), [random_pixmap(rng) for _ in range(rng.randrange(3))])
                        else:
                            item.signal('com.canonical.dbusmenu', 'ItemsPropertiesUpdated', 'a(ia{sv})a(ias)',
                                        [(rng.randrange(14), {'visible': ('b', rng.random() < .5), 'icon-data': ('ay', PNG)}) for _ in range(3)],
                                        [(rng.randrange(14), ['icon-data', 'label'])], path='/Menu')
                        time.sleep(rng.choice((0, .001, .01)))
                self.assertIn('client 0', self.run_shell(act))


if __name__ == '__main__':
    unittest.main()

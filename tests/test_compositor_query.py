"""Window queries go straight to the compositor socket, without starting a program."""
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / 'shell/src/services/CompositorQuery.qml'
QS = os.environ.get('QUICKINTOSH_TEST_QS') or shutil.which('quickshell') or shutil.which('qs')
CLIENTS = '[[BATCH]]j/clients;cursorpos'
FOCUS = '[[BATCH]]j/activewindow;j/monitors;cursorpos'
END = '\n\n\n12, 34'
WINDOW = '{"class":"試験","title":"a,b"}'


@unittest.skipUnless(QS,'Set QUICKINTOSH_TEST_QS to run the offscreen checks')
class CompositorQuery(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix='qi-query-')
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.state = self.root/'state/quickintosh'
        self.state.mkdir(parents=True)
        self.replies = {}
        self.requests = []
        self.before_reply = None
        ipc = self.root/'runtime/hypr/fixture'
        ipc.mkdir(parents=True)
        (self.root/'runtime').chmod(0o700)
        self.server = socket.socket(socket.AF_UNIX)
        self.addCleanup(self.server.close)
        self.server.bind(str(ipc/'.socket.sock'))
        self.server.listen()
        threading.Thread(target=self.serve,daemon=True).start()
        # Every program start leaves a line here.
        self.started = self.root/'started'
        for name in ('hyprctl','inventory'):
            program = self.root/name
            program.write_text(f'#!/bin/sh\necho "{name} $*" >>{self.started}\necho \'[{{"class":"from {name}"}}]\'\n')
            program.chmod(0o700)

    def serve(self):
        while True:
            try:
                connection,_ = self.server.accept()
            except OSError:
                return
            with connection:
                request = connection.recv(4096).decode()
                # Quickshell's own Hyprland service asks here too.
                if request.startswith('[[BATCH]]'):
                    self.requests.append(request)
                    if self.before_reply:
                        self.before_reply()
                data = self.replies.get(request,'unknown request').encode()
                try:
                    # Odd sizes split multi-byte characters between reads.
                    for i in range(0,len(data),8191):
                        connection.sendall(data[i:i+8191])
                except OSError:
                    pass

    def run_queries(self, body, isolated='1', signature='fixture'):
        (self.root/'CompositorQuery.qml').write_text(COMPONENT.read_text())
        (self.root/'shell.qml').write_text('import QtQuick\nimport Quickshell\nimport Quickshell.Io\nScope{id:root\n'
            ' function say(value){console.log("SAID",JSON.stringify(value))}\n'
            ' Timer{interval:6000;running:true;onTriggered:Qt.exit(9)}\n'+body+'\n}')
        env = dict(os.environ,QT_QPA_PLATFORM='offscreen',HOME=str(self.root),XDG_STATE_HOME=str(self.root/'state'),
                   XDG_RUNTIME_DIR=str(self.root/'runtime'),HYPRLAND_INSTANCE_SIGNATURE=signature,
                   QUICKINTOSH_ISOLATED=isolated,PATH=f'{self.root}:{os.environ["PATH"]}')
        for key in ('DISPLAY','WAYLAND_DISPLAY','DBUS_SESSION_BUS_ADDRESS'):
            env.pop(key,None)
        result = subprocess.run([QS,'-p',str(self.root)],env=env,capture_output=True,text=True,timeout=12)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        return [json.loads(line.split('SAID ',1)[1]) for line in result.stdout.splitlines() if 'SAID ' in line]

    def programs(self):
        return self.started.read_text().splitlines() if self.started.exists() else []

    def test_repeated_reads_start_no_program(self):
        big = '['+','.join([WINDOW]*4096)+']'
        self.replies = {CLIENTS:big+END,FOCUS:WINDOW+'\n\n\n[{"name":"HDMI-A-1"}]'+END}
        said = self.run_queries('''
 property int rounds:0
 CompositorQuery{id:clients;queries:["clients"];command:["hyprctl","clients","-j"];running:true
  onFinished:text=>{const data=JSON.parse(text);root.say([data.length,data[4095].class])}
  onExited:if(++root.rounds<20)Qt.callLater(()=>{clients.running=true});else batch.running=true}
 CompositorQuery{id:batch;queries:["activewindow","monitors"];command:["hyprctl"]
  onFinished:text=>root.say(text.trim());onExited:{root.say(batch.running);Qt.quit()}}''')
        self.assertEqual(said[:20],[[4096,'試験']]*20)
        self.assertEqual(said[20:],[WINDOW+'\n\n\n[{"name":"HDMI-A-1"}]',False])
        self.assertEqual(len(self.requests),21)
        self.assertEqual(self.programs(),[])

    def test_window_frame_starts_no_program(self):
        self.replies = {'[[BATCH]]j/quickintosh:window-frame 0x1;cursorpos':'{"address":"0x1"}'+END}
        said = self.run_queries('CompositorQuery{queries:["quickintosh:window-frame 0x1"];command:["hyprctl"];running:true;onFinished:text=>root.say(JSON.parse(text));onExited:Qt.quit()}')
        self.assertEqual(said,[{'address':'0x1'}])
        self.assertEqual(self.programs(),[])

    def test_incomplete_reply_falls_back_to_the_program(self):
        for reply in ('','[{"pid":12}','[{"pid":12}]','unknown request','{}'+END,'[{"pid":12}'+END):
            with self.subTest(reply):
                self.replies = {CLIENTS:reply}
                self.started.unlink(missing_ok=True)
                said = self.run_queries('CompositorQuery{queries:["clients"];command:["hyprctl","clients","-j"];running:true;onFinished:text=>root.say(JSON.parse(text));onExited:Qt.quit()}')
                self.assertEqual(said,[[{'class':'from hyprctl'}]])
                self.assertEqual(self.programs(),['hyprctl clients -j'])

    def test_missing_socket_and_external_sessions_use_the_program(self):
        for isolated,signature in (('1','missing'),('0','fixture')):
            with self.subTest(isolated=isolated):
                self.started.unlink(missing_ok=True)
                said = self.run_queries('CompositorQuery{queries:["activewindow","monitors"];command:["hyprctl","-j","--batch","activewindow;monitors"];running:true;onFinished:text=>root.say(JSON.parse(text));onExited:Qt.quit()}',isolated,signature)
                self.assertEqual(said,[[{'class':'from hyprctl'}]])
                self.assertEqual(self.programs(),['hyprctl -j --batch activewindow;monitors'])
        self.assertEqual(self.requests,[])

    def test_silent_compositor_does_not_block_the_next_read(self):
        self.replies = {CLIENTS:'[]'+END}
        self.before_reply = lambda: time.sleep(3)
        started = time.time()
        said = self.run_queries('CompositorQuery{queries:["clients"];command:["hyprctl","clients","-j"];running:true;onFinished:text=>root.say(JSON.parse(text));onExited:Qt.quit()}')
        self.assertEqual(said,[[{'class':'from hyprctl'}]])
        self.assertLess(time.time()-started,5)

    def minimized(self, steps, isolated='1'):
        """Run the Dock's query once per step and tell which reads needed the program."""
        self.replies = {CLIENTS:steps[0]+END}
        inventory = self.root/'inventory'
        inventory.write_text(f'#!/bin/sh\necho inventory >>{self.started}\ncat {self.root}/hidden\n')
        said = self.run_queries("""
 property int step:0
 CompositorQuery{id:query;queries:["clients"];command:["inventory"];hiddenWindows:true;running:true
  onFinished:text=>root.say(JSON.parse(text).map(c=>c.address));onExited:{if(++root.step===%d)Qt.quit();else next.start()}}
 Timer{id:next;interval:60;onTriggered:query.running=true}"""%len(steps))
        return said

    def test_minimized_windows_stay_listed(self):
        both = '[{"address": "0xa"},{"address": "0xb"}]'
        one = '[{"address": "0xa"}]'
        hidden = '[{"address": "0xa"},{"address": "shell-minimized:b"}]'
        (self.root/'hidden').write_text(both)
        reads = []
        def advance():
            reads.append(1)
            # The second direct read finds that a window went away.
            if len(reads) == 2:
                self.replies[CLIENTS] = one+END
                (self.root/'hidden').write_text(hidden)
        self.before_reply = advance
        said = self.minimized([both]*5)
        # First read and everything from the minimize on use the program.
        self.assertEqual(said,[['0xa','0xb']]*2+[['0xa','shell-minimized:b']]*3)
        self.assertEqual(len(self.requests),2)
        self.assertEqual(len(self.programs()),4)

    def test_window_minimized_before_it_was_ever_listed(self):
        events = socket.socket(socket.AF_UNIX)
        self.addCleanup(events.close)
        events.bind(str(self.root/'runtime/hypr/fixture/.socket2.sock'))
        events.listen()
        connections = []
        threading.Thread(target=lambda:connections.append(events.accept()[0]),daemon=True).start()
        one = '[{"address": "0xa"}]'
        (self.root/'hidden').write_text(one)
        def close():
            if len(self.requests) == 2:
                (self.root/'hidden').write_text('[{"address": "0xa"},{"address": "shell-minimized:b"}]')
                connections[0].sendall(b'closewindow>>b\n')
        self.before_reply = close
        said = self.minimized([one]*6)
        self.assertEqual(said[0],['0xa'])
        self.assertEqual(said[-1],['0xa','shell-minimized:b'])


if __name__ == '__main__':
    unittest.main()

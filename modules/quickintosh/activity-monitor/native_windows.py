"""Native window actions with an on-demand, restorable Dock record."""
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time

from PySide6 import QtCore as C, QtNetwork as N, QtWidgets as W


class NativeWindow(C.QObject):
    failed = C.Signal(str)
    maximizedChanged = C.Signal(bool)

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.token = f'wc_{os.getpid()}_{time.time_ns()}_{secrets.token_hex(6)}'
        self.server = N.QLocalServer(self)
        self.server.setSocketOptions(N.QLocalServer.UserAccessOption)
        self.server.newConnection.connect(self.accept)
        self.peers = set()
        self.address = None
        self.normal_client = None
        self.maximized = False
        self.state_epoch = 0
        self.refresh_again = False
        self.hidden = False
        self.pending = False
        self.saved_geometry = None
        self.quit_on_close = None
        self.helper = Path(os.environ.get('QUICKINTOSH_WINDOW_STATE',
                           str(Path(__file__).resolve().parent.parent/'window-controls/window_state.py')))
        self.process = C.QProcess(self)
        self.process.finished.connect(self.remembered)
        self.process.errorOccurred.connect(self.process_error)
        self.timeout = C.QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.setInterval(5000)
        self.timeout.timeout.connect(self.process.kill)
        self.activation = C.QProcess(self)
        self.activation.finished.connect(self.activated)
        self.activation.errorOccurred.connect(lambda error: self.failed.emit(
            'Cannot start window action: '+self.activation.errorString()) if error == C.QProcess.FailedToStart else None)
        self.inventory = C.QProcess(self)
        self.inventory.finished.connect(self.inventory_ready)
        self.inventory_timeout = C.QTimer(self)
        self.inventory_timeout.setSingleShot(True)
        self.inventory_timeout.setInterval(2000)
        self.inventory_timeout.timeout.connect(self.inventory.kill)
        self.inventory.errorOccurred.connect(lambda error: self.inventory_timeout.stop()
                                            if error == C.QProcess.FailedToStart else None)

    def socket_path(self):
        runtime = os.environ.get('XDG_RUNTIME_DIR')
        if not runtime:
            raise RuntimeError('A private user runtime directory is required')
        path = Path(runtime)
        if path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o077:
            raise RuntimeError('Window socket runtime directory is not private')
        return str(path/('quickintosh-window-'+self.token))

    def command(self, *args):
        result = subprocess.run(['hyprctl', *args], capture_output=True, text=True, check=True, timeout=2)
        if 'error' in result.stdout.lower():
            raise RuntimeError('Compositor rejected the window action: '+result.stdout.strip())
        return result.stdout

    def client(self):
        return self.select_client(json.loads(self.command('-j', 'clients')))

    def select_client(self, clients):
        own = [c for c in clients if c.get('pid') == os.getpid() and c.get('mapped', True)]
        cached = next((c for c in own if c.get('address') == self.address
                       and c.get('title') == self.window.windowTitle()), None)
        candidates = [c for c in own if c.get('title') == self.window.windowTitle()]
        client = cached or (candidates[0] if len(candidates) == 1 else None)
        if not client or not re.fullmatch(r'0x[0-9a-fA-F]+', str(client.get('address', ''))):
            raise RuntimeError('Cannot identify the exact Activity Monitor window')
        self.address = client['address']
        if client.get('fullscreen') == 0:
            self.normal_client = dict(client)
        self.set_maximized(client.get('fullscreen') == 1)
        return client

    def set_maximized(self, value):
        if value != self.maximized:
            self.maximized = value
            self.maximizedChanged.emit(value)

    @C.Slot()
    def refresh_maximized(self):
        if self.hidden or self.pending:
            return
        if not os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'):
            self.set_maximized(self.window.isMaximized())
            return
        if self.inventory.state() != C.QProcess.NotRunning:
            self.refresh_again = True
            return
        self.inventory_epoch = self.state_epoch
        self.inventory.start('hyprctl', ['-j', 'clients'])
        self.inventory_timeout.start()

    def inventory_ready(self, code, status):
        self.inventory_timeout.stop()
        if code == 0 and status == C.QProcess.NormalExit and self.inventory_epoch == self.state_epoch:
            try:
                self.select_client(json.loads(bytes(self.inventory.readAllStandardOutput())))
            except (ValueError, RuntimeError, TypeError):
                pass  # Keep the last acknowledged artwork if inventory is unavailable.
        if self.refresh_again:
            self.refresh_again = False
            self.refresh_maximized()

    def request_window(self, action, client):
        # Keep the surface mapped so the Dock can animate the actual window.
        if self.activation.state() == C.QProcess.NotRunning:
            self.activation.start(os.environ['QUICKINTOSH_CLI'],
                                  ['ipc', 'call', 'windowManager', action, client['address']])

    def minimize(self):
        if self.hidden or self.pending or not self.window.isVisible():
            return
        try:
            client = self.client()
            if os.environ.get('QUICKINTOSH_CLI'):
                self.request_window('minimize', client)
                return
            if not self.server.isListening() and not self.server.listen(self.socket_path()):
                raise RuntimeError(self.server.errorString())
            if not self.helper.is_file():
                raise RuntimeError('Window registry helper is unavailable')
            record = dict(provider='qtlocal', token=self.token, target=self.token,
                          pid=os.getpid(), title=self.window.windowTitle(), client=client)
            if client.get('fullscreen') == 1 and self.normal_client:
                record['normalClient'] = self.normal_client
            self.saved_geometry = C.QRect(self.window.geometry())
            self.pending = True
            self.process.start(sys.executable, [str(self.helper), 'remember', json.dumps(record)])
            self.timeout.start()
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            self.failed.emit(str(error))

    def process_error(self, error):
        if error == C.QProcess.FailedToStart:
            self.timeout.stop()
            self.pending = False
            self.failed.emit('Cannot start window registry helper: '+self.process.errorString())

    def remembered(self, code, status):
        self.timeout.stop()
        requested = self.pending
        self.pending = False
        if code != 0 or status != C.QProcess.NormalExit:
            self.failed.emit('Cannot minimize window: '+bytes(self.process.readAllStandardError()).decode(errors='replace').strip())
            return
        if not requested:
            self.forget()
            return
        app = W.QApplication.instance()
        self.quit_on_close = app.quitOnLastWindowClosed()
        app.setQuitOnLastWindowClosed(False)
        self.hidden = True
        self.window.hide()

    def forget(self):
        try:
            subprocess.run([sys.executable, str(self.helper), 'forget', self.token],
                           check=True, capture_output=True, timeout=2)
        except (OSError, subprocess.SubprocessError) as error:
            self.failed.emit('Cannot remove window record: '+str(error))

    def restore(self):
        # A restore arriving while remember runs cancels the pending hide.
        self.pending = False
        was_hidden = self.hidden
        self.hidden = False
        if was_hidden and self.saved_geometry is not None:
            self.window.setGeometry(self.saved_geometry)
        self.window.show()
        self.window.raise_()
        self.window.activateWindow()
        if self.quit_on_close is not None:
            W.QApplication.instance().setQuitOnLastWindowClosed(self.quit_on_close)
            self.quit_on_close = None
        if was_hidden:
            self.forget()

    def activate(self):
        # The existing application singleton uses the same restoration path as
        # the Dock, including workspace and pre-maximize geometry restoration.
        if self.hidden:
            if self.activation.state() == C.QProcess.NotRunning:
                self.activation.start(sys.executable, [str(self.helper), 'restore-hidden',
                                                       'shell-minimized:'+self.token])
            return
        if os.environ.get('QUICKINTOSH_CLI') and self.window.isVisible():
            try:
                client = self.client()
                if client.get('workspace', {}).get('name', '').startswith('special:hidden_qimin_'):
                    self.request_window('restore', client)
                    return
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
                self.failed.emit(str(error))
        self.restore()

    def activated(self, code, status):
        if code != 0 or status != C.QProcess.NormalExit:
            self.failed.emit('Window action failed: '+bytes(self.activation.readAllStandardError()).decode(errors='replace').strip())

    def toggle_maximize(self):
        if self.hidden or self.pending:
            return
        if not os.environ.get('HYPRLAND_INSTANCE_SIGNATURE'):
            self.window.showNormal() if self.window.isMaximized() else self.window.showMaximized()
            self.refresh_maximized()
            return
        try:
            self.state_epoch += 1
            client = self.client()
            # xdg/Qt's maximized hint is permanently set by Hyprland. Use its
            # actual mode and target only this address, never the active window.
            target = 0 if client.get('fullscreen') == 1 else 1
            selector = json.dumps('address:'+client['address'])
            self.command('eval', 'hl.dispatch(hl.dsp.window.fullscreen_state({internal='+str(target)+
                         ',client=0,action="set",layout_aware=false,window='+selector+'}));'
                         'hl.dispatch(hl.dsp.window.set_prop({prop="sync_fullscreen",value="1",window='+selector+'}))')
            self.set_maximized(bool(target))
            self.refresh_maximized()
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            self.failed.emit(str(error))

    def accept(self):
        while self.server.hasPendingConnections():
            peer = self.server.nextPendingConnection()
            self.peers.add(peer)
            peer.setProperty('command', b'')
            peer.readyRead.connect(lambda p=peer: self.read(p))
            peer.disconnected.connect(lambda p=peer: self.release(p))
            C.QTimer.singleShot(3000, peer, peer.disconnectFromServer)
            if peer.bytesAvailable():
                self.read(peer)

    def release(self, peer):
        self.peers.discard(peer)
        peer.deleteLater()

    def read(self, peer):
        data = bytes(peer.property('command') or b'') + bytes(peer.readAll())
        peer.setProperty('command', data)
        if len(data) > 32:
            peer.disconnectFromServer()
            return
        if b'\n' not in data:
            return
        command = data.strip()
        if command not in (b'restore', b'close'):
            peer.write(b'error\n'); peer.disconnectFromServer()
            return
        # Acknowledge before close can terminate the owning application.
        peer.write(b'ok\n'); peer.flush(); peer.disconnectFromServer()
        if command == b'restore':
            self.restore()
        else:
            C.QTimer.singleShot(0, self.window.close)

    def cleanup(self):
        hidden = self.hidden
        self.inventory_timeout.stop()
        self.refresh_again = False
        if self.inventory.state() != C.QProcess.NotRunning:
            self.inventory.kill(); self.inventory.waitForFinished(1000)
        self.timeout.stop()
        self.pending = False
        if self.process.state() != C.QProcess.NotRunning:
            self.process.kill(); self.process.waitForFinished(1000)
        if self.activation.state() != C.QProcess.NotRunning:
            self.activation.kill(); self.activation.waitForFinished(1000)
        if self.server.isListening():
            self.forget()
            self.server.close()
        if self.quit_on_close is not None:
            W.QApplication.instance().setQuitOnLastWindowClosed(self.quit_on_close)
            self.quit_on_close = None
        if hidden:
            C.QTimer.singleShot(0, W.QApplication.instance().quit)

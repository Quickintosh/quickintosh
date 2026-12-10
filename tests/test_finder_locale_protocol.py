"""Exercise actual Linux pidfd/memfd/lock handoff with disposable child processes.

No GUI, session bus, host process signalling or mock safe-state decision. The
native UI test separately proves actual Nautilus operations and checkpoints.
"""
from pathlib import Path
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / 'modules/quickintosh/finder/locale.py'


@unittest.skipUnless(hasattr(os, 'pidfd_open') and hasattr(os, 'memfd_create'), 'Linux pidfd/memfd required')
class Handoff(unittest.TestCase):
    def run_protocol(self, mode):
        with tempfile.TemporaryDirectory(prefix='qi-locale-protocol-') as td:
            root = Path(td); (root/'runtime').mkdir(mode=0o700)
            env = dict(os.environ, HOME=td, XDG_RUNTIME_DIR=td+'/runtime',
                       XDG_CONFIG_HOME=td+'/config', DBUS_SESSION_BUS_ADDRESS='unix:path='+td+'/no-bus')
            for key in ('DISPLAY','WAYLAND_DISPLAY','LD_PRELOAD','HYPRLAND_INSTANCE_SIGNATURE'):
                env.pop(key, None)
            launcher = root/'launcher'
            launcher.write_text('#!'+sys.executable+'\n'+r'''
import fcntl,json,os,sys
from pathlib import Path
fd=int(os.environ['QUICKINTOSH_FINDER_RESTORE_FD'])
lock=int(os.environ['QUICKINTOSH_FINDER_RESTART_LOCK_FD'])
Path(os.environ['HOME'],'replacement.json').write_text(json.dumps({
 'arguments':sys.argv[1:],'payload':os.read(fd,8192).decode(),
 'seals':fcntl.fcntl(fd,fcntl.F_GET_SEALS),'parent':os.getppid(),'lock':lock}))
'''); launcher.chmod(0o700)
            harness = root/'parent.py'
            harness.write_text(r'''
import fcntl,os,select,subprocess,sys,time
from pathlib import Path
helper,launcher,mode=sys.argv[1:]
root=Path(os.environ['HOME'])
fd=os.memfd_create('qi-protocol',os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
assert fd==3,fd
child=subprocess.Popen([sys.executable,helper,'--handoff',str(os.getpid()),launcher],
 stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,pass_fds=(fd,))
assert select.select([child.stdout],[],[],5)[0], 'no ready'
assert child.stdout.readline().strip()=='ready'
assert not (root/'replacement.json').exists()
if mode=='abort':
 child.stdin.write('abort\n');child.stdin.flush()
 assert child.wait(timeout=5)==0,child.stderr.read()
 assert not (root/'replacement.json').exists()
elif mode=='eof':
 child.stdin.close()
 assert child.wait(timeout=5)==0,child.stderr.read()
 assert not (root/'replacement.json').exists()
elif mode=='unsealed':
 os.write(fd,b'private checkpoint');os.lseek(fd,0,0)
 child.stdin.write('commit\n');child.stdin.flush()
 assert child.wait(timeout=5)==3,child.stderr.read()
 assert not (root/'replacement.json').exists()
else:
 os.write(fd,b'private checkpoint');os.lseek(fd,0,0)
 fcntl.fcntl(fd,fcntl.F_ADD_SEALS,fcntl.F_SEAL_WRITE|fcntl.F_SEAL_GROW|fcntl.F_SEAL_SHRINK|fcntl.F_SEAL_SEAL)
 child.stdin.write('commit\n');child.stdin.flush()
 time.sleep(.4)
 assert not (root/'replacement.json').exists(), 'restarted before exact parent exit'
 (root/'parent-verified').write_text(str(os.getpid()))
 # Keep the committed pipe open until the process itself exits. Helper waits
 # for pidfd readiness, not a polling delay or an interpretation of EOF.
 os._exit(0)
''')
            parent = subprocess.Popen([sys.executable, str(harness), str(HELPER), str(launcher), mode],
                                      env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                      text=True, start_new_session=True)
            try:
                stdout, stderr = parent.communicate(timeout=10)
                self.assertEqual(parent.returncode, 0, stdout+stderr)
                if mode=='commit':
                    until = time.monotonic()+5
                    while not (root/'replacement.json').exists() and time.monotonic()<until:
                        time.sleep(.02)
                    self.assertTrue((root/'parent-verified').exists())
                    data = json.loads((root/'replacement.json').read_text())
                    self.assertEqual(data['payload'], 'private checkpoint')
                    self.assertEqual(data['arguments'], ['--gapplication-service'])
                else:
                    self.assertFalse((root/'replacement.json').exists())
            finally:
                try:
                    os.killpg(parent.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                if parent.poll() is None:
                    parent.wait(timeout=5)

    def test_commit_waits_for_actual_parent_exit_and_preserves_sealed_snapshot(self):
        self.run_protocol('commit')

    def test_abort_keeps_parent_running_and_does_not_start_replacement(self):
        self.run_protocol('abort')

    def test_eof_without_commit_is_ordinary_shutdown(self):
        self.run_protocol('eof')

    def test_unsealed_checkpoint_is_never_committed(self):
        self.run_protocol('unsealed')


if __name__=='__main__':
    unittest.main()

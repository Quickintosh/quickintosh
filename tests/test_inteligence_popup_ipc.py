import importlib.util,tempfile,unittest,json,os,socket,threading
from pathlib import Path
from unittest.mock import patch,Mock
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('popup_ipc',ROOT/'modules/quickintosh/intelligence/popup_ipc.py');ipc=importlib.util.module_from_spec(spec);spec.loader.exec_module(ipc)
class PopupCommands(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(prefix='qi-ipc-');self.root=Path(self.temp.name);self.override=patch.object(ipc,'RUNTIME',self.root);self.override.start()
 def tearDown(self):self.override.stop();self.temp.cleanup()
 def test_close_is_account_and_qt_free_even_without_socket(self):
  with patch.object(ipc.subprocess,'Popen',side_effect=AssertionError('Close must never launch anything')):ipc.command('close')
  self.assertEqual(json.loads((self.root/'popup-intent.json').read_text())['action'],'close')
 def test_repeated_cold_requests_start_only_one_engine_and_close_cancels_it(self):
  with patch.object(ipc,'process_alive',return_value=True),patch.object(ipc.subprocess,'Popen',return_value=Mock(pid=os.getpid())) as launch:
   ipc.command('toggle','voice');ipc.command('toggle','text');ipc.command('close')
   self.assertEqual(launch.call_count,1)
  value=json.loads((self.root/'popup-intent.json').read_text());self.assertEqual(value['action'],'close')
  self.assertEqual((self.root/'popup-intent.json').stat().st_mode & 0o777,0o600)
 def test_resident_receives_command_without_new_engine(self):
  received=[]
  with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as server:
   server.bind(str(self.root/'window.sock'));server.listen()
   def receive():
    conn,_=server.accept()
    with conn:received.append(json.loads(conn.recv(4096).split(b'\n')[0]))
   thread=threading.Thread(target=receive);thread.start()
   with patch.object(ipc.subprocess,'Popen',side_effect=AssertionError('Resident command must not launch Qt')):ipc.command('toggle','text')
   thread.join(2)
  self.assertEqual(received[0]['mode'],'text')
if __name__=='__main__':unittest.main()

"""Descriptor ownership and honest degraded mode; no host logind access."""
from pathlib import Path
import importlib.util,json,os,subprocess,sys,unittest
from unittest.mock import patch
SOURCE=Path(__file__).parents[1]/'modules/quickintosh/island-shelf/awake_inhibit.py'
spec=importlib.util.spec_from_file_location('awake_inhibit',SOURCE);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class InhibitTest(unittest.TestCase):
 def setUp(self):self.r,self.w=os.pipe();self.addCleanup(os.close,self.w);self.owner=mod.Inhibitor(lambda:os.dup(self.r));self.addCleanup(self.owner.close);self.addCleanup(os.close,self.r)
 def test_repeated_enable_reuses_one_descriptor(self):
  self.assertTrue(self.owner.handle({'action':'enable'})['active']);fd=self.owner.fd
  self.assertTrue(self.owner.handle({'action':'enable'})['active']);self.assertEqual(self.owner.fd,fd);os.fstat(fd)
 def test_disable_closes_descriptor_and_can_reacquire(self):
  self.owner.handle({'action':'enable'});fd=self.owner.fd
  self.assertFalse(self.owner.handle({'action':'disable'})['active'])
  with self.assertRaises(OSError):os.fstat(fd)
  self.assertTrue(self.owner.handle({'action':'enable'})['active'])
 def test_failure_is_retryable_and_never_exposes_bus_exception(self):
  self.owner.acquire=lambda:(_ for _ in ()).throw(RuntimeError('private-host-data'))
  self.assertEqual(self.owner.handle({'action':'enable'}),{'type':'inhibit','active':False,'error':'unavailable'})
  self.owner.acquire=lambda:os.dup(self.r);self.assertTrue(self.owner.handle({'action':'enable'})['active'])
 def test_bad_action_does_not_release_an_existing_hold(self):
  self.owner.handle({'action':'enable'});fd=self.owner.fd
  with self.assertRaises(ValueError):self.owner.handle({'action':'run-command'})
  os.fstat(fd)
 def test_invalid_descriptor_does_not_report_success(self):
  self.owner.acquire=lambda:-1
  self.assertFalse(self.owner.handle({'action':'enable'})['active'])
 def test_eof_cleanup_always_closes_owned_fd(self):
  self.owner.handle({'action':'enable'});fd=self.owner.fd;self.owner.close();self.owner.close()
  with self.assertRaises(OSError):os.fstat(fd)
 def test_worker_no_bus_reports_unavailable_and_accepts_stop(self):
  env=dict(os.environ,DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent')
  result=subprocess.run([sys.executable,str(SOURCE)],input='{"action":"enable"}\n{"action":"disable"}\n',text=True,capture_output=True,env=env,timeout=8,check=True)
  rows=[json.loads(line) for line in result.stdout.splitlines()]
  self.assertEqual(rows[0],{'type':'ready'});self.assertEqual(rows[1],{'type':'inhibit','active':False,'error':'unavailable'});self.assertFalse(rows[2]['active']);self.assertEqual(result.stderr,'')
if __name__=='__main__':unittest.main()
